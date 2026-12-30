"""NEXUS-145A owner entry: read-only inventory + design-input run for
autonomous semantic-category discovery.

No model inference, no training, no network, no checkpoint changes.
"""

import argparse
import json
from pathlib import Path
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from inventory145a import (
    VERSION, build_inventory, write_inventory_markdown, sha_file,
)

DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'


def write_json(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


def report(folder, data):
    inventory = data.get('inventory') or {}
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Read-only inventory + design input for autonomous semantic-category discovery; no inference, no training, no network.',
             f"capability_result — `{data.get('capability_result')}`",
             f"provenance_status — `{data.get('provenance_status')}`",
             f"promotion — `{data.get('promotion', 'NONE')}`.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    if inventory:
        lines += ['## Inventory summary', '',
                  f"- Components scanned: `{inventory.get('component_count')}`",
                  f"- All components present: `{inventory.get('all_components_present')}`",
                  f"- All interface markers found: `{inventory.get('all_markers_ok')}`",
                  f"- All 16 NEXUS-136R4 checkpoint sidecars unchanged: `{inventory.get('all_checkpoints_unchanged')}`",
                  '', 'Full inventory: `INVENTORY.md` and `inventory.json`.', '',
                  '## Category audit', '',
                  '| Category | Represented | Proposer | Verifier | Gap |',
                  '|---|---:|---|---|---|']
        for row in inventory.get('category_audit') or []:
            lines.append(
                f"| {row['category']} | {row['direct_frozen_represented']} | "
                f"{row['proposer']} | {row['native_verifier']} | {row['gap']} |")
        lines += ['', '## Cognitive flow map', '',
                  '| Stage | Existing mechanisms | Gap |', '|---|---|---|']
        for row in inventory.get('flow_map') or []:
            lines.append(
                f"| {row['label']} (`{row['stage']}`) | "
                f"{', '.join('`' + name + '`' for name in row['existing'])} | "
                f"{row['gap']} |")
        lines.append('')
    lines += ['## Scope and limits', '',
              '- 145A is inventory/design only; it does not implement category discovery, run inference, train or modify historical artifacts.',
              '- Clarifies that NEXUS-144B received semantic role from harness probes; role discovery is not yet demonstrated.',
              '- No specialized neural classifier is proposed; categories considered are attribute, item/object, action, relation and unknown concept, using existing mechanisms only.',
              '- Human semantic audit pending; promotion `NONE`.', '']
    with (folder / 'REPORT.md').open('x', encoding='utf-8') as stream:
        stream.write('\n'.join(lines) + '\n')


def archive(folder):
    with ZipFile(folder / 'results.zip', 'x', ZIP_DEFLATED, compresslevel=5) as zip:
        for path in sorted(folder.rglob('*')):
            if path.is_file() and path.suffix != '.zip':
                zip.write(path, 'run/' + path.relative_to(folder).as_posix())
        for path in HERE.iterdir():
            if path.suffix in ('.py', '.md'):
                zip.write(path, 'source/' + VERSION + '/' + path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-145A/runs')
    args.out = path
    args.out.mkdir(parents=True, exist_ok=False)
    result = dict(version=VERSION, status='FAIL',
                  capability_result='FAIL', provenance_status='UNKNOWN',
                  promotion='NONE', inference_calls=0, training_updates=0,
                  network_calls=0, command=[sys.executable, *sys.argv])
    start = time.monotonic()
    try:
        write_json(args.out / 'manifest.json',
                   dict(version=VERSION,
                        source={p.name: sha_file(p) for p in HERE.iterdir()
                                if p.suffix in ('.py', '.md')}))
        inventory = build_inventory(ROOT, args.fit_dir)
        write_json(args.out / 'inventory.json', inventory)
        write_inventory_markdown(args.out / 'INVENTORY.md', inventory)
        result.update(
            status='INVENTORY_ONLY',
            capability_result='INVENTORY_ONLY',
            provenance_status=('VERIFIED' if inventory['all_components_present']
                               and inventory['all_markers_ok']
                               and inventory['all_checkpoints_unchanged']
                               else 'UNKNOWN'),
            inventory=inventory,
            gates=dict(
                all_components_present=inventory['all_components_present'],
                all_markers_ok=inventory['all_markers_ok'],
                all_checkpoints_unchanged=inventory['all_checkpoints_unchanged'],
            ),
            note=('NEXUS-145A read-only inventory for autonomous semantic-'
                  'category discovery design; no inference/training/network; '
                  'promotion NONE.'))
    except Exception:
        result.update(error=traceback.format_exc(),
                      capability_result='FAIL',
                      provenance_status='UNKNOWN')
    result['seconds'] = time.monotonic() - start
    write_json(args.out / 'summary.json', result)
    report(args.out, result)
    archive(args.out)
    print(json.dumps(dict(status=result['status'], folder=str(args.out)),
                     ensure_ascii=True))
    return int('error' in result)


if __name__ == '__main__':
    raise SystemExit(main())
