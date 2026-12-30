"""NEXUS-145B-R1 Step A wrapper over NEXUS-145A inventory read-only."""

from pathlib import Path

from inventory145a import build_inventory as _build_inventory


def build_inventory(root, fit_dir):
    data = dict(_build_inventory(root, fit_dir))
    data['version'] = 'NEXUS-145B-R1'
    data['reuses'] = 'NEXUS-145A/inventory145a.py'
    return data


def write_inventory_report(path, inventory):
    lines = [
        '# NEXUS-145B-R1 Step A — inventory snapshot (reuses NEXUS-145A)',
        '',
        f"- Components scanned: `{inventory.get('component_count')}`",
        f"- All components present: `{inventory.get('all_components_present')}`",
        f"- All interface markers found: `{inventory.get('all_markers_ok')}`",
        f"- All 16 NEXUS-136R4 checkpoint sidecars unchanged: `{inventory.get('all_checkpoints_unchanged')}`",
        f"- Category audit entries: `{len(inventory.get('category_audit') or [])}`",
        '',
    ]
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        stream.write('\n'.join(lines) + '\n')
