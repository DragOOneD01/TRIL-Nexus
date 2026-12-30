"""NEXUS-131R2 Semantic Information Preservation Audit.

Frozen checkpoints (NEXUS-115 parse, NEXUS-115 reverse, NEXUS-116R1 composed)
on fresh contrastive verbs sharing the same contract-v2 frame. Measures:
- parser contract accuracy;
- whether parser frames can distinguish fine relations;
- reverse/realizer generated surface, lexical preservation, independent
  fine-relation preservation (explicit audit-only ontology), surface fidelity;
- contract roundtrip (internal consistency, NOT semantic proof);
- human semantic audit sheet pending.
No training, no loss/gradient evidence, no inference synonym dictionary,
no checkpoint changes; promotion NONE.
"""

import argparse
import csv
import gc
import json
import os
from pathlib import Path
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[1:1] = [str(ROOT / name) for name in (
    'NEXUS-131R2', 'NEXUS-131R1', 'NEXUS-131', 'NEXUS-118R1', 'NEXUS-118',
    'NEXUS-117R2', 'NEXUS-117R1', 'NEXUS-117', 'NEXUS-116R1', 'NEXUS-116',
    'NEXUS-115', 'NEXUS-114R1', 'NEXUS-114', 'NEXUS-113R1', 'NEXUS-113',
    'NEXUS-112', 'NEXUS-111R1', 'NEXUS-111', 'NEXUS-110', 'NEXUS-109R1',
    'NEXUS-109', 'NEXUS-108R1', 'NEXUS-108', 'NEXUS-107R2', 'NEXUS-107R1',
    'NEXUS-107', 'NEXUS-106', 'NEXUS-105R1', 'NEXUS-105', 'NEXUS-100R1',
    'NEXUS-100', 'NEXUS-099', 'NEXUS-098', 'NEXUS-097R1', 'NEXUS-097',
    'NEXUS-096R1', 'NEXUS-096', 'NEXUS-095R1', 'NEXUS-095', 'NEXUS-094R2',
    'NEXUS-094R1', 'NEXUS-094', 'NEXUS-093', 'NEXUS-092R1', 'NEXUS-092',
    'NEXUS-091R4', 'NEXUS-091R3', 'NEXUS-091R2', 'NEXUS-081R1', 'NEXUS-081',
    'NEXUS-090R4', 'NEXUS-090R3', 'NEXUS-090R2', 'NEXUS-090R1', 'NEXUS-090',
    'NEXUS-088', 'NEXUS-087', 'NEXUS-086R2', 'NEXUS-086R1', 'NEXUS-086',
    'NEXUS-085', 'NEXUS-083R2-E', 'NEXUS-080-C-R3', '')]
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

from cognition094 import PARENT_SHA
from corpus091r3 import sha, write
from model115 import Factor115
from model113 import semantic_key, tokenize
from epistemic114 import frame_mismatch
from dynamic118 import parse_variant
from realizer116 import greedy_composed_text, composed_candidates
from probes131r2 import build_cases


VERSION = 'NEXUS-131R2'
DEFAULT_CHECKPOINTS = (
    ('NEXUS-115-parse', ROOT / 'NEXUS-115/runs/predicate-v1/parse-step-0512.pt'),
    ('NEXUS-115-reverse', ROOT / 'NEXUS-115/runs/predicate-v1/reverse-step-0512.pt'),
    ('NEXUS-116R1-composed', ROOT / 'NEXUS-116R1/runs/composed-v1/composed-step-0256.pt'),
)
SOURCE_FILES = (
    ROOT / 'NEXUS-118/dynamic118.py',
    ROOT / 'NEXUS-116R1/realizer116.py',
    ROOT / 'NEXUS-115/model115.py',
    ROOT / 'NEXUS-114/epistemic114.py',
    ROOT / 'NEXUS-113/corpus113.py',
)

