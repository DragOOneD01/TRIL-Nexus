"""NEXUS-145A read-only inventory for autonomous semantic-category discovery.

No inference/training/network. Scans mechanisms relevant to discovering what
category an unknown word may belong to (object/item, attribute, action,
relation, unknown concept) and maps capabilities/gaps without implementing a
new classifier or mechanism.
"""

import hashlib
import json
from pathlib import Path


VERSION = 'NEXUS-145A'


COMPONENTS = (
    dict(id='direct_frozen_model', category='language_model',
         path='NEXUS-136R4/model136.py',
         role='frozen concept-grounded model (Factor136 pooling)',
         markers=('class Factor136', 'def _pool')),
    dict(id='model_role_heads', category='language_model',
         path='NEXUS-136R3/model136.py',
         role='action/item/attribute heads, owner/quantity pointers, lexical association, top_candidates/analyse_text',
         markers=('class ConceptMemory', 'class Factor136', 'def analyse_text',
                  'def top_candidates', 'def candidate_features')),
    dict(id='training_helpers', category='language_model',
         path='NEXUS-136/train136.py',
         role='restore/select_objective/_native_evaluate',
         markers=('def restore', 'def select_objective', 'def _native_evaluate')),
    dict(id='corpus_definitions', category='language_model',
         path='NEXUS-136R1/corpus136.py',
         role='frozen object/attribute/action/target concept-surface lexicons',
         markers=('OBJECTS =', 'ATTRIBUTES =', 'ACTIONS =', 'HELD_OUT_PAIRS =')),
    dict(id='binding139', category='binding_memory',
         path='NEXUS-139/binding139.py',
         role='contextual lexical alias binding and transitive resolution (no semantic category label)',
         markers=('def acquire_binding', 'def resolve_alias', 'def expand_text')),
    dict(id='binding140', category='binding_memory',
         path='NEXUS-140/binding140.py',
         role='means-anchored bindings, multi-definition, conflict/fail-closed; no category discovery',
         markers=('def acquire_binding', 'def _definition_entries',
                  'conflict', 'ambiguous')),
    dict(id='dynamic_entity_binding', category='binding_memory',
         path='NEXUS-118R1/run.py',
         role='dynamic entity binding with OOV predicate preservation via structural mask',
         markers=()),
    dict(id='semantic_addressing', category='binding_memory',
         path='NEXUS-079/address.py',
         role='associative cue addressing/retrieval over 010/078 verified records',
         markers=('class AddressIndex', 'def retrieve', 'def authorized',
                  'associative_recall')),
    dict(id='episodic_memory', category='binding_memory',
         path='nexus010.py',
         role='episodic Record/Journal/Index content-addressed memory and cues',
         markers=('class Record', 'class Journal', 'class Index',
                  'def rank', 'def choose', 'def hybrid')),
    dict(id='grounded_engine', category='binding_memory',
         path='NEXUS-078/native.py',
         role='frozen Engine acquire/apply/recall/investigate/trial, scoped journal, abstention',
         markers=('class Engine', 'def acquire', 'def apply', 'def recall',
                  'def investigate', 'def trial')),
    dict(id='cartography', category='cartography',
         path='NEXUS-083R2-B/cartography.py',
         role='native paired displacement/rectangle/context geometry diagnostics (not category generator)',
         markers=('def compare_delta', 'def rectangle_geometry',
                  'def displacements', 'def context_geometry')),
    dict(id='geometry019', category='cartography',
         path='nexus019r1.py',
         role='geometry encoding used by cartography diagnostics',
         markers=()),
    dict(id='hrl_composer', category='hrl_relational',
         path='nexus021r1.py',
         role='contract graph + composer paths over cognitive operations',
         markers=('def graph', 'class Composer', 'def paths')),
    dict(id='frontier_selector', category='hrl_relational',
         path='NEXUS-126/frontier126.py',
         role='FrontierEvidenceSelector wrapping frozen FrozenFrontierEngine',
         markers=('class FrontierEvidenceSelector', 'FrozenFrontierEngine',
                  'def evaluate')),
    dict(id='local_relational128', category='hrl_relational',
         path='NEXUS-128/relational128.py',
         role='candidate-local anchor/goal/relation selection via frozen HRL Frontier',
         markers=('class LocalRelationalSelector', 'def build_local_graph',
                  'def evaluate_candidate', 'def select')),
    dict(id='frontier_core', category='hrl_relational',
         path='nexus039_frontier_core.py',
         role='frozen FrozenFrontierEngine (R7/R006 reachability) and SYMS',
         markers=('class FrozenFrontierEngine',)),
    dict(id='selector128r1', category='hrl_relational',
         path='NEXUS-128R1/selector128r1.py',
         role='candidate-local HRL selection readout over progressive evidence',
         markers=('def evaluate_hrl_stage',)),
    dict(id='relation_model132', category='hrl_relational',
         path='NEXUS-132/model132.py',
         role='separate Semantic Contract v3 fine-relation transducer (not integrated with direct-frozen)',
         markers=()),
    dict(id='relation_probes132', category='hrl_relational',
         path='NEXUS-132/probes132.py',
         role='contract v3 relation contrast probes (separate lineage)',
         markers=()),
    dict(id='consequence141', category='evidence_logic',
         path='NEXUS-141/induce141.py',
         role='consequence-based action-effect induction and journal entries',
         markers=('KNOWN_ACTION_SURFACES', 'def induce_action',
                  'def journal_entry')),
    dict(id='progressive142', category='evidence_logic',
         path='NEXUS-142/progressive142.py',
         role='progressive cumulative reconcile/retraction and HRL-planned operations',
         markers=('def reconcile_probes', 'def run_external_stage',
                  'def run_hrl_planned_stage')),
    dict(id='progressive143', category='evidence_logic',
         path='NEXUS-143/induce143.py',
         role='role-aware progressive differentiation (role still supplied by stream)',
         markers=('def induce_stage', 'def journal_entry',
                  'def evaluate_query_probes')),
    dict(id='loop144b', category='evidence_logic',
         path='NEXUS-144B/harness144b.py',
         role='retrieval-driven candidate loop + memory acquisition + HRL selection (role supplied by harness)',
         markers=('def retrieve_candidates', 'def verify_candidates',
                  'def run_hrl_loop_stage', 'def acquire_memory_bindings')),
    dict(id='formal_vm_g', category='native_substrate',
         path='nexus015g.py',
         role='native formal VM execution/verification',
         markers=('class VM',)),
    dict(id='formal_vm_ir3', category='native_substrate',
         path='nexus015ir3.py',
         role='native formal IR/VM execution foundation',
         markers=()),
    dict(id='epistemic012r6', category='native_substrate',
         path='nexus012r6.py',
         role='epistemic allowed/consensus/choose/abstention primitives',
         markers=('def allowed', 'def consensus', 'def choose', 'ABSTAIN')),
    dict(id='hrl_access090r1', category='native_substrate',
         path='NEXUS-090R1/access090r1.py',
         role='HRL/Frontier evidence access and revisable linguistic hypotheses',
         markers=('def request_access', 'def snapshot', 'def run_plan')),
    dict(id='native_access_gates', category='native_substrate',
         path='NEXUS-090R1/gates090r1.py',
         role='eleven native access regressions with linguistic-boundary faults only',
         markers=('def run(', "gate('unique_incorrect'")),
    dict(id='runtime090r3', category='native_substrate',
         path='NEXUS-090R3/runtime090r3.py',
         role='compositional lexical evidence + transactional Frontier verification',
         markers=('class Runtime', 'def adjudicate')),
    dict(id='report144a', category='reports',
         path='NEXUS-144A/runs/inventory-v1/REPORT.md',
         role='inventory of 42 mechanisms and cognitive-flow gaps',
         markers=()),
    dict(id='report144b', category='reports',
         path='NEXUS-144B/runs/loop-v1/REPORT.md',
         role='bounded loop result: retrieval-driven candidates, HRL planner/Frontier, memory/cold reload',
         markers=()),
)


