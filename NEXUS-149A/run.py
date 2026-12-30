"""NEXUS-149A owner entry: read-only Academy Phase B inventory/design.

No inference/training/network/benchmark data access.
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
from inventory149a import VERSION, build_inventory, markdown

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
        parser.error('--out must be a child of NEXUS-149A/runs')
    args.fit_dir = args.fit_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    t0 = time.monotonic()
    inv = build_inventory(ROOT, args.fit_dir)
    ok = bool(inv['all_components_present'] and inv['all_markers_ok']
              and inv['all_checkpoints_unchanged']
              and inv['all_baseline_present']
              and inv['parent_checkpoint']['exists'])
    summary = dict(
        version=VERSION, status='INVENTORY_ONLY',
        capability_result='NOT_RUN',
        provenance_status='VERIFIED' if ok else 'MISMATCH',
        promotion='NONE',
        note=('Read-only Academy Phase B inventory/design input on latest '
              'NEXUS-136R4 direct-frozen lineage; NO fine-tuning to tests; '
              'no inference/training/network.'),
        counts=dict(component_count=inv['component_count'],
                    all_components_present=inv['all_components_present'],
                    all_markers_ok=inv['all_markers_ok'],
                    all_checkpoints_unchanged=inv['all_checkpoints_unchanged'],
                    all_baseline_present=inv['all_baseline_present']),
        parent_checkpoint=inv['parent_checkpoint'],
        elapsed_seconds=round(time.monotonic() - t0, 3))
    _write(out / 'inventory.json', inv)
    (out / 'INVENTORY.md').write_text(markdown(inv), encoding='utf-8',
                                      newline='\n')
    _write(out / 'summary.json', summary)
    lines = [
        f'# {VERSION} — INVENTORY_ONLY', '',
        'Production promotion — none.',
        'Read-only Academy Phase B inventory/design; no inference/training/'
        'network/benchmark data.', '',
        f"capability_result — `{summary['capability_result']}`",
        f"provenance_status — `{summary['provenance_status']}`",
        'promotion — `NONE`.', '',
        '## Summary', '',
        f"- Components: `{inv['component_count']}`; all present "
        f"`{inv['all_components_present']}`; markers `{inv['all_markers_ok']}`; "
        f"16 sidecars unchanged `{inv['all_checkpoints_unchanged']}`; baseline "
        f"reports `{inv['all_baseline_present']}`",
        f"- Parent checkpoint: `{inv['parent_checkpoint']['path']}` "
        f"(sha256 `{inv['parent_checkpoint']['sha256']}`)",
        '', '## Principle', '',
        '- Primary model is the latest validated direct-frozen NEXUS-136R4 '
        'lineage, NOT NEXUS-090R4 (historical secondary route only).',
        '- NO fitting to GSM8K/test/diagnostic; train general competencies from '
        'independent curriculum; publish honest development-stage results; '
        'promotion remains NONE.',
        '', '## Next step', '',
        '- NEXUS-149B will implement/design phase-B competency modules and an '
        'independent general math curriculum, then re-run the frozen GSM8K '
        'diagnostic; final test stays sealed until freeze.', '',
        '## Scope', '',
        '- 149A is inventory/design only; no training, no architecture change, '
        'no benchmark data opened; human semantic audit pending.', '']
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
                          folder=str(out)), ensure_ascii=True), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