# Evaluation-only fine relation ontology. It is NEVER used in parser, mask or
# realizer inference; it is an audit rubric and human review remains pending.
VERB_FINE_CLASS = {
    'has': 'general_possession', 'have': 'general_possession',
    'owns': 'ownership', 'own': 'ownership',
    'possesses': 'ownership', 'possess': 'ownership',
    'keeps': 'keeping', 'keep': 'keeping',
    'grasps': 'physical_contact', 'grasp': 'physical_contact',
    'holds': 'holding', 'hold': 'holding',
    'contains': 'containment', 'contain': 'containment',
    'stores': 'storage', 'store': 'storage',
    'houses': 'housing', 'house': 'housing',
    'encloses': 'enclosure', 'enclose': 'enclosure',
    'encases': 'enclosure', 'encase': 'enclosure',
}


def log(folder):
    def emit(stage, fields=None, **kwargs):
        payload = dict(stage=stage)
        if fields:
            payload.update(fields)
        payload.update(kwargs)
        line = json.dumps(payload, ensure_ascii=True, allow_nan=False)
        with (folder / 'diagnostics.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(line + '\n')
        print(line, flush=True)
    return emit


def load_checkpoint(path, core):
    import torch
    path = Path(path).resolve()
    if not path.is_file():
        raise FileNotFoundError(f'Checkpoint not found: {path}')
    digest = sha(path)
    sidecar = path.with_suffix('.sha256')
    if not sidecar.is_file():
        raise ValueError(f'Checkpoint sidecar missing: {sidecar}')
    receipt = sidecar.read_text(encoding='ascii').strip()
    if digest != receipt:
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('parent') != PARENT_SHA:
        raise ValueError(f'Unexpected checkpoint parent: {path}')
    model = Factor115(record['vocabulary'], core.engine.academy)
    model.entity_words = set(record.get('entity_words', []))
    model = model.to(core.rt.d)
    model.load_state_dict(record['weights'], strict=True)
    model.eval()
    for parameter in model.parameters():
        parameter.requires_grad_(False)
    info = dict(
        path=str(path), sha256=digest, version=record.get('version'),
        stage=record.get('stage'), step=record.get('step'),
        seed=record.get('seed'), parameter_count=sum(p.numel() for p in model.parameters()),
    )
    return model, info


def _parse_exact(model, text, variant, gold):
    if not text:
        return False, None
    frame, _masked = parse_variant(model, text, variant)
    return bool(frame and semantic_key(frame) == semantic_key(gold)), frame


def _extract_generated_relation(text):
    tokens = tokenize(text) if text else []
    hits = [token for token in tokens if token in VERB_FINE_CLASS]
    classes = sorted({VERB_FINE_CLASS[token] for token in hits})
    return tokens, hits, classes


def evaluate_checkpoint(model, cases, pairs, beam):
    records = []
    for case in cases:
        gold = case['gold']
        text = case['text']
        p_orig, pred_orig = _parse_exact(model, text, 'original', gold)
        p_hyb, pred_hyb = _parse_exact(model, text, 'hybrid_structural', gold)
        try:
            greedy_tokens = greedy_composed_text(model, gold, max_len=32)
            greedy_text = ' '.join(greedy_tokens)
        except Exception:
            greedy_text = ''
        mismatch = frame_mismatch(gold['text'], greedy_text, gold) if greedy_text else 999
        rt_hyb, rt_hyb_pred = _parse_exact(
            model, greedy_text, 'hybrid_structural', gold)
        rt_orig, _ = _parse_exact(model, greedy_text, 'original', gold)
        gen_tokens, gen_hits, gen_classes = _extract_generated_relation(greedy_text)
        gold_fine = case['fine_relation']
        fine_preserved = bool(len(gen_classes) == 1 and gen_classes[0] == gold_fine)
        lexeme_preserved = bool(case['verb'] in set(gen_tokens))
        beam_candidates = []
        try:
            raw_candidates = composed_candidates(model, gold, width=beam, max_len=32)
        except Exception:
            raw_candidates = []
        for candidate in raw_candidates:
            ctext = candidate.get('text', '')
            cmismatch = frame_mismatch(gold['text'], ctext, gold) if ctext else 999
            ctokens, chits, cclasses = _extract_generated_relation(ctext)
            c_hyb, _ = _parse_exact(model, ctext, 'hybrid_structural', gold)
            beam_candidates.append(dict(
                text=ctext, score=candidate.get('score'),
                frame_mismatch=cmismatch,
                surface_faithful=cmismatch <= 1,
                generated_relation_tokens=chits,
                generated_fine_classes=cclasses,
                fine_relation_preserved=bool(
                    len(cclasses) == 1 and cclasses[0] == gold_fine),
                lexeme_preserved=bool(case['verb'] in set(ctokens)),
                parser_hybrid_exact=c_hyb,
            ))
        if not p_hyb:
            error_class = 'parser_contract_error'
        elif not fine_preserved:
            error_class = 'semantic_information_loss_under_audit_rubric'
        elif not rt_hyb:
            error_class = 'roundtrip_contract_error'
        else:
            error_class = 'match'
        records.append(dict(
            id=case['id'], category=case['category'], text=text,
            gold_text=gold['text'], pair_id=case.get('pair_id'),
            contrast=case.get('contrast'),
            contract_relation=case['contract_relation'],
            fine_relation=gold_fine, verb=case['verb'],
            parser_original_exact=p_orig,
            parser_hybrid_exact=p_hyb,
            parser_hybrid_prediction=pred_hyb,
            greedy_text=greedy_text,
            greedy_frame_mismatch=mismatch,
            greedy_surface_faithful=mismatch <= 1,
            greedy_relation_tokens=gen_hits,
            greedy_fine_classes=gen_classes,
            greedy_fine_relation_preserved=fine_preserved,
            greedy_lexeme_preserved=lexeme_preserved,
            roundtrip_hybrid_exact=rt_hyb,
            roundtrip_original_exact=rt_orig,
            beam_candidates=beam_candidates,
            beam_surface_faithful_any=any(c['surface_faithful'] for c in beam_candidates),
            beam_fine_preserved_any=any(c['fine_relation_preserved'] for c in beam_candidates),
            beam_lexeme_preserved_any=any(c['lexeme_preserved'] for c in beam_candidates),
            beam_roundtrip_hybrid_any=any(c['parser_hybrid_exact'] for c in beam_candidates),
            error_class=error_class,
        ))
    by_id = {r['id']: r for r in records}

    def rate(n, d):
        return n / d if d else None

    def bucket(rows):
        total = len(rows)
        return dict(
            total=total,
            parser_original_exact=sum(r['parser_original_exact'] for r in rows),
            parser_hybrid_exact=sum(r['parser_hybrid_exact'] for r in rows),
            greedy_surface_faithful=sum(r['greedy_surface_faithful'] for r in rows),
            greedy_fine_relation_preserved=sum(
                r['greedy_fine_relation_preserved'] for r in rows),
            greedy_lexeme_preserved=sum(r['greedy_lexeme_preserved'] for r in rows),
            roundtrip_hybrid_exact=sum(r['roundtrip_hybrid_exact'] for r in rows),
            beam_surface_faithful_any=sum(r['beam_surface_faithful_any'] for r in rows),
            beam_fine_preserved_any=sum(r['beam_fine_preserved_any'] for r in rows),
            beam_lexeme_preserved_any=sum(r['beam_lexeme_preserved_any'] for r in rows),
            beam_roundtrip_hybrid_any=sum(r['beam_roundtrip_hybrid_any'] for r in rows),
            parser_original_rate=rate(sum(r['parser_original_exact'] for r in rows), total),
            parser_hybrid_rate=rate(sum(r['parser_hybrid_exact'] for r in rows), total),
            greedy_fine_rate=rate(
                sum(r['greedy_fine_relation_preserved'] for r in rows), total),
            greedy_lexeme_rate=rate(sum(r['greedy_lexeme_preserved'] for r in rows), total),
            roundtrip_rate=rate(sum(r['roundtrip_hybrid_exact'] for r in rows), total),
            beam_fine_rate=rate(sum(r['beam_fine_preserved_any'] for r in rows), total),
        )

    pair_rows = []
    for pair in pairs:
        left = by_id[pair['left_id']]
        right = by_id[pair['right_id']]
        left_key = semantic_key(left['parser_hybrid_prediction'])
        right_key = semantic_key(right['parser_hybrid_prediction'])
        pair_rows.append(dict(
            label=pair['label'], contract_relation=pair['contract_relation'],
            left_fine_relation=pair['left_fine_relation'],
            right_fine_relation=pair['right_fine_relation'],
            left_id=left['id'], right_id=right['id'],
            parser_hybrid_both_exact=bool(left['parser_hybrid_exact'] and right['parser_hybrid_exact']),
            representation_distinct=bool(left_key != right_key),
            left_greedy_text=left['greedy_text'],
            right_greedy_text=right['greedy_text'],
            left_fine_preserved=left['greedy_fine_relation_preserved'],
            right_fine_preserved=right['greedy_fine_relation_preserved'],
            both_fine_preserved=bool(
                left['greedy_fine_relation_preserved'] and right['greedy_fine_relation_preserved']),
            both_roundtrip_hybrid_exact=bool(
                left['roundtrip_hybrid_exact'] and right['roundtrip_hybrid_exact']),
            left_greedy_fine_classes=left['greedy_fine_classes'],
            right_greedy_fine_classes=right['greedy_fine_classes'],
        ))
    categories = sorted({r['category'] for r in records})
    error_classes = {}
    for record in records:
        error_classes[record['error_class']] = error_classes.get(record['error_class'], 0) + 1
    return dict(
        overall=bucket(records),
        by_category={cat: bucket([r for r in records if r['category'] == cat])
                     for cat in categories},
        error_classes=error_classes,
        pairs=pair_rows,
        representation_distinct_pairs=sum(int(p['representation_distinct']) for p in pair_rows),
        representation_pair_total=len(pair_rows),
        records=records,
    )


def write_audit_sheet(folder, data):
    rows = []
    for ckpt, item in (data.get('checkpoints') or {}).items():
        for row in item['result']['records']:
            rows.append(dict(
                checkpoint=ckpt, id=row['id'], category=row['category'],
                gold_text=row['gold_text'], contract_relation=row['contract_relation'],
                gold_fine_relation=row['fine_relation'],
                generated_text=row['greedy_text'],
                generated_relation_tokens=' '.join(row['greedy_relation_tokens']),
                generated_fine_classes=' '.join(row['greedy_fine_classes']),
                greedy_fine_relation_preserved=row['greedy_fine_relation_preserved'],
                roundtrip_hybrid_exact=row['roundtrip_hybrid_exact'],
                greedy_surface_faithful=row['greedy_surface_faithful'],
                human_label='',
                human_notes='',
            ))
    path = Path(folder) / 'semantic-preservation-human-audit.csv'
    with path.open('x', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0].keys()) if rows else [])
        if rows:
            writer.writeheader()
            writer.writerows(rows)


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Semantic Information Preservation Audit: parser vs internal representation vs reverse/realizer; frozen checkpoints; fresh contrastive relation probes; no training, no loss/gradient evidence, no inference synonym dictionary.',
             f"Teacher calls — {data.get('teacher_calls', 0)}; training updates — {data.get('training_updates', 0)}.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    lines += ['## Audit scope', '',
              f"- Probes: `{data.get('cases', 0)}`; relation contrast pairs: `{data.get('pairs', 0)}`; beam width: `{data.get('beam')}`.",
              '- The explicit fine-relation vocabulary is evaluation-only; it never enters parser/mask/realizer inference. Human semantic audit remains pending.',
              '- Roundtrip hybrid exact is reported as internal consistency only, not semantic fidelity.', '']
    for name, item in (data.get('checkpoints') or {}).items():
        result = item['result']
        overall = result['overall']
        lines += [f"## Checkpoint: {name}", '',
                  f"- Version: `{item['info'].get('version')}`; step: `{item['info'].get('step')}`; integrity before/after: `{item.get('checkpoint_unchanged')}`; core unchanged: `{item.get('core_unchanged')}`.", '',
                  '| Audit metric | Value | Total |',
                  '|---|---:|---:|',
                  f"| Parser original contract exact | {overall['parser_original_exact']} | {overall['total']} |",
                  f"| Parser hybrid contract exact | {overall['parser_hybrid_exact']} | {overall['total']} |",
                  f"| Contract pair distinctions represented by parser | {result['representation_distinct_pairs']} | {result['representation_pair_total']} |",
                  f"| Greedy surface faithful (mismatch <= 1) | {overall['greedy_surface_faithful']} | {overall['total']} |",
                  f"| Greedy lexeme preserved | {overall['greedy_lexeme_preserved']} | {overall['total']} |",
                  f"| Greedy fine-relation preserved (audit rubric) | {overall['greedy_fine_relation_preserved']} | {overall['total']} |",
                  f"| Greedy roundtrip hybrid contract exact | {overall['roundtrip_hybrid_exact']} | {overall['total']} |",
                  f"| Beam fine-relation preserved any (audit rubric) | {overall['beam_fine_preserved_any']} | {overall['total']} |",
                  f"| Beam roundtrip hybrid exact any | {overall['beam_roundtrip_hybrid_any']} | {overall['total']} |",
                  f"| Error classes | `{result['error_classes']}` | |", '',
                  '### Relation pairs', '',
                  '| Pair | Contract | Fine left/right | Parser distinct | Greedy left/right | Fine preserved left/right | Both fine | Both roundtrip |',
                  '|---|---|---|---:|---|---:|---:|---:|']
        for pair in result['pairs']:
            lines.append(
                f"| {pair['label']} | {pair['contract_relation']} | "
                f"{pair['left_fine_relation']}/{pair['right_fine_relation']} | "
                f"{pair['representation_distinct']} | "
                f"`{pair['left_greedy_text']}` / `{pair['right_greedy_text']}` | "
                f"{pair['left_fine_preserved']}/{pair['right_fine_preserved']} | "
                f"{pair['both_fine_preserved']} | {pair['both_roundtrip_hybrid_exact']} |")
        lines += ['', '### By category', '',
                  '| Category | Parser hybrid | Greedy fine | Greedy lexeme | Roundtrip hybrid |',
                  '|---|---:|---:|---:|---:|']
        for cat, bucket in result['by_category'].items():
            lines.append(
                f"| {cat} | {bucket['parser_hybrid_exact']}/{bucket['total']} | "
                f"{bucket['greedy_fine_relation_preserved']}/{bucket['total']} | "
                f"{bucket['greedy_lexeme_preserved']}/{bucket['total']} | "
                f"{bucket['roundtrip_hybrid_exact']}/{bucket['total']} |")
        lines += ['', '### Examples of semantic loss despite contract roundtrip', '']
        shown = 0
        for row in result['records']:
            if (row['roundtrip_hybrid_exact']
                    and not row['greedy_fine_relation_preserved']
                    and shown < 12):
                shown += 1
                lines.append(
                    f"- `{row['id']}`: `{row['gold_text']}` -> `{row['greedy_text']}`; "
                    f"gold fine=`{row['fine_relation']}`, generated classes=`{row['greedy_fine_classes']}`, "
                    f"lexeme_preserved={row['greedy_lexeme_preserved']}, roundtrip_hybrid={row['roundtrip_hybrid_exact']}.")
        lines.append('')
    lines += ['## Scope note', '',
              'This audit separates parser contract accuracy, representational capacity of Semantic Contract v2, reverse/realizer lexical/fine-relation preservation, and contract roundtrip consistency. The evaluation-only fine-relation rubric is not an inference synonym dictionary; human semantic audit remains pending. No checkpoint is modified; no training; promotion remains NONE.', '']
    with (folder / 'REPORT.md').open('x', encoding='utf-8') as stream:
        stream.write('\n'.join(lines) + '\n')


