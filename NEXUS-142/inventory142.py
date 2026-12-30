"""NEXUS-142 Step A: read-only inventory + NEXUS-141 attribution audit.

Records reusable native components and explicitly audits the limits relevant to
NEXUS-142: represented action concepts, separated historical relation contract,
NEXUS-141 hypothesis-enumeration ownership, available HRL contract planner,
and structured-vs-conversational evidence status.  No training/network/inference.
"""

from pathlib import Path

from inventory141 import run_inventory as _run_inventory


COMPETENCE_AUDIT = dict(
    represented_action_concepts=dict(
        model_parent='NEXUS-136R4/direct-frozen (NEXUS-136R1 corpus definitions)',
        action_concepts=['act:current', 'act:initial', 'act:add', 'act:sub'],
        transitive_action_surfaces=['gets', 'receives', 'loses', 'eats'],
        note=('Only quantity-increasing (add: gets/receives) and '
              'quantity-decreasing (sub: loses/eats) effects are represented. '
              'No native commercial payment/buying/finding concept is present in this model.')),
    separated_relation_contract=dict(
        source='NEXUS-132/133 lineage (read-only, not integrated here)',
        relations=['ownership', 'keeping', 'contact', 'holding',
                   'containment', 'storage', 'housing', 'enclosure'],
        note=('Fine-grained possession/containment relations exist in a separate '
              'experimental contract lineage but are not integrated into the '
              'NEXUS-136R4 direct-frozen model or this induction harness.')),
    hypotheses_not_mutually_exclusive=dict(
        policy=('Compatible surfaces are retained as an overlapping candidate '
                'set; they are not forced into a mutually exclusive choice. '
                'Effect class resolves only when all compatible hypotheses agree.')),
    key_limitation=('Illustrative hypotheses such as buy/find/pay are not '
                    'represented by the current native model; NEXUS-142 can '
                    'only test progressive differentiation over the existing '
                    'action lexicon/effect classes.'),
)


ATTRIBUTION_AUDIT = dict(
    nexus141_source='NEXUS-141/induce141.py',
    hypothesis_space_source=('KNOWN_ACTION_SURFACES from frozen '
                             'NEXUS-136R1/corpus136.py ACTION_BY_WORD '
                             '(act:add/act:sub)'),
    hypothesis_enumeration_owner='external_python_loop_in_induce141.py',
    native_role_in_141=('frozen model parses substituted utterances; '
                        'core.try_native / native VM executes and verifies '
                        'candidate objectives against observations'),
    native_hrl_did_hypothesis_enumeration_in_141=False,
    available_hrl_planner=('nexus021r1.graph + native core composer.paths '
                           '(contract dependency planning used by NEXUS-078/090/142)'),
    nexus142_hrl_planned_arm_role=('schedules probe_candidates -> '
                                   'reconcile_hypotheses -> finalize_stage '
                                   'through frozen HRL composer; hypothesis '
                                   'enumeration/update logic remains external '
                                   'capability code'),
    evidence_status=('NEXUS-141/142 observations are structured independent '
                     'evidence (initial world + action utterance + observed '
                     'final quantity); autonomous extraction from unconstrained '
                     'natural conversation is NOT demonstrated.'),
)


def run_inventory(root, fit_dir):
    data = dict(_run_inventory(root, fit_dir))
    data['version'] = 'NEXUS-142'
    data['reuses'] = 'NEXUS-141/inventory141.py -> NEXUS-140 -> NEXUS-139'
    data['competence_audit'] = COMPETENCE_AUDIT
    data['attribution_audit'] = ATTRIBUTION_AUDIT
    return data


def write_inventory_report(path, inventory):
    lines = [
        '# NEXUS-142 Step A — read-only inventory and NEXUS-141 attribution audit',
        '',
        f"- Reuses: `{inventory.get('reuses')}` read-only",
        f"- All components present: `{inventory['all_components_present']}`",
        f"- All interface markers found: `{inventory['all_markers_ok']}`",
        f"- All 16 NEXUS-136R4 checkpoint sidecars unchanged: `{inventory['all_checkpoints_unchanged']}`",
        '',
        '## Competence audit',
        '',
    ]
    for key, value in inventory['competence_audit'].items():
        lines += [f'### {key}', '']
        if isinstance(value, dict):
            for field, detail in value.items():
                lines.append(f'- **{field}**: {detail}')
        else:
            lines.append(f'- {value}')
        lines.append('')
    lines += ['## NEXUS-141 attribution audit', '']
    for key, value in inventory['attribution_audit'].items():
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
