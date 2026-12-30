"""NEXUS-129 owner entry point: fresh language generalization + mask causal audit.

Evaluates frozen NEXUS-115 and NEXUS-116R1 checkpoints independently on fresh
in-contract probes and contrastive pairs; compares NEXUS-118 dynamic-binding
variants plus causal mask ablations (predicate-masked, raw-no-mask).
No training, optimizer update, checkpoint modification, gold leakage or
external LLM. Promotion remains NONE.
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
    'NEXUS-129', 'NEXUS-118R1', 'NEXUS-118', 'NEXUS-117R2', 'NEXUS-117R1',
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
from corpus091r3 import sha, write
from model115 import Factor115
from model113 import semantic_key
from probes129 import build_cases
from masks129 import VARIANTS129, evaluate_variant_129


VERSION = 'NEXUS-129'
DEFAULT_CHECKPOINTS = (
    ('NEXUS-115-parse', ROOT / 'NEXUS-115/runs/predicate-v1/parse-step-0512.pt'),
    ('NEXUS-116R1-composed', ROOT / 'NEXUS-116R1/runs/composed-v1/composed-step-0256.pt'),
)
SOURCE_FILES = (
    ROOT / 'NEXUS-118/probes118.py',
    ROOT / 'NEXUS-118/dynamic118.py',
    ROOT / 'NEXUS-113/corpus113.py',
    ROOT / 'NEXUS-109R1/corpus109r1.py',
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
        path=str(path), sha256=digest, sidecar_sha256=receipt,
        version=record.get('version'), stage=record.get('stage'),
        step=record.get('step'), seed=record.get('seed'),
        vocabulary_size=len(record.get('vocabulary', [])),
        entity_words=len(model.entity_words),
        parameter_count=sum(p.numel() for p in model.parameters()),
    )
    return model, record, info


def pair_results(pairs, records_by_id):
    rows = []
    for pair in pairs:
        left = records_by_id[pair['left_id']]
        right = records_by_id[pair['right_id']]
        left_key = semantic_key(left['predicted'])
        right_key = semantic_key(right['predicted'])
        distinct = bool(left_key != right_key)
        both_exact = bool(left['exact'] and right['exact'])
        rows.append(dict(
            label=pair['label'], contrast=pair['contrast'],
            left_id=pair['left_id'], right_id=pair['right_id'],
            left_exact=bool(left['exact']), right_exact=bool(right['exact']),
            both_exact=both_exact, distinct=distinct,
            exact_and_distinct=bool(both_exact and distinct),
        ))
    return dict(
        total=len(rows),
        both_exact=sum(int(row['both_exact']) for row in rows),
        distinct=sum(int(row['distinct']) for row in rows),
        exact_and_distinct=sum(int(row['exact_and_distinct']) for row in rows),
        records=rows,
    )


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Fresh in-contract language generalization + causal mask audit; frozen checkpoints; no training; no gold leakage.',
             f"Teacher calls — {data.get('teacher_calls', 0)}; training updates — {data.get('training_updates', 0)}.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    lines += ['## Probe suite', '',
              f"- Total probes: `{data.get('cases', 0)}`; contrastive pairs: `{data.get('pairs', 0)}`.",
              '- In-contract only: intent / relation / structure / polarity / owner / item / quantity / constraints @type,@color.',
              '- Gold frames are scoring-only; mask proposal receives raw tokens only.', '']
    for name, item in (data.get('checkpoints') or {}).items():
        info = item['info']
        lines += [f"## Checkpoint: {name}", '',
                  f"- Version: `{info.get('version')}`; step: `{info.get('step')}`; parameters: `{info.get('parameter_count')}`.",
                  f"- Integrity before/after: `{item.get('checkpoint_unchanged')}`; hash: `{info.get('sha256')}`.", '',
                  '| Variant | Exact | Total | Rate |', '|---|---:|---:|---:|']
        for variant in VARIANTS129:
            metric = item['variants'][variant]
            lines.append(
                f"| {variant} | {metric['exact']} | {metric['total']} | {metric['rate']:.4f} |")
        lines += ['', '### By category', '',
                  '| Category | ' + ' | '.join(VARIANTS129) + ' |',
                  '|---|' + '---:|' * len(VARIANTS129)]
        categories = sorted({
            category
            for variant in VARIANTS129
            for category in item['variants'][variant]['by_category']
        })
        for category in categories:
            cells = []
            for variant in VARIANTS129:
                bucket = item['variants'][variant]['by_category'].get(category, {})
                cells.append(f"{bucket.get('exact', 0)}/{bucket.get('total', 0)}")
            lines.append(f"| {category} | " + ' | '.join(cells) + ' |')
        lines += ['', '### Contrastive pairs', '',
                  '| Variant | Both exact | Distinct predictions | Exact and distinct |',
                  '|---|---:|---:|---:|']
        for variant in VARIANTS129:
            pair = item['pairs'][variant]
            lines.append(
                f"| {variant} | {pair['both_exact']}/{pair['total']} | "
                f"{pair['distinct']}/{pair['total']} | "
                f"{pair['exact_and_distinct']}/{pair['total']} |")
        lines += ['', '### Pair details (hybrid_structural)', '',
                  '| Pair | Contrast | Left | Right | Both exact | Distinct |',
                  '|---|---|---:|---:|---:|---:|']
        for row in item['pairs']['hybrid_structural']['records']:
            lines.append(
                f"| {row['label']} | {row['contrast']} | {row['left_exact']} | "
                f"{row['right_exact']} | {row['both_exact']} | {row['distinct']} |")
        lines += ['', '### Causal mask ablations (aggregate exact)', '',
                  '| Ablation comparison | Exact difference |',
                  '|---|---:|']
        base = item['variants']['hybrid_structural']['exact']
        for variant in VARIANTS129:
            if variant == 'hybrid_structural':
                continue
            lines.append(
                f"| hybrid_structural - {variant} | "
                f"{base - item['variants'][variant]['exact']:+d} |")
        lines += ['', f"- Historical core unchanged: `{item.get('core_unchanged')}`.", '']
    lines += ['## Scope note', '',
              'This is a fresh synthetic language-interface generalization and causal-mask audit. It does not train, does not repair the historical NEXUS-116R1 pair_invariance bug, does not modify checkpoints and does not establish general language competence. Promotion remains NONE.', '']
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
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-129/runs')
    args.out = path
    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out)
    result = dict(version=VERSION, status='FAIL', promotion='NONE',
                  teacher_calls=0, training_updates=0,
                  command=[sys.executable, *sys.argv])
    start = time.monotonic()
    try:
        write(args.out / 'manifest.json',
              dict(version=VERSION, parent_sha256=PARENT_SHA,
                   source={p.name: sha(p) for p in HERE.iterdir()
                           if p.suffix in ('.py', '.md')},
                   reused_source={str(p.relative_to(ROOT)): sha(p)
                                  for p in SOURCE_FILES if p.is_file()}))
        cases, pairs = build_cases()
        write(args.out / 'cases.json',
              dict(count=len(cases), pairs=pairs, cases=cases))
        emit('CASES', dict(
            count=len(cases), pairs=len(pairs),
            categories=sorted({case['category'] for case in cases})))
        release, core, base, lexical, family, head = setup(args.device)
        emit('SETUP', dict(device=args.device))
        checkpoints = {}
        detailed = {}
        try:
            for name, ckpt_path in DEFAULT_CHECKPOINTS:
                model, record, info = load_checkpoint(ckpt_path, core)
                by_variant = {}
                pair_by_variant = {}
                detailed[name] = {}
                for variant in VARIANTS129:
                    metrics = evaluate_variant_129(
                        model, cases, variant, semantic_key)
                    records = metrics['records']
                    by_variant[variant] = metrics
                    detailed[name][variant] = records
                    records_by_id = {row['id']: row for row in records}
                    pair_by_variant[variant] = pair_results(pairs, records_by_id)
                    emit('EVALUATE', dict(
                        checkpoint=name, variant=variant,
                        exact=metrics['exact'], total=metrics['total'],
                        rate=metrics['rate'],
                        pair_both_exact=pair_by_variant[variant]['both_exact'],
                        pair_exact_distinct=pair_by_variant[variant]['exact_and_distinct']))
                unchanged = sha(ckpt_path) == info['sha256']
                core_unchanged = bool(core.unchanged())
                checkpoints[name] = dict(
                    info=info,
                    checkpoint_unchanged=bool(unchanged),
                    core_unchanged=core_unchanged,
                    variants={variant: {
                        'total': by_variant[variant]['total'],
                        'exact': by_variant[variant]['exact'],
                        'rate': by_variant[variant]['rate'],
                        'by_category': by_variant[variant]['by_category'],
                    } for variant in VARIANTS129},
                    pairs={variant: pair_by_variant[variant]
                           for variant in VARIANTS129},
                )
                del model, record
                gc.collect()
                if args.device == 'cuda':
                    torch.cuda.empty_cache()
            result.update(
                status='DIAGNOSTIC',
                cases=len(cases),
                pairs=len(pairs),
                variants=list(VARIANTS129),
                checkpoints=checkpoints,
                historical_unchanged=bool(core.unchanged()),
                note=('NEXUS-129 fresh in-contract language generalization and '
                      'causal mask audit; frozen checkpoints; no training; '
                      'promotion NONE.'),
            )
            write(args.out / 'results.json',
                  dict(version=VERSION, checkpoints=detailed))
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
