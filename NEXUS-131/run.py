"""NEXUS-131 owner entry: language component diagnostic parser vs reverse/realizer.

Frozen NEXUS-115 parse and NEXUS-116R1 composed checkpoints evaluated on fresh
in-contract probes. Separates:
- parser semantics on gold text (original and hybrid structural mask);
- reverse/realizer surface fidelity from gold frame (greedy and beam);
- roundtrip composed behavior;
- component error attribution.
No training, no loss/gradient evidence, no HRL Frontier substitution for
language components, no external LLM; promotion NONE.
"""

import argparse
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
    'NEXUS-131', 'NEXUS-118R1', 'NEXUS-118', 'NEXUS-117R2', 'NEXUS-117R1',
    'NEXUS-117', 'NEXUS-116R1', 'NEXUS-116', 'NEXUS-115', 'NEXUS-114R1',
    'NEXUS-114', 'NEXUS-113R1', 'NEXUS-113', 'NEXUS-112', 'NEXUS-111R1',
    'NEXUS-111', 'NEXUS-110', 'NEXUS-109R1', 'NEXUS-109', 'NEXUS-108R1',
    'NEXUS-108', 'NEXUS-107R2', 'NEXUS-107R1', 'NEXUS-107', 'NEXUS-106',
    'NEXUS-105R1', 'NEXUS-105', 'NEXUS-100R1', 'NEXUS-100', 'NEXUS-099',
    'NEXUS-098', 'NEXUS-097R1', 'NEXUS-097', 'NEXUS-096R1', 'NEXUS-096',
    'NEXUS-095R1', 'NEXUS-095', 'NEXUS-094R2', 'NEXUS-094R1', 'NEXUS-094',
    'NEXUS-093', 'NEXUS-092R1', 'NEXUS-092', 'NEXUS-091R4', 'NEXUS-091R3',
    'NEXUS-091R2', 'NEXUS-081R1', 'NEXUS-081', 'NEXUS-090R4', 'NEXUS-090R3',
    'NEXUS-090R2', 'NEXUS-090R1', 'NEXUS-090', 'NEXUS-088', 'NEXUS-087',
    'NEXUS-086R2', 'NEXUS-086R1', 'NEXUS-086', 'NEXUS-085', 'NEXUS-083R2-E',
    'NEXUS-080-C-R3', '')]
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

from cognition094 import PARENT_SHA
from corpus091r3 import load, sha, write
from model115 import Factor115
from model113 import semantic_key
from epistemic114 import frame_mismatch
from dynamic118 import parse_variant
from realizer116 import greedy_composed_text, composed_candidates
from probes131 import build_cases


VERSION = 'NEXUS-131'
DEFAULT_CHECKPOINTS = (
    ('NEXUS-115-parse', ROOT / 'NEXUS-115/runs/predicate-v1/parse-step-0512.pt'),
    ('NEXUS-116R1-composed', ROOT / 'NEXUS-116R1/runs/composed-v1/composed-step-0256.pt'),
)
SOURCE_FILES = (
    ROOT / 'NEXUS-118/dynamic118.py',
    ROOT / 'NEXUS-116R1/realizer116.py',
    ROOT / 'NEXUS-115/model115.py',
    ROOT / 'NEXUS-114/epistemic114.py',
    ROOT / 'NEXUS-113/corpus113.py',
)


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
        seed=record.get('seed'), vocabulary_size=len(record.get('vocabulary', [])),
        entity_words=len(model.entity_words),
        parameter_count=sum(p.numel() for p in model.parameters()),
    )
    return model, info


def _is_exact(frame, gold):
    return bool(frame) and semantic_key(frame) == semantic_key(gold)


def _parse_exact(model, text, variant, gold):
    if not text:
        return False, None
    frame, _masked = parse_variant(model, text, variant)
    return _is_exact(frame, gold), frame


