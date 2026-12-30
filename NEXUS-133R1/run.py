"""NEXUS-133R1 owner entry: NEXUS-133 logging fix.

Same inference-only transfer diagnostic as NEXUS-133.  Fixes the
`emit(stage, **fields)` calls that passed a positional dict; evaluation, probes,
frozen checkpoints and protocol are unchanged.  No training, no checkpoint
modification, no HRL Frontier invocation; promotion remains NONE.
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
    'NEXUS-133R1', 'NEXUS-133', 'NEXUS-132', 'NEXUS-118R1', 'NEXUS-118',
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
from probes133 import build_cases
from transfer133 import (ACTIVE_NAME, ANCHOR_NAME, DEFAULT_CHECKPOINT_DIR,
                         evaluate_cases, load_checkpoint, write_human_audit)


VERSION = 'NEXUS-133R1'
REUSED_FILES = (
    ROOT / 'NEXUS-133/probes133.py',
    ROOT / 'NEXUS-133/transfer133.py',
    ROOT / 'NEXUS-132/corpus132.py',
    ROOT / 'NEXUS-132/model132.py',
    ROOT / 'NEXUS-110/model110.py',
    ROOT / 'NEXUS-093/language093.py',
)


def log(folder, display):
    def emit(stage, **fields):
        line = json.dumps(dict(stage=stage, **fields), ensure_ascii=True,
                          allow_nan=False)
        with (folder / 'diagnostics.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(line + '\n')
        if display:
            print(line, flush=True)
    return emit


def _fmt(bucket, count_key, rate_key):
    if not bucket or not bucket.get('gold_defined'):
        return 'n/a'
    n = bucket.get(count_key, 0)
    total = bucket['gold_defined']
    rate = bucket.get(rate_key)
    if rate is None:
        return f'{n}/{total}'
    return f'{n}/{total} ({rate:.1%})'


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Inference-only transfer diagnostic on frozen NEXUS-132 contract-v3 checkpoints.',
             'NEXUS-133R1 fixes the logging-only emit-call bug of NEXUS-133; probes, checkpoints, metrics and protocol are unchanged.',
             'No training; no optimizer updates; no checkpoint modification; no external LLM; no HRL substitution.',
             'Gold frames are scoring-only; human semantic labels remain pending.',
             f"Teacher calls — {data.get('teacher_calls', 0)}; training updates — {data.get('training_updates', 0)}; promotion — `{data.get('promotion', 'NONE')}`.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    checkpoints = data.get('checkpoints') or {}
    if checkpoints:
        lines += ['## Frozen checkpoints', '',
                  '| Role | Version | Step | SHA-256 | Integrity after |',
                  '|---|---|---:|---|---:|']
        for role, info in checkpoints.items():
            unchanged = info.get('unchanged')
            lines.append(
                f"| {role} | {info.get('version')} | {info.get('step')} | "
                f"`{info.get('sha256')}` | {unchanged} |")
        lines += ['', f"Historical core unchanged: `{data.get('historical_unchanged')}`; "
                      f"checkpoint integrity: `{data.get('checkpoint_integrity')}`.", '']
    lines += ['## Transfer categories', '',
              'The frozen NEXUS-132 model was not retrained.  In-domain controls check retention; '
              'the other categories test transfer boundaries.  Ambiguity and multi-relation probes are out-of-contract and are reported separately.', '']
    overall = data.get('overall_contract')
    if overall:
        lines += ['### Overall contract-gold probes', '',
                  '| Metric | Value |', '|---|---:|',
                  f"| Structural parse exact | {_fmt(overall, 'parser_structural_exact', 'parser_structural_rate')} |",
                  f"| Structural relation exact | {_fmt(overall, 'parser_structural_relation_exact', 'parser_structural_relation_rate')} |",
                  f"| Entity-mask parse exact | {_fmt(overall, 'parser_entity_mask_exact', 'parser_entity_mask_rate')} |",
                  f"| Raw-no-mask parse exact | {_fmt(overall, 'parser_raw_exact', 'parser_raw_rate')} |",
                  f"| Anchor parse exact | {_fmt(overall, 'parser_anchor_exact', 'parser_anchor_rate')} |",
                  f"| Greedy parse exact | {_fmt(overall, 'greedy_parse_exact', 'greedy_parse_rate')} |",
                  f"| Greedy relation exact | {_fmt(overall, 'greedy_relation_exact', 'greedy_relation_rate')} |",
                  f"| Greedy lexeme preserved | {_fmt(overall, 'greedy_lexeme_preserved', 'greedy_lexeme_rate')} |",
                  f"| Greedy exact text | {_fmt(overall, 'greedy_exact_text', 'greedy_exact_text_rate')} |",
                  f"| Beam relation-exact any | {_fmt(overall, 'beam_relation_exact_any', 'beam_relation_rate')} |",
                  f"| Beam lexeme-verified any | {_fmt(overall, 'beam_lexeme_verified_any', 'beam_lexeme_rate')} |", '']
    by_category = data.get('by_category') or {}
    if by_category:
        lines += ['### By category', '',
                  '| Category | Rows | Gold rows | Structural exact | Relation exact | Entity-mask exact | Raw exact | Greedy relation | Greedy lexeme | Greedy exact text | Beam relation any |',
                  '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for category, bucket in sorted(by_category.items()):
            lines.append(
                f"| {category} | {bucket['total']} | {bucket['gold_defined']} | "
                f"{_fmt(bucket, 'parser_structural_exact', 'parser_structural_rate')} | "
                f"{_fmt(bucket, 'parser_structural_relation_exact', 'parser_structural_relation_rate')} | "
                f"{_fmt(bucket, 'parser_entity_mask_exact', 'parser_entity_mask_rate')} | "
                f"{_fmt(bucket, 'parser_raw_exact', 'parser_raw_rate')} | "
                f"{_fmt(bucket, 'greedy_relation_exact', 'greedy_relation_rate')} | "
                f"{_fmt(bucket, 'greedy_lexeme_preserved', 'greedy_lexeme_rate')} | "
                f"{_fmt(bucket, 'greedy_exact_text', 'greedy_exact_text_rate')} | "
                f"{_fmt(bucket, 'beam_relation_exact_any', 'beam_relation_rate')} |")
        lines.append('')
    out = data.get('out_of_contract')
    if out:
        lines += ['### Out-of-contract probes', '',
                  f"- Rows: `{out['total']}`; forced commitments: `{out['forced_commit']}`; "
                  f"abstention/uncertainty supported: `{out['abstain_supported']}`.",
                  '- These probes are not scored as ordinary semantic exactness; they expose the '
                  'single-frame, no-abstention boundary of the frozen component.', '']
    by_relation = data.get('by_relation') or {}
    if by_relation:
        lines += ['## By gold relation (contract-gold probes)', '',
                  '| Relation | Gold rows | Structural exact | Relation exact | Greedy relation | Greedy lexeme |',
                  '|---|---:|---:|---:|---:|---:|']
        for relation, bucket in sorted(by_relation.items()):
            lines.append(
                f"| {relation} | {bucket['gold_defined']} | "
                f"{_fmt(bucket, 'parser_structural_exact', 'parser_structural_rate')} | "
                f"{_fmt(bucket, 'parser_structural_relation_exact', 'parser_structural_relation_rate')} | "
                f"{_fmt(bucket, 'greedy_relation_exact', 'greedy_relation_rate')} | "
                f"{_fmt(bucket, 'greedy_lexeme_preserved', 'greedy_lexeme_rate')} |")
        lines.append('')
    pairs = data.get('pairs') or []
    if pairs:
        lines += ['## Unseen-lexeme contrast pairs', '',
                  '| Pair | Left/right relation | Structural both exact | Structural distinct | Greedy both relation | Greedy both lexeme | Beam both relation |',
                  '|---|---|---:|---:|---:|---:|---:|']
        for pair in pairs:
            lines.append(
                f"| {pair['label']} | {pair['left_relation']}/{pair['right_relation']} | "
                f"{pair['parser_structural_both_exact']} | "
                f"{pair['parser_structural_distinct']} | "
                f"{pair['greedy_both_relation_exact']} | "
                f"{pair['greedy_both_lexeme_preserved']} | "
                f"{pair['beam_both_relation_exact']} |")
        lines.append('')
    forced = [record for record in data.get('records', [])
              if record.get('forced_commit')]
    if forced:
        lines += ['### Forced commitments on ambiguous/multi-relation input', '']
        for row in forced[:12]:
            lines.append(
                f"- `{row['category']}` `{row['text']}` -> forced relation "
                f"`{row.get('forced_relation')}`, text `{row.get('greedy_text')}`; "
                f"abstention supported: `{row.get('abstain_supported')}`.")
        lines.append('')
    if data.get('human_audit_file'):
        lines += ['## Human audit', '',
                  f"- Sheet: `{data['human_audit_file']}`; labels: "
                  f"`{data.get('human_audit_labels', 'PENDING')}`.", '']
    if data.get('gates'):
        lines += ['## Diagnostic gates', '', f"`{data['gates']}`", '']
    lines += ['## HRL Frontier note', '',
              '- NEXUS-133R1 does **not** invoke HRL Frontier: this is a language-component transfer diagnostic.',
              '- Frontier integration is deliberately deferred to NEXUS-134 so the transfer variable is not confounded with Frontier selection/recovery.',
              '- See `NEXUS-133/HRL_NEXT.md` for the proposed Frontier handoff protocol and acceptance tests.', '',
              '## Scope and limits', '',
              '- Frozen NEXUS-132 contract-v3 checkpoints; synthetic domain; not general language.',
              '- In-domain controls test retention; unseen lexemes, paraphrases, ambiguity and multi-relation are transfer/boundary probes.',
              '- No loss/gradient evidence; no promotion; human semantic labels pending.', '']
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
        for path in REUSED_FILES:
            if path.is_file():
                zip.write(path, 'source/' + VERSION + '/reused/' + path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--beam', type=int, choices=(4, 8, 16, 32), default=16)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--checkpoint-dir', type=Path,
                        default=DEFAULT_CHECKPOINT_DIR)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-133R1/runs')
    args.out = path
    checkpoint_dir = args.checkpoint_dir.resolve()
    from study091r4 import setup

    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out, True)
    result = dict(version=VERSION, status='FAIL', promotion='NONE',
                  teacher_calls=0, training_updates=0,
                  command=[sys.executable, *sys.argv])
    start = time.monotonic()
    setup_objects = None
    try:
        write(args.out / 'manifest.json',
              dict(version=VERSION, parent_sha256=PARENT_SHA,
                   checkpoint_dir=str(checkpoint_dir),
                   checkpoint_names=dict(anchor=ANCHOR_NAME, active=ACTIVE_NAME),
                   source={p.name: sha(p) for p in HERE.iterdir()
                           if p.suffix in ('.py', '.md')},
                   reused_source={str(p.relative_to(ROOT)): sha(p)
                                  for p in REUSED_FILES if p.is_file()}))
        cases, pairs = build_cases()
        write(args.out / 'cases.json',
              dict(count=len(cases), pairs=pairs, cases=cases))
        emit('CASES', count=len(cases), pairs=len(pairs),
             categories=sorted({case['category'] for case in cases}))
        release, core, base, lexical, family, head = setup(args.device)
        setup_objects = (release, core, base, lexical, family, head)
        emit('SETUP', device=args.device)
        anchor, anchor_info = load_checkpoint(checkpoint_dir / ANCHOR_NAME, core)
        active, active_info = load_checkpoint(checkpoint_dir / ACTIVE_NAME, core)
        emit('CHECKPOINTS', anchor=anchor_info, active=active_info)
        evaluation = evaluate_cases(active, anchor, cases, pairs,
                                    width=args.beam)
        anchor_info['unchanged'] = (
            sha(Path(anchor_info['path'])) == anchor_info['sha256'])
        active_info['unchanged'] = (
            sha(Path(active_info['path'])) == active_info['sha256'])
        historical_unchanged = bool(core.unchanged())
        checkpoint_integrity = bool(anchor_info['unchanged']
                                    and active_info['unchanged'])
        checkpoints = dict(parse_anchor=anchor_info, reverse_active=active_info)
        write(args.out / 'results.json', dict(
            version=VERSION, checkpoints=checkpoints, evaluation=evaluation))
        write_human_audit(args.out, evaluation['records'])
        in_domain = evaluation['by_category'].get('in_domain_control', {})
        held_out = evaluation['by_category'].get('held_out_combination', {})
        gates = dict(
            checkpoint_integrity=checkpoint_integrity,
            historical_unchanged=historical_unchanged,
            in_domain_structural_exact=(
                (in_domain.get('parser_structural_rate') or 0.0) >= 0.95),
            in_domain_relation_exact=(
                (in_domain.get('parser_structural_relation_rate') or 0.0) >= 0.95),
            in_domain_anchor_exact=(
                (in_domain.get('parser_anchor_rate') or 0.0) >= 0.95),
            held_out_structural_exact=(
                (held_out.get('parser_structural_rate') or 0.0) >= 0.95),
        )
        result.update(
            status='DIAGNOSTIC',
            cases=len(cases),
            pair_total=len(pairs),
            checkpoints=checkpoints,
            checkpoint_integrity=checkpoint_integrity,
            historical_unchanged=historical_unchanged,
            by_category=evaluation['by_category'],
            by_relation=evaluation['by_relation'],
            overall_contract=evaluation['overall_contract'],
            out_of_contract=evaluation['out_of_contract'],
            pairs=evaluation['pairs'],
            gates=gates,
            human_audit_file='semantic-preservation-human-audit.csv',
            human_audit_labels='PENDING',
            note=('NEXUS-133R1 inference-only transfer diagnostic on frozen '
                  'NEXUS-132 contract-v3 checkpoints; logging-only fix over '
                  'NEXUS-133; no training; no HRL Frontier invocation; no '
                  'external LLM; human labels pending; promotion NONE.'))
        emit('EVALUATED', cases=len(cases),
             categories=evaluation['categories'], gates=gates,
             human_audit_file=result['human_audit_file'])
    except Exception:
        result.update(status='FAIL', error=traceback.format_exc())
        emit('ERROR', detail=result['error'])
    result['seconds'] = time.monotonic() - start
    try:
        if 'evaluation' in locals():
            result['records'] = [
                dict(category=row['category'], id=row['id'],
                     text=row['text'], forced_commit=row.get('forced_commit'),
                     forced_relation=row.get('forced_relation'),
                     greedy_text=row.get('greedy_text'),
                     abstain_supported=row.get('abstain_supported'))
                for row in evaluation['records']
            ]
    except Exception:
        pass
    write(args.out / 'summary.json', result)
    report(args.out, result)
    emit('DONE', status=result['status'], folder=str(args.out))
    archive(args.out)
    if setup_objects is not None:
        del setup_objects
        gc.collect()
    return int('error' in result)


if __name__ == '__main__':
    raise SystemExit(main())
