"""NEXUS-141 Step A: read-only inventory wrapper over NEXUS-140 wrapper."""

from pathlib import Path

from inventory140 import run_inventory as _run_inventory


def run_inventory(root, fit_dir):
    data = dict(_run_inventory(root, fit_dir))
    data['version'] = 'NEXUS-141'
    data['reuses'] = 'NEXUS-140/inventory140.py -> NEXUS-139/inventory139.py'
    return data


def write_inventory_report(path, inventory):
    lines = [
        '# NEXUS-141 Step A — read-only component inventory',
        '',
        f"- Reuses: `{inventory.get('reuses')}` read-only",
        f"- Fit dir: `{inventory['fit_dir']}`",
        f"- All components present: `{inventory['all_components_present']}`",
        f"- All interface markers found: `{inventory['all_markers_ok']}`",
        f"- All 16 NEXUS-136R4 checkpoint sidecars unchanged: `{inventory['all_checkpoints_unchanged']}`",
        f"- Direct-frozen step-2048 unchanged: `{inventory['direct_frozen']['unchanged']}`",
        '',
        '## Components',
        '',
        '| ID | Path | Present | Markers OK | SHA-256 | Role |',
        '|---|---|---:|---:|---|---|',
    ]
    for item in inventory['components']:
        digest = (item['sha256'] or 'n/a')[:16]
        lines.append(
            f"| {item['id']} | `{item['path']}` | {item['exists']} | "
            f"{item['markers_ok']} | `{digest}` | {item['role']} |")
    lines += ['', '## NEXUS-136R4 checkpoints', '',
              '| Arm | Step | Unchanged | SHA-256 |', '|---|---:|---:|---|']
    for row in inventory['checkpoints']:
        digest = (row['sha256'] or 'n/a')[:16]
        lines.append(
            f"| {row['arm']} | {row['step']} | {row['unchanged']} | `{digest}` |")
    lines.append('')
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        stream.write('\n'.join(lines) + '\n')