def archive(folder):
    with ZipFile(folder / 'results.zip', 'x', ZIP_DEFLATED, compresslevel=5) as zip:
        for path in sorted(folder.rglob('*')):
            if path.is_file() and path.suffix != '.zip':
                zip.write(path, 'run/' + path.relative_to(folder).as_posix(),
                          compress_type=ZIP_STORED if path.suffix == '.pt' else ZIP_DEFLATED)
        for path in HERE.iterdir():
            if path.suffix in ('.py', '.md'):
                zip.write(path, 'source/' + VERSION + '/' + path.name)
        for path in SOURCE_FILES:
            if path.is_file():
                zip.write(path, 'source/' + VERSION + '/reused/' + path.name)


def main():
    import torch
    from study091r4 import setup
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--beam', type=int, choices=(4, 8, 16, 32), default=8)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-131R2/runs')
    args.out = path
    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out)
    result = dict(version=VERSION, status='FAIL', promotion='NONE',
                  teacher_calls=0, training_updates=0,
                  beam=args.beam, command=[sys.executable, *sys.argv])
    start = time.monotonic()
    try:
        write(args.out / 'manifest.json',
              dict(version=VERSION, parent_sha256=PARENT_SHA,
                   source={p.name: sha(p) for p in HERE.iterdir()
                           if p.suffix in ('.py', '.md')},
                   reused_source={str(p.relative_to(ROOT)): sha(p)
                                  for p in SOURCE_FILES if p.is_file()}))
        cases, pairs = build_cases()
        write(args.out / 'cases.json', dict(count=len(cases), pairs=pairs, cases=cases))
        emit('CASES', dict(count=len(cases), pairs=len(pairs),
                           categories=sorted({c['category'] for c in cases})))
        release, core, base, lexical, family, head = setup(args.device)
        emit('SETUP', dict(device=args.device))
        checkpoints = {}
        detailed = {}
        try:
            for name, ckpt_path in DEFAULT_CHECKPOINTS:
                model, info = load_checkpoint(ckpt_path, core)
                evaluated = evaluate_checkpoint(model, cases, pairs, args.beam)
                detailed[name] = evaluated['records']
                unchanged = sha(ckpt_path) == info['sha256']
                core_unchanged = bool(core.unchanged())
                checkpoints[name] = dict(
                    info=info,
                    checkpoint_unchanged=bool(unchanged),
                    core_unchanged=core_unchanged,
                    result=dict(
                        overall=evaluated['overall'],
                        by_category=evaluated['by_category'],
                        error_classes=evaluated['error_classes'],
                        pairs=evaluated['pairs'],
                        representation_distinct_pairs=evaluated['representation_distinct_pairs'],
                        representation_pair_total=evaluated['representation_pair_total'],
                    ),
                )
                emit('EVALUATED', dict(
                    checkpoint=name, overall=evaluated['overall'],
                    error_classes=evaluated['error_classes'],
                    representation_distinct_pairs=evaluated['representation_distinct_pairs']))
                del model
                gc.collect()
                if args.device == 'cuda':
                    torch.cuda.empty_cache()
            result.update(
                status='DIAGNOSTIC',
                cases=len(cases), pairs=len(pairs),
                checkpoints=checkpoints,
                historical_unchanged=bool(core.unchanged()),
                note=('NEXUS-131R2 semantic information preservation audit; '
                      'NEXUS-115 reverse checkpoint included; no training; '
                      'promotion NONE.'),
            )
            write(args.out / 'results.json', dict(
                version=VERSION, checkpoints=detailed))
        finally:
            del release, core, base, lexical, family, head
    except Exception:
        result.update(status='FAIL', error=traceback.format_exc())
        emit('ERROR', dict(detail=result['error']))
    result['seconds'] = time.monotonic() - start
    write(args.out / 'summary.json', result)
    if result.get('status') == 'DIAGNOSTIC':
        # Report needs records; load details into summary view only for report.
        detailed = json.loads((args.out / 'results.json').read_text(encoding='utf-8'))
        for name, item in result['checkpoints'].items():
            item['result']['records'] = detailed['checkpoints'][name]
    report(args.out, result)
    if result.get('status') == 'DIAGNOSTIC':
        write_audit_sheet(args.out, result)
    emit('DONE', dict(status=result['status'], folder=str(args.out)))
    archive(args.out)
    return int('error' in result)


if __name__ == '__main__':
    raise SystemExit(main())
