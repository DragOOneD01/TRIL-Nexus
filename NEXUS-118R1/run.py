"""NEXUS-118R1 owner entry point: inference-time dynamic entity binding.

Revision of NEXUS-118 fixing the duplicate `summary.json` write that crashed
after all evaluations completed. Reuses the frozen NEXUS-118 dynamic-binding
variants and probe suite read-only; no training, optimizer update, weight
change, external LLM or runtime lookup is performed. Gold frames are used for
scoring only.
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
    'NEXUS-118R1', 'NEXUS-118', 'NEXUS-117R2', 'NEXUS-117R1', 'NEXUS-117',
    'NEXUS-116R1', 'NEXUS-116', 'NEXUS-115', 'NEXUS-114R1', 'NEXUS-114',
    'NEXUS-113R1', 'NEXUS-113', 'NEXUS-112', 'NEXUS-111R1', 'NEXUS-111',
    'NEXUS-110', 'NEXUS-109R1', 'NEXUS-109', 'NEXUS-108R1', 'NEXUS-108',
    'NEXUS-107R2', 'NEXUS-107R1', 'NEXUS-107', 'NEXUS-106', 'NEXUS-105R1',
    'NEXUS-105', 'NEXUS-100R1', 'NEXUS-100', 'NEXUS-099', 'NEXUS-098',
    'NEXUS-097R1', 'NEXUS-097', 'NEXUS-096R1', 'NEXUS-096', 'NEXUS-095R1',
    'NEXUS-095', 'NEXUS-094R2', 'NEXUS-094R1', 'NEXUS-094', 'NEXUS-093',
    'NEXUS-092R1', 'NEXUS-092', 'NEXUS-091R4', 'NEXUS-091R3', 'NEXUS-091R2',
    'NEXUS-081R1', 'NEXUS-081', 'NEXUS-090R4', 'NEXUS-090R3', 'NEXUS-090R2',
    'NEXUS-090R1', 'NEXUS-090', 'NEXUS-088', 'NEXUS-087', 'NEXUS-086R2',
    'NEXUS-086R1', 'NEXUS-086', 'NEXUS-085', 'NEXUS-083R2-E',
    'NEXUS-080-C-R3', '')]
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

from cognition094 import PARENT_SHA
from corpus091r3 import sha, write
from model115 import Factor115
from model113 import semantic_key
from probes118 import build_cases
from dynamic118 import VARIANTS, evaluate_variant


VERSION = 'NEXUS-118R1'
DEFAULT_CHECKPOINTS = (
    ('NEXUS-115-parse', ROOT / 'NEXUS-115/runs/predicate-v1/parse-step-0512.pt'),
    ('NEXUS-116R1-composed', ROOT / 'NEXUS-116R1/runs/composed-v1/composed-step-0256.pt'),
)
SOURCE_FILES = (
    ROOT / 'NEXUS-118/probes118.py',
    ROOT / 'NEXUS-118/dynamic118.py',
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
        academy_dim=int(record['weights']['net.ac.weight'].shape[1]),
    )
    return model, record, info


def _gates(by_variant, checkpoint_unchanged, core_unchanged):
    def category_rate(variant, name):
        return by_variant[variant]['by_category'].get(name, {}).get('rate', 0.0)
    return dict(
        frozen_checkpoint_unchanged=checkpoint_unchanged,
        historical_core_unchanged=core_unchanged,
        hybrid_seen_retention=category_rate('hybrid_structural', 'seen_retention') >= 0.80,
        hybrid_unseen_entities=category_rate('hybrid_structural', 'unseen_entities') >= 0.80,
        hybrid_unseen_entities_oov_predicates=category_rate(
            'hybrid_structural', 'unseen_entities_oov_predicates') >= 0.80,
        hybrid_unseen_inflection=category_rate(
            'hybrid_structural', 'unseen_inflection_seen_entities') >= 0.80,
        hybrid_oov_predicates_seen_not_worse=(
            category_rate('hybrid_structural', 'oov_predicates_seen_entities')
            >= category_rate('original', 'oov_predicates_seen_entities')),
    )


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Dynamic entity binding with OOV predicate preservation; frozen checkpoints; inference-only.',
             f"Teacher calls — {data.get('teacher_calls', 0)}; training updates — {data.get('training_updates', 0)}.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    for name, item in (data.get('checkpoints') or {}).items():
        lines += [f"## Checkpoint: {name}", '',
                  f"- Version: `{item['info'].get('version')}`; step: `{item['info'].get('step')}`; "
                  f"entity_words: {item['info'].get('entity_words')}; "
                  f"parameters: {item['info'].get('parameter_count')}.",
                  f"- Integrity before/after: `{item.get('checkpoint_unchanged')}`.", '',
                  '| Variant | Exact | Total | Rate |', '|---|---:|---:|---:|']
        for variant in VARIANTS:
            m = item['variants'][variant]
            lines.append(f"| {variant} | {m['exact']} | {m['total']} | {m['rate']:.4f} |")
        lines += ['', '### By category', '',
                  '| Category | ' + ' | '.join(VARIANTS) + ' |',
                  '|---|' + '---:|' * len(VARIANTS)]
        categories = sorted({
            category
            for variant in VARIANTS
            for category in item['variants'][variant]['by_category']
        })
        for category in categories:
            cells = []
            for variant in VARIANTS:
                bucket = item['variants'][variant]['by_category'].get(category, {})
                cells.append(f"{bucket.get('exact', 0)}/{bucket.get('total', 0)}")
            lines.append(f"| {category} | " + ' | '.join(cells) + ' |')
        lines += ['', f"- Diagnostics gates: `{item.get('gates')}`.", '']
    lines += ['## Scope note', '',
              'This is a synthetic diagnostic language-interface experiment. It does not train, '
              'does not modify historical checkpoints and does not establish general language '
              'competence. Promotion remains NONE.', '']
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
                zip.write(path, 'source/' + VERSION + '/' + path.name)


def main():
    global torch
    import torch as torch_module
    torch = torch_module
    from study091r4 import setup
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-118R1/runs')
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
        cases = build_cases()
        write(args.out / 'cases.json', dict(count=len(cases), cases=cases))
        emit('CASES', dict(count=len(cases),
                           categories=sorted({c['category'] for c in cases})))
        release, core, base, lexical, family, head = setup(args.device)
        emit('SETUP', dict(device=args.device))
        checkpoints = {}
        detailed = {}
        try:
            for name, ckpt_path in DEFAULT_CHECKPOINTS:
                model, record, info = load_checkpoint(ckpt_path, core)
                by_variant = {}
                detailed[name] = {}
                for variant in VARIANTS:
                    metrics = evaluate_variant(model, cases, variant, semantic_key)
                    by_variant[variant] = metrics
                    detailed[name][variant] = metrics['records']
                    emit('EVALUATE', dict(
                        checkpoint=name, variant=variant,
                        exact=metrics['exact'], total=metrics['total'],
                        rate=metrics['rate']))
                unchanged = sha(ckpt_path) == info['sha256']
                gates = _gates(by_variant, unchanged, False)
                checkpoints[name] = dict(
                    info=info,
                    checkpoint_unchanged=unchanged,
                    variants={k: {
                        'total': v['total'], 'exact': v['exact'], 'rate': v['rate'],
                        'by_category': v['by_category'],
                    } for k, v in by_variant.items()},
                    gates=gates,
                )
                del model, record
                gc.collect()
                if args.device == 'cuda':
                    torch.cuda.empty_cache()
            core_unchanged = core.unchanged()
            for name in checkpoints:
                for key in checkpoints[name]['gates']:
                    if key == 'historical_core_unchanged':
                        checkpoints[name]['gates'][key] = bool(core_unchanged)
            result.update(
                status='DIAGNOSTIC',
                cases=len(cases),
                variants=list(VARIANTS),
                checkpoints=checkpoints,
                historical_unchanged=bool(core_unchanged),
                note=('NEXUS-118R1 inference-only dynamic entity binding diagnostic; '
                      'frozen checkpoints; no training; promotion NONE.'),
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
