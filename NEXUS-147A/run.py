"""NEXUS-147A owner entry: read-only inventory + design input.

No model inference, no training, no network, no checkpoint modification.
Owner runs locally; writes fresh output under NEXUS-147A/runs.
"""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import time


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from inventory147a import (VERSION, build_inventory, inventory_markdown)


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
        parser.error('--out must be a child of NEXUS-147A/runs')
    args.fit_dir = args.fit_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    inventory = build_inventory(ROOT, args.fit_dir)
    all_ok = bool(
        inventory['all_components_present']
        and inventory['all_markers_ok']
        and inventory['all_checkpoints_unchanged']
        and inventory['all_baseline_present'])
    result = dict(
        version=VERSION,
        status='INVENTORY_ONLY',
        capability_result='NOT_RUN',
        provenance_status='VERIFIED' if all_ok else 'MISMATCH',
        promotion='NONE',
        note=('Read-only inventory and design input for NEXUS-147: '
              'unknown -> investigation objective / evidence integrity; '
              'no inference, no training, no network.'),
        inventory=inventory,
        elapsed_seconds=round(time.monotonic() - started, 3),
    )
    _write(out / 'inventory.json', inventory)
    with (out / 'INVENTORY.md').open('x', encoding='utf-8') as stream:
        stream.write(inventory_markdown(inventory))
    _write(out / 'summary.json', result)
    lines = [
        f'# {VERSION} — INVENTORY_ONLY', '',
        'Production promotion — none.',
        'Read-only inventory + design input for the NEXUS-147 direction; '
        'no inference, no training, no network.',
        f"capability_result — `{result['capability_result']}`",
        f"provenance_status — `{result['provenance_status']}`",
        'promotion — `NONE`.', '',
        '## Inventory summary', '',
        f"- Components scanned: `{inventory['component_count']}`",
        f"- All components present: `{inventory['all_components_present']}`",
        f"- All interface markers found: `{inventory['all_markers_ok']}`",
        f"- All 16 NEXUS-136R4 checkpoint sidecars unchanged: "
        f"`{inventory['all_checkpoints_unchanged']}`",
        f"- All baseline artifacts present: `{inventory['all_baseline_present']}`",
        '', '## Baseline lines', '',
        '- NEXUS-145B-R1 category discovery PASS (diagnostic)',
        '- NEXUS-146R2 natural-language acquisition arms A-D PASS (diagnostic)',
        '- NEXUS-146R3R1 first-contact wrapper uses validated NEXUS-090R4 '
        'open-vocabulary stack; cross-item aggregate and meta-dialogue remain '
        'honest UNKNOWN/out-of-contract.',
        '', '## Scope and limits', '',
        '- 147A is inventory/design only; it does not implement evidence '
        'planning, evidence integrity states, reproducibility audit or gate '
        'validity; those are proposed in DESIGN.md for separate owner approval '
        'as NEXUS-147B.',
        '- No CellBoundary code is copied or used as a dependency; only '
        'principle-level design inspiration is recorded (MIT notice note in '
        'DESIGN.md if code is ever adapted).',
        '- Human semantic audit pending; promotion `NONE`.', '']
    with (out / 'REPORT.md').open('x', encoding='utf-8') as stream:
        stream.write('\n'.join(lines) + '\n')
    _write(out / 'manifest.json', dict(
        version=VERSION,
        source={p.name: _sha(p) for p in HERE.iterdir()
                if p.suffix in ('.py', '.md')},
        fit_dir=str(args.fit_dir),
        command=[sys.executable, *sys.argv],
    ))
    print(json.dumps(dict(
        stage='DONE', status=result['status'],
        capability_result=result['capability_result'],
        provenance_status=result['provenance_status'],
        components=inventory['component_count'],
        all_components_present=inventory['all_components_present'],
        all_markers_ok=inventory['all_markers_ok'],
        all_checkpoints_unchanged=inventory['all_checkpoints_unchanged'],
        folder=str(out)), ensure_ascii=True), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