def evaluate_checkpoint(model, cases, pairs, beam):
    records = []
    for case in cases:
        gold = case['gold']
        text = case['text']
        p_orig, pred_orig = _parse_exact(model, text, 'original', gold)
        p_hyb, pred_hyb = _parse_exact(model, text, 'hybrid_structural', gold)
        error = None
        try:
            greedy_tokens = greedy_composed_text(model, gold, max_len=32)
            greedy_text = ' '.join(greedy_tokens)
        except Exception as exc:
            greedy_text = ''
            error = str(exc)
        mismatch = frame_mismatch(gold['text'], greedy_text, gold) if greedy_text else 999
        surface_faithful = bool(greedy_text) and mismatch <= 1
        rt_hyb, rt_hyb_pred = _parse_exact(
            model, greedy_text, 'hybrid_structural', gold)
        rt_orig, rt_orig_pred = _parse_exact(
            model, greedy_text, 'original', gold)
        beam_candidates = []
        try:
            raw_candidates = composed_candidates(model, gold, width=beam, max_len=32)
        except Exception as exc:
            raw_candidates = []
            error = str(exc)
        for candidate in raw_candidates:
            ctext = candidate.get('text', '')
            cmismatch = frame_mismatch(gold['text'], ctext, gold) if ctext else 999
            c_hyb, c_hyb_pred = _parse_exact(
                model, ctext, 'hybrid_structural', gold)
            c_orig, c_orig_pred = _parse_exact(
                model, ctext, 'original', gold)
            beam_candidates.append(dict(
                text=ctext, score=candidate.get('score'),
                frame_mismatch=cmismatch,
                surface_faithful=cmismatch <= 1,
                parser_hybrid_exact=c_hyb,
                parser_original_exact=c_orig,
            ))
        if not p_hyb:
            error_class = 'parser_semantic_error'
        elif not surface_faithful:
            error_class = 'reverse_realizer_error'
        elif not rt_hyb:
            error_class = 'roundtrip_parser_error'
        else:
            error_class = 'match'
        records.append(dict(
            id=case['id'], category=case['category'], text=text,
            gold_text=gold['text'], polarity=gold['polarity'],
            pair_id=case.get('pair_id'), contrast=case.get('contrast'),
            parser_original_exact=p_orig,
            parser_hybrid_exact=p_hyb,
            parser_original_prediction=pred_orig,
            parser_hybrid_prediction=pred_hyb,
            greedy_text=greedy_text,
            greedy_frame_mismatch=mismatch,
            reverse_surface_faithful=surface_faithful,
            roundtrip_hybrid_exact=rt_hyb,
            roundtrip_original_exact=rt_orig,
            beam_candidates=beam_candidates,
            beam_surface_faithful_any=any(c['surface_faithful'] for c in beam_candidates),
            beam_roundtrip_hybrid_any=any(c['parser_hybrid_exact'] for c in beam_candidates),
            beam_roundtrip_original_any=any(c['parser_original_exact'] for c in beam_candidates),
            error_class=error_class,
            error=error,
        ))
    by_id = {row['id']: row for row in records}

    def rate(n, d):
        return n / d if d else None

    def bucket(rows):
        total = len(rows)
        return dict(
            total=total,
            parser_original_exact=sum(r['parser_original_exact'] for r in rows),
            parser_hybrid_exact=sum(r['parser_hybrid_exact'] for r in rows),
            reverse_surface_faithful=sum(r['reverse_surface_faithful'] for r in rows),
            roundtrip_hybrid_exact=sum(r['roundtrip_hybrid_exact'] for r in rows),
            roundtrip_original_exact=sum(r['roundtrip_original_exact'] for r in rows),
            beam_surface_faithful_any=sum(r['beam_surface_faithful_any'] for r in rows),
            beam_roundtrip_hybrid_any=sum(r['beam_roundtrip_hybrid_any'] for r in rows),
            beam_roundtrip_original_any=sum(r['beam_roundtrip_original_any'] for r in rows),
            parser_original_rate=rate(sum(r['parser_original_exact'] for r in rows), total),
            parser_hybrid_rate=rate(sum(r['parser_hybrid_exact'] for r in rows), total),
            reverse_surface_rate=rate(sum(r['reverse_surface_faithful'] for r in rows), total),
            roundtrip_hybrid_rate=rate(sum(r['roundtrip_hybrid_exact'] for r in rows), total),
            roundtrip_original_rate=rate(sum(r['roundtrip_original_exact'] for r in rows), total),
            beam_surface_rate=rate(sum(r['beam_surface_faithful_any'] for r in rows), total),
            beam_roundtrip_hybrid_rate=rate(sum(r['beam_roundtrip_hybrid_any'] for r in rows), total),
        )

    categories = sorted({row['category'] for row in records})
    polars = sorted({row['polarity'] for row in records})
    error_classes = {}
    for row in records:
        error_classes[row['error_class']] = error_classes.get(row['error_class'], 0) + 1
    pair_rows = []
    for pair in pairs:
        left = by_id[pair['left_id']]
        right = by_id[pair['right_id']]
        pair_rows.append(dict(
            label=pair['label'], contrast=pair['contrast'],
            parser_hybrid_both_exact=bool(left['parser_hybrid_exact'] and right['parser_hybrid_exact']),
            parser_hybrid_distinct=bool(
                semantic_key(left['parser_hybrid_prediction']) != semantic_key(right['parser_hybrid_prediction'])),
            reverse_surface_both_faithful=bool(
                left['reverse_surface_faithful'] and right['reverse_surface_faithful']),
            roundtrip_hybrid_both_exact=bool(
                left['roundtrip_hybrid_exact'] and right['roundtrip_hybrid_exact']),
        ))
    return dict(
        overall=bucket(records),
        by_category={cat: bucket([r for r in records if r['category'] == cat])
                     for cat in categories},
        by_polarity={pol: bucket([r for r in records if r['polarity'] == pol])
                     for pol in polars},
        error_classes=error_classes,
        pairs=pair_rows,
        records=records,
    )


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Language component diagnostic: parser vs reverse/realizer; frozen checkpoints; fresh in-contract probes; no training; no loss/gradient evidence; no HRL substitution for language components.',
             f"Teacher calls — {data.get('teacher_calls', 0)}; training updates — {data.get('training_updates', 0)}.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    lines += ['## Probe suite', '',
              f"- Probes: `{data.get('cases', 0)}`; contrastive pairs: `{data.get('pairs', 0)}`; beam width: `{data.get('beam')}`.",
              '- Gold frames are scoring-only; no gold enters parser, reverse or realizer inference.', '']
    for name, item in (data.get('checkpoints') or {}).items():
        overall = item['result']['overall']
        lines += [f"## Checkpoint: {name}", '',
                  f"- Version: `{item['info'].get('version')}`; step: `{item['info'].get('step')}`; integrity before/after: `{item.get('checkpoint_unchanged')}`.", '',
                  '### Component metrics', '',
                  '| Metric | Value | Total |',
                  '|---|---:|---:|',
                  f"| Parser original exact | {overall['parser_original_exact']} | {overall['total']} |",
                  f"| Parser hybrid structural exact | {overall['parser_hybrid_exact']} | {overall['total']} |",
                  f"| Reverse greedy surface faithful | {overall['reverse_surface_faithful']} | {overall['total']} |",
                  f"| Roundtrip hybrid exact after greedy | {overall['roundtrip_hybrid_exact']} | {overall['total']} |",
                  f"| Roundtrip original exact after greedy | {overall['roundtrip_original_exact']} | {overall['total']} |",
                  f"| Beam surface faithful any | {overall['beam_surface_faithful_any']} | {overall['total']} |",
                  f"| Beam roundtrip hybrid exact any | {overall['beam_roundtrip_hybrid_any']} | {overall['total']} |",
                  f"| Beam roundtrip original exact any | {overall['beam_roundtrip_original_any']} | {overall['total']} |", '',
                  '### Component error attribution', '',
                  f"- `{item['result']['error_classes']}`.", '',
                  '### By category', '',
                  '| Category | Parser hybrid | Reverse surface | Roundtrip hybrid | Beam roundtrip hybrid |',
                  '|---|---:|---:|---:|---:|']
        for cat, bucket in item['result']['by_category'].items():
            lines.append(
                f"| {cat} | {bucket['parser_hybrid_exact']}/{bucket['total']} | "
                f"{bucket['reverse_surface_faithful']}/{bucket['total']} | "
                f"{bucket['roundtrip_hybrid_exact']}/{bucket['total']} | "
                f"{bucket['beam_roundtrip_hybrid_any']}/{bucket['total']} |")
        lines += ['', '### By polarity', '',
                  '| Polarity | Parser hybrid | Reverse surface | Roundtrip hybrid | Beam roundtrip hybrid |',
                  '|---|---:|---:|---:|---:|']
        for pol, bucket in item['result']['by_polarity'].items():
            lines.append(
                f"| {pol} | {bucket['parser_hybrid_exact']}/{bucket['total']} | "
                f"{bucket['reverse_surface_faithful']}/{bucket['total']} | "
                f"{bucket['roundtrip_hybrid_exact']}/{bucket['total']} | "
                f"{bucket['beam_roundtrip_hybrid_any']}/{bucket['total']} |")
        lines += ['', '### Contrastive pairs', '',
                  '| Pair | Contrast | Parser both exact | Parser distinct | Reverse surface both | Roundtrip both exact |',
                  '|---|---|---:|---:|---:|---:|']
        for row in item['result']['pairs']:
            lines.append(
                f"| {row['label']} | {row['contrast']} | "
                f"{row['parser_hybrid_both_exact']} | {row['parser_hybrid_distinct']} | "
                f"{row['reverse_surface_both_faithful']} | {row['roundtrip_hybrid_both_exact']} |")
        lines += ['', '### Error examples (first 8 per class)', '']
        seen_classes = {}
        for row in item['result']['records']:
            cls = row['error_class']
            if cls == 'match' or seen_classes.get(cls, 0) >= 8:
                continue
            seen_classes[cls] = seen_classes.get(cls, 0) + 1
            lines.append(
                f"- `{cls}` `{row['id']}`: input=`{row['text']}`; greedy=`{row['greedy_text']}`; mismatch={row['greedy_frame_mismatch']}; parser_hybrid={row['parser_hybrid_exact']}; roundtrip_hybrid={row['roundtrip_hybrid_exact']}.")
        lines.append('')
    lines += ['## Scope note', '',
              'This is an inference-only component diagnostic on frozen historical checkpoints. It distinguishes parser-frame semantics, reverse/realizer surface fidelity and composed roundtrip behavior; it does not use loss/gradient curves as evidence, does not train, does not modify checkpoints and does not establish general language competence. Promotion remains NONE.', '']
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
        parser.error('--out must be a child of NEXUS-131/runs')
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
        write(args.out / 'cases.json', dict(
            count=len(cases), pairs=pairs, cases=cases))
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
                        by_polarity=evaluated['by_polarity'],
                        error_classes=evaluated['error_classes'],
                        pairs=evaluated['pairs'],
                    ),
                )
                emit('EVALUATED', dict(
                    checkpoint=name, overall=evaluated['overall'],
                    error_classes=evaluated['error_classes']))
                del model
                gc.collect()
                if args.device == 'cuda':
                    torch.cuda.empty_cache()
            result.update(
                status='DIAGNOSTIC',
                cases=len(cases), pairs=len(pairs),
                checkpoints=checkpoints,
                historical_unchanged=bool(core.unchanged()),
                note=('NEXUS-131 parser vs reverse/realizer component diagnostic; '
                      'frozen checkpoints; fresh in-contract probes; no training; '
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
    report(args.out, result)
    emit('DONE', dict(status=result['status'], folder=str(args.out)))
    archive(args.out)
    return int('error' in result)


if __name__ == '__main__':
    raise SystemExit(main())