CATEGORY_AUDIT = (
    dict(
        category='attribute',
        direct_frozen_represented=True,
        proposer='model attribute head / observation-world attribute values (NEXUS-144B, role supplied)',
        native_verifier='yes (attribute query objective on world counts)',
        gap='role was supplied by harness; no automatic category selection'),
    dict(
        category='object/item',
        direct_frozen_represented=True,
        proposer='model item head / observation-world item values (NEXUS-144B, role supplied)',
        native_verifier='yes (item query objective on world counts)',
        gap='role was supplied by harness; no automatic category selection'),
    dict(
        category='action',
        direct_frozen_represented=True,
        proposer='model action head / consequence induction (NEXUS-141/142/143)',
        native_verifier='yes (add/sub transition on initial world)',
        gap='action role/effect hypothesis space externally bounded; no category discovery'),
    dict(
        category='relation',
        direct_frozen_represented=False,
        proposer='separate NEXUS-132 contract-v3 model only; not integrated into direct-frozen',
        native_verifier='no in current direct-frozen/NEXUS-144B pipeline',
        gap='relation category cannot be verified by current native path; must remain UNKNOWN/abstain if proposed'),
    dict(
        category='unknown_concept',
        direct_frozen_represented=False,
        proposer='none (residual category for no-supported-category)',
        native_verifier='no',
        gap='no open-ended concept induction; abstention required when no supported category explains evidence'),
)


