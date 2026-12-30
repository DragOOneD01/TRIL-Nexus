"""NEXUS-143 Step A: read-only inventory + role/attribution audit wrapper."""

from pathlib import Path

from inventory142 import run_inventory as _run_inventory


ROLE_AUDIT = dict(
    attribute_hypothesis_space=['blue', 'green', 'red', 'yellow'],
    item_hypothesis_space=['apples', 'bags', 'boxes', 'cups', 'pears', 'pens'],
    action_hypothesis_space=['eats', 'gets', 'loses', 'receives'],
    distinguishable_native_semantics=dict(
        attributes='distinct counts in multi-color worlds -> unique surface resolvable',
        items='distinct counts in multi-item worlds -> unique surface resolvable',
        actions=('gets/receives share native add; loses/eats share native sub -> '
                 'quantity evidence cannot distinguish lexical synonyms; ceiling reported'),
    ),
    attribution=('Hypothesis enumeration/update remains external Python '
                 'capability code; frozen model parses substituted utterances; '
                 'native VM executes/verifies. No native HRL hypothesis '
                 'generation is claimed in NEXUS-143.'),
    evidence_status=('Observation worlds and observed answers/finals are '
                     'structured independent evidence; unconstrained natural '
                     'conversation extraction not demonstrated.'),
)


def run_inventory(root, fit_dir):
    data = dict(_run_inventory(root, fit_dir))
    data['version'] = 'NEXUS-143'
    data['reuses'] = ('NEXUS-142/inventory142.py -> NEXUS-141 -> NEXUS-140 '
                      '-> NEXUS-139')
    data['role_audit'] = ROLE_AUDIT
    return data


def write_inventory_report(path, inventory):
    lines = [
        '# NEXUS-143 Step A — read-only inventory and role/attribution audit',
        '',
        f"- Reuses: `{inventory.get('reuses')}` read-only",
        f"- All components present: `{inventory['all_components_present']}`",
        f"- All interface markers found: `{inventory['all_markers_ok']}`",
        f"- All 16 NEXUS-136R4 checkpoint sidecars unchanged: `{inventory['all_checkpoints_unchanged']}`",
        '',
        '## Role and attribution audit',
        '',
    ]
    for key, value in inventory['role_audit'].items():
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
