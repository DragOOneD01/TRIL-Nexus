"""NEXUS-148A owner entry: read-only external-evaluation inventory.

No model inference/training/network; does not open GSM8K/ARC/LARC data.
"""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from inventory148a import VERSION, build_inventory, inventory_markdown


DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'


def _sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def _write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-148A/runs')
    args.fit_dir = args.fit_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    t0 = time.monotonic()
    inv = build_inventory(ROOT, args.fit_dir)
    ok = bool(inv['all_components_present'] and inv['all_markers_ok']
              and inv['all_checkpoints_unchanged']
              and inv['all_baseline_present']
              and not inv['benchmark_assets_present'])
    summary = dict(
        version=VERSION, status='INVENTORY_ONLY',
        capability_result='NOT_RUN',
        provenance_status='VERIFIED' if ok else 'MISMATCH',
        promotion='NONE',
        note=('Read-only external-evaluation inventory/protocol input; no '
              'inference/training/network; NO benchmark-targeted training; '
              'external tests are unmodified measurements; publish honestly '
              'including 0/low scores.'),
        inventory_counts=dict(
            component_count=inv['component_count'],
            all_components_present=inv['all_components_present'],
            all_markers_ok=inv['all_markers_ok'],
            all_checkpoints_unchanged=inv['all_checkpoints_unchanged'],
            all_baseline_present=inv['all_baseline_present'],
            benchmark_assets_present=inv['benchmark_assets_present']),
        benchmark_identity_note=inv['benchmark_identity_note'],
        planned_baselines=inv['planned_baselines'],
        elapsed_seconds=round(time.monotonic() - t0, 3))
    _write(out / 'inventory.json', inv)
    (out / 'INVENTORY.md').write_text(inventory_markdown(inv),
                                      encoding='utf-8', newline='\n')
    _write(out / 'summary.json', summary)
    lines = [
        f'# {VERSION} — INVENTORY_ONLY', '',
        'Production promotion — none.',
        'Read-only inventory + protocol input for first external evaluations '
        '(GSM8K, ARC-AGI, LARC). No inference/training/network; no benchmark '
        'data opened.', '',
        f"capability_result — `{summary['capability_result']}`",
        f"provenance_status — `{summary['provenance_status']}`",
        'promotion — `NONE`.', '',
        '## Inventory summary', '',
        f"- Components scanned: `{inv['component_count']}`",
        f"- All components present: `{inv['all_components_present']}`",
        f"- All markers found: `{inv['all_markers_ok']}`",
        f"- All 16 sidecars unchanged: `{inv['all_checkpoints_unchanged']}`",
        f"- Baseline reports present: `{inv['all_baseline_present']}`",
        f"- Benchmark assets present: `{inv['benchmark_assets_present']}`",
        '', '## Principle', '',
        '- We do NOT fine-tune TRIL to pass benchmarks. We train general '
        'competencies from independent curriculum/materials and measure on '
        'unmodified external tests; we publish the development-stage results '
        'honestly, including zero/low scores and abstentions.',
        '- No benchmark-specific solver/parser/hardcoding in the harness; no '
        'external LLM; no internet at evaluation time; test split sealed until '
        'freeze; diagnostic subset fixed from train split before any run.',
        '', '## Planned baseline', '',
        '- NEXUS-148B: GSM8K diagnostic on hash-fixed subset of official train '
        '(default 50); routes NEXUS-090R4 dialogue and NEXUS-136R4 parse probe; '
        'exact numeric scoring; abstention/resource logging; official test '
        'sealed untouched.',
        '- ARC-AGI numeric and LARC planned after GSM8K protocol works.',
        '', '## Scope and limits', '',
        '- 148A is read-only inventory/design only; no GSM8K/ARC/LARC dataset '
        'or evaluator implemented here; no promotion; human semantic audit '
        'pending; CellBoundary credits remain in NEXUS-147C addendum.', '']
    (out / 'REPORT.md').write_text('\n'.join(lines), encoding='utf-8',
                                   newline='\n')
    _write(out / 'manifest.json', dict(
        version=VERSION,
        source={p.name: _sha(p) for p in HERE.iterdir()
                if p.suffix in ('.py', '.md')},
        command=[sys.executable, *sys.argv]))
    with ZipFile(out / 'results.zip', 'x', ZIP_DEFLATED, compresslevel=5) as z:
        for path in sorted(out.iterdir()):
            if path.is_file() and path.suffix != '.zip':
                z.write(path, 'run/' + path.name)
        for path in HERE.iterdir():
            if path.suffix in ('.py', '.md'):
                z.write(path, 'source/' + VERSION + '/' + path.name)
    print(json.dumps(dict(stage='DONE', status=summary['status'],
                          capability_result=summary['capability_result'],
                          provenance_status=summary['provenance_status'],
                          components=inv['component_count'],
                          folder=str(out)), ensure_ascii=True), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