FLOW_MAP = (
    dict(stage='category_hypotheses',
         label='Unknown surface -> candidate semantic categories',
         existing=('direct_frozen_model', 'model_role_heads', 'corpus_definitions',
                   'binding139', 'binding140', 'dynamic_entity_binding',
                   'semantic_addressing', 'episodic_memory', 'cartography'),
         current_capability=('model has role heads for action/item/attribute and '
                             'lexical association; binding/memory/cartography can '
                             'retrieve contextual cues and diagnostics'),
         gap=('NEXUS-144B received role from harness; candidate category '
              'generation across {attribute,item,action,relation,unknown} is '
              'not implemented; no specialized classifier is intended')),
    dict(stage='retrieve_knowledge',
         label='Retrieve relevant knowledge per category',
         existing=('binding139', 'binding140', 'semantic_addressing',
                   'episodic_memory', 'cartography', 'corpus_definitions'),
         current_capability=('observation-world retrieval of attribute/item '
                             'values and explicit-definition alias retrieval work '
                             'for a supplied role/category'),
         gap=('retrieval must be attempted per candidate category without a '
              'supplied role; relation knowledge not represented in direct-frozen')),
    dict(stage='formulate_verify',
         label='Formulate hypotheses and verify natively',
         existing=('hrl_composer', 'loop144b', 'progressive142',
                   'progressive143', 'formal_vm_g', 'formal_vm_ir3',
                   'epistemic012r6'),
         current_capability=('native VM verifies candidate objectives; '
                             'progressive evidence narrows/retracts; HRL planner '
                             'schedules operations'),
         gap=('verification strategies per category must be selected without '
              'role input; relation/unknown categories need explicit '
              'unsupported/abstain handling')),
    dict(stage='select_reconcile',
         label='HRL Frontier selection / reconcile',
         existing=('frontier_core', 'frontier_selector', 'local_relational128',
                   'selector128r1', 'hrl_composer'),
         current_capability=('frozen HRL Frontier candidate-local selection '
                             'reproduces external full-goal selection on 20 '
                             'stages and 144B 6 stages'),
         gap=('candidate category graph construction and relation edges remain '
              'harness-provided; causal audit of graph encoding deferred')),
    dict(stage='memory',
         label='Persistent memory / cold reload',
         existing=('episodic_memory', 'grounded_engine', 'semantic_addressing',
                   'binding139', 'binding140', 'loop144b'),
         current_capability=('isolated lexical/progressive journals persist '
                             'aliases and hypotheses across cold reload'),
         gap=('recent journals are harness JSON, not unified with native '
              '010/078 memory; no policy for storing category hypotheses')),
)


