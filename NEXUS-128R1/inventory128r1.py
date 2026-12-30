"""NEXUS-128R1 Step A: read-only inventory wrapper with revision audit."""

from pathlib import Path

from inventory143 import run_inventory as _run_inventory


REVISION_AUDIT = dict(
    base_architecture='NEXUS-128 candidate-local relational utility over frozen HRL Frontier',
    revision_role=('alternative solution for progressive evidence hypothesis selection; '
                   'revision of NEXUS-128, not a natural-language version'),
    selection_owner=('frozen nexus039_frontier_core.FrozenFrontierEngine '
                     '(R7/R006 reachability) through LocalRelationalSelector'),
    hypothesis_enumeration_owner=('external harness enumerates bounded role surfaces '
                                  'and evaluates native behavior on public observations'),
    no_python_fallback=('selection readout uses HRL predicted reachable-goal counts; '
                        'no Python ranking, path-length encoding or fallback'),
    tie_policy=('full-goal HRL ties are retained as a non-exclusive compatible set '
                '(revision for hypothesis selection) rather than force-selecting one'),
    provenance_evidence=('public observations only; expected evaluator labels are '
                         'not passed to graph construction or HRL selection'),
    version_boundary=('NEXUS-144+ reserved for natural-language problem; this is '
                      'NEXUS-128R1, a revision of the bounded NEXUS-128 architecture'),
)


def run_inventory(root, fit_dir):
    data = dict(_run_inventory(root, fit_dir))
    data['version'] = 'NEXUS-128R1'
    data['reuses'] = ('NEXUS-143/inventory143.py -> NEXUS-142 -> NEXUS-141 -> '
                      'NEXUS-140 -> NEXUS-139; NEXUS-128/126 architecture')
    data['revision_audit'] = REVISION_AUDIT
    return data


def write_inventory_report(path, inventory):
    lines = [
        '# NEXUS-128R1 Step A — read-only inventory and revision audit',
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
