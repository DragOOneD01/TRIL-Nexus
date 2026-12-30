"""NEXUS-144A owner entry: read-only inventory + design-input run.

No model inference, no training, no network, no checkpoint changes.
Scans existing mechanisms for the proposed autonomous-hypothesis-generation
flow, verifies interface markers and 16 NEXUS-136R4 checkpoint sidecars, and
writes JSON/Markdown inventory reports.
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

from inventory144a import (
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
             'Read-only inventory + design input for autonomous hypothesis generation; no inference, no training, no network.',
             f"promotion — `{data.get('promotion', 'NONE')}`.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    if inventory:
        lines += ['## Inventory summary', '',
                  f"- Components scanned: `{inventory.get('component_count')}`",
                  f"- All components present: `{inventory.get('all_components_present')}`",
                  f"- All interface markers found: `{inventory.get('all_markers_ok')}`",
                  f"- All 16 NEXUS-136R4 checkpoint sidecars unchanged: `{inventory.get('all_checkpoints_unchanged')}`",
                  '', 'Full inventory: `INVENTORY.md` and `inventory.json`.', '']
        lines += ['## Cognitive flow map', '',
                  '| Stage | Existing mechanisms | Gap |', '|---|---|---|']
        for row in inventory.get('flow_map') or []:
            lines.append(
                f"| {row['label']} (`{row['stage']}`) | "
                f"{', '.join('`' + name + '`' for name in row['existing_ids'])} | "
                f"{row['gap']} |")
        lines.append('')
    lines += ['## Scope and limits', '',
              '- 144A is inventory/design only; it does not generate hypotheses, run inference, train or modify historical artifacts.',
              '- It records what existing binding, cartography, associative memory, competency-acquisition, HRL/Frontier, epistemic/VM and language-model mechanisms can contribute to the proposed flow and where gaps remain.',
              '- No human semantic audit; `promotion` remains `NONE`.', '']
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
        parser.error('--out must be a child of NEXUS-144A/runs')
    args.out = path
    args.out.mkdir(parents=True, exist_ok=False)
    result = dict(version=VERSION, status='FAIL', promotion='NONE',
                  inference_calls=0, training_updates=0, network_calls=0,
                  command=[sys.executable, *sys.argv])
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
            inventory=inventory,
            gates=dict(
                all_components_present=inventory['all_components_present'],
                all_markers_ok=inventory['all_markers_ok'],
                all_checkpoints_unchanged=inventory['all_checkpoints_unchanged'],
            ),
            note=('NEXUS-144A read-only inventory for autonomous hypothesis '
                  'generation design; no inference/training/network; '
                  'promotion NONE.'))
    except Exception:
        result.update(status='FAIL', error=traceback.format_exc())
    result['seconds'] = time.monotonic() - start
    write_json(args.out / 'summary.json', result)
    report(args.out, result)
    archive(args.out)
    print(json.dumps(dict(status=result['status'], folder=str(args.out)),
                     ensure_ascii=True))
    return int('error' in result)


if __name__ == '__main__':
    raise SystemExit(main())
