"""NEXUS-128R3 Step A wrapper (reuses NEXUS-128R1 inventory read-only)."""

from pathlib import Path

from inventory128r1 import run_inventory as _run_inventory, REVISION_AUDIT as _BASE_AUDIT


REVISION_AUDIT = dict(_BASE_AUDIT)
REVISION_AUDIT['version_boundary'] = (
    'NEXUS-144+ reserved for natural-language problem; this is NEXUS-128R3, '
    'a revision of the bounded NEXUS-128 architecture')


def run_inventory(root, fit_dir):
    data = dict(_run_inventory(root, fit_dir))
    data['version'] = 'NEXUS-128R3'
    data['revision_audit'] = REVISION_AUDIT
    return data


def write_inventory_report(path, inventory):
    lines = [
        '# NEXUS-128R3 Step A — read-only inventory and revision audit',
        '',
        f"- Reuses: `{inventory.get('reuses')}` read-only",
        f"- All components present: `{inventory['all_components_present']}`",
        f"- All interface markers found: `{inventory['all_markers_ok']}`",
        f"- All 16 NEXUS-136R4 checkpoint sidecars unchanged: `{inventory['all_checkpoints_unchanged']}`",
        '',
        '## Revision audit',
        '',
    ]
    for key, value in inventory['revision_audit'].items():
        lines.append(f'- **{key}**: {value}')
    lines += ['', '## Components', '',
              '| ID | Path | Present | Markers OK | SHA-256 |',
              '|---|---|---:|---:|---|']
    for item in inventory['components']:
        digest = (item['sha256'] or 'n/a')[:16]
        lines.append(
            f"| {item['id']} | `{item['path']}` | {item['exists']} | "
            f"{item['markers_ok']} | `{digest}` |")
    lines += ['', '## NEXUS-136R4 checkpoints', '',
              '| Arm | Step | Unchanged | SHA-256 |', '|---|---:|---:|---|']
    for row in inventory['checkpoints']:
        digest = (row['sha256'] or 'n/a')[:16]
        lines.append(
            f"| {row['arm']} | {row['step']} | {row['unchanged']} | `{digest}` |")
    lines.append('')
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        stream.write('\n'.join(lines) + '\n')