def sha_file(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def check_checkpoints(root, fit_dir):
    arms = ('concept_first-frozen', 'concept_first-trainable',
            'direct-frozen', 'direct-trainable')
    steps = (256, 512, 1024, 2048)
    rows = []
    for arm in arms:
        for step in steps:
            path = (fit_dir / 'arms' / arm / f'step-{step:04d}.pt').resolve()
            sidecar = path.with_suffix('.sha256')
            exists = path.is_file()
            digest = sha_file(path) if exists else None
            receipt = (sidecar.read_text(encoding='ascii').strip()
                       if sidecar.is_file() else None)
            rows.append(dict(arm=arm, step=step, path=str(path),
                             exists=exists, sha256=digest,
                             unchanged=bool(exists and digest == receipt)))
    return rows


def build_inventory(root, fit_dir):
    root = Path(root).resolve()
    fit_dir = Path(fit_dir).resolve()
    components = []
    for item in COMPONENTS:
        path = root / item['path']
        exists = path.is_file()
        digest = sha_file(path) if exists else None
        found = {}
        if exists:
            text = path.read_text(encoding='utf-8', errors='ignore')
            for marker in item['markers']:
                found[marker] = marker in text
        components.append(dict(
            id=item['id'], category=item['category'], path=item['path'],
            role=item['role'], exists=exists, sha256=digest,
            markers=found,
            markers_ok=all(found.values()) if found else True))
    checkpoints = check_checkpoints(root, fit_dir)
    return dict(
        version=VERSION,
        mode='read-only inventory + design input for category discovery; no inference/training/network',
        root=str(root),
        fit_dir=str(fit_dir),
        components=components,
        category_audit=list(CATEGORY_AUDIT),
        flow_map=list(FLOW_MAP),
        checkpoints=checkpoints,
        all_components_present=all(item['exists'] for item in components),
        all_markers_ok=all(item['markers_ok'] for item in components),
        all_checkpoints_unchanged=all(item['unchanged'] for item in checkpoints),
        component_count=len(components),
    )


def write_inventory_markdown(path, inventory):
    lines = [
        '# NEXUS-145A — read-only inventory for semantic-category discovery',
        '',
        f"- Version: `{VERSION}`",
        f"- Mode: {inventory['mode']}",
        f"- All components present: `{inventory['all_components_present']}`",
        f"- All interface markers found: `{inventory['all_markers_ok']}`",
        f"- All 16 NEXUS-136R4 checkpoint sidecars unchanged: `{inventory['all_checkpoints_unchanged']}`",
        f"- Component count: `{inventory['component_count']}`",
        '',
        '## Category audit',
        '',
        '| Category | Direct-frozen represented | Proposer | Native verifier | Gap |',
        '|---|---:|---|---|---|',
    ]
    for row in inventory['category_audit']:
        lines.append(
            f"| {row['category']} | {row['direct_frozen_represented']} | "
            f"{row['proposer']} | {row['native_verifier']} | {row['gap']} |")
    lines += ['', '## Cognitive flow map (category discovery)', '',
              '| Stage | Existing mechanisms | Current capability | Gap |',
              '|---|---|---|---|']
    for row in inventory['flow_map']:
        lines.append(
            f"| {row['label']} (`{row['stage']}`) | "
            f"{', '.join('`' + name + '`' for name in row['existing'])} | "
            f"{row['current_capability']} | {row['gap']} |")
    lines += ['', '## Component inventory', '',
              '| ID | Category | Path | Present | Markers OK | SHA-256 | Role |',
              '|---|---|---|---:|---:|---|---|']
    for item in inventory['components']:
        digest = (item['sha256'] or 'n/a')[:16]
        lines.append(
            f"| `{item['id']}` | {item['category']} | `{item['path']}` | "
            f"{item['exists']} | {item['markers_ok']} | `{digest}` | "
            f"{item['role']} |")
    lines += ['', '## NEXUS-136R4 checkpoints', '',
              '| Arm | Step | Unchanged | SHA-256 |', '|---|---:|---:|---|']
    for row in inventory['checkpoints']:
        digest = (row['sha256'] or 'n/a')[:16]
        lines.append(
            f"| {row['arm']} | {row['step']} | {row['unchanged']} | `{digest}` |")
    lines.append('')
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        stream.write('\n'.join(lines) + '\n')
