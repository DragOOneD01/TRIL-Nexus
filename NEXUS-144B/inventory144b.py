"""NEXUS-144B Step A wrapper over NEXUS-144A inventory read-only."""

from pathlib import Path

from inventory144a import build_inventory as _build_inventory, sha_file


def build_inventory(root, fit_dir):
    data = dict(_build_inventory(root, fit_dir))
    data['version'] = 'NEXUS-144B'
    data['reuses'] = 'NEXUS-144A/inventory144a.py'
    return data


def write_inventory_report(path, inventory):
    lines = [
        '# NEXUS-144B Step A — inventory snapshot (reuses NEXUS-144A)',
        '',
        f"- Components scanned: `{inventory.get('component_count')}`",
        f"- All components present: `{inventory.get('all_components_present')}`",
        f"- All interface markers found: `{inventory.get('all_markers_ok')}`",
        f"- All 16 NEXUS-136R4 checkpoint sidecars unchanged: `{inventory.get('all_checkpoints_unchanged')}`",
        f"- Flow map stages: `{len(inventory.get('flow_map') or [])}`",
        '',
        'See NEXUS-144A inventory for full component paths/roles; this run repeats '
        'the read-only checks before the bounded 144B experiment.',
        '',
    ]
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        stream.write('\n'.join(lines) + '\n')
