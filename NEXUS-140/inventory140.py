"""NEXUS-140 Step A: read-only inventory wrapper over NEXUS-139 inventory.

Reuses NEXUS-139/inventory139.py read-only and writes a NEXUS-140-labelled
report.  No training, network or inference.
"""

from pathlib import Path

from inventory139 import run_inventory as _run_inventory


def run_inventory(root, fit_dir):
    data = dict(_run_inventory(root, fit_dir))
    data['version'] = 'NEXUS-140'
    data['reuses'] = 'NEXUS-139/inventory139.py'
    return data


def write_inventory_report(path, inventory):
    lines = [
        '# NEXUS-140 Step A — read-only component inventory',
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
    lines += ['', '## Competency map', '',
              '| Competency | Components | Use in NEXUS-140 |',
              '|---|---|---|']
    for row in inventory['competency_map']:
        lines.append(
            f"| {row['competency']} | {', '.join(row['components'])} | "
            f"{row['use']} |")
    lines += ['', '## NEXUS-136R4 checkpoints', '',
              '| Arm | Step | Unchanged | SHA-256 |', '|---|---:|---:|---|']
    for row in inventory['checkpoints']:
        digest = (row['sha256'] or 'n/a')[:16]
        lines.append(
            f"| {row['arm']} | {row['step']} | {row['unchanged']} | `{digest}` |")
    lines.append('')
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        stream.write('\n'.join(lines) + '\n')
