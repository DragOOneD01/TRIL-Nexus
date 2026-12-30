"""NEXUS-139 Step A: read-only inventory of reusable native components.

No training, no network, no model execution.  This records which existing
components are available for bounded contextual acquisition and library reuse
on direct-frozen, with file hashes and interface markers.
"""

from pathlib import Path

from corpus091r3 import sha


COMPONENTS = (
    dict(
        id='direct_frozen_model',
        path='NEXUS-136R4/model136.py',
        role='winning concept-grounded Transformer + concept memory + lexical association + copy pointers (read-only)',
        markers=('class Factor136', 'def _pool')),
    dict(
        id='model_base',
        path='NEXUS-136R3/model136.py',
        role='base concept-grounded model definitions reused read-only by NEXUS-136R4',
        markers=('class ConceptMemory', 'class Factor136', 'def tokenize',
                 'def top_candidates', 'def candidate_features')),
    dict(
        id='training_helpers',
        path='NEXUS-136/train136.py',
        role='checkpoint restore, frozen objective selection, native trial evaluation helpers',
        markers=('def restore', 'def select_objective', 'def _native_evaluate')),
    dict(
        id='corpus_definitions',
        path='NEXUS-136R1/corpus136.py',
        role='seen concepts/templates and held-out object-attribute composition definitions',
        markers=('OBJECTS =', 'ATTRIBUTES =', 'ACTIONS =', 'HELD_OUT_PAIRS =')),
    dict(
        id='grounded_acquisition_engine',
        path='NEXUS-078/native.py',
        role='frozen Engine acquire/apply/recall/investigate/trial with isolated journal and abstention',
        markers=('class Engine', 'def acquire', 'def apply', 'def recall',
                 'def investigate', 'def trial')),
    dict(
        id='hrl_access',
        path='NEXUS-090R1/access090r1.py',
        role='HRL/Frontier evidence access and revisable linguistic hypotheses',
        markers=('def request_access', 'def snapshot', 'def run_plan')),
    dict(
        id='native_access_gates',
        path='NEXUS-090R1/gates090r1.py',
        role='eleven permanent native access regressions with linguistic-boundary faults only',
        markers=('def run(', "gate('unique_incorrect'")),
    dict(
        id='hrl_runtime',
        path='NEXUS-090R3/runtime090r3.py',
        role='compositional lexical evidence and transactional Frontier verification',
        markers=('class Runtime', 'def adjudicate')),
    dict(
        id='hrl_composer',
        path='nexus021r1.py',
        role='native HRL graph/composer over cognitive operations',
        markers=()),
    dict(
        id='formal_vm_ir',
        path='nexus015ir3.py',
        role='native formal VM/IR execution and verification foundation',
        markers=()),
    dict(
        id='formal_vm_alt',
        path='nexus015g.py',
        role='native formal VM used by NEXUS-120 bounded synthesis (no Python answer oracle)',
        markers=('class VM',)),
    dict(
        id='epistemic_module',
        path='nexus012r6.py',
        role='epistemic scoring, consensus and abstention primitives',
        markers=()),
    dict(
        id='memory_module',
        path='nexus010.py',
        role='associative/scoped memory and journal primitives',
        markers=()),
    dict(
        id='reconsideration',
        path='nexus076r2.py',
        role='frozen reconsideration/verification/rollback helpers',
        markers=()),
    dict(
        id='academy_context',
        path='nexus076_e1.py',
        role='Academy contextual observation interface preserved by NEXUS-078',
        markers=()),
    dict(
        id='synthesis_library',
        path='NEXUS-120/synth120.py',
        role='bounded typed synthesis + procedure library over native formal VM (synthetic, not general synthesis)',
        markers=('def base_memory', 'def _eval_expr')),
    dict(
        id='acquisition_order_experiment',
        path='NEXUS-121/run.py',
        role='acquisition-order experiment with whole-root verified procedure library',
        markers=()),
    dict(
        id='whole_root_library_experiment',
        path='NEXUS-122/run.py',
        role='16-task whole-root procedure-library experiment; not shared-subexpression abstractions',
        markers=()),
    dict(
        id='public_web_evidence',
        path='nexus046_public_web.py',
        role='historical public web evidence provider; not used by NEXUS-139 and not an oracle',
        markers=('def query_duckduckgo_web_public',)),
    dict(
        id='safe_search_helpers',
        path='nexus045_safe_search.py',
        role='safe public URL/provider helpers for historical evidence acquisition',
        markers=()),
)


COMPETENCY_MAP = (
    dict(
        competency='HRL/Frontier cognitive authority and native execution',
        components=('hrl_access', 'native_access_gates', 'hrl_runtime',
                    'hrl_composer', 'formal_vm_ir'),
        use='native trial execution/verification of candidate objectives; core.unchanged() gate'),
    dict(
        competency='Verification, error recovery and abstention',
        components=('grounded_acquisition_engine', 'epistemic_module',
                    'reconsideration', 'native_access_gates'),
        use='calibration must execute natively; ambiguous/unresolved candidates are not committed'),
    dict(
        competency='Associative/contextual memory and persistent journals',
        components=('memory_module', 'grounded_acquisition_engine',
                    'academy_context'),
        use='isolated NEXUS-139 lexical binding journal, cold-reload persistence'),
    dict(
        competency='Concept-grounded language model on direct-frozen',
        components=('direct_frozen_model', 'model_base', 'training_helpers',
                    'corpus_definitions'),
        use='frozen model parses expanded calibration/held-out utterances; no weight updates'),
    dict(
        competency='Prior bounded library/abstraction research',
        components=('synthesis_library', 'acquisition_order_experiment',
                    'whole_root_library_experiment'),
        use='design reference only; NEXUS-139 Step C is a bounded lexical alias library, not DreamCoder-scale synthesis'),
    dict(
        competency='Public evidence acquisition (historical, not oracle)',
        components=('public_web_evidence', 'safe_search_helpers'),
        use='not invoked in NEXUS-139; available for future controlled evidence acquisition with provenance'),
)


def _checkpoint_entries(root, fit_dir):
    arms = ('concept_first-frozen', 'concept_first-trainable',
            'direct-frozen', 'direct-trainable')
    steps = (256, 512, 1024, 2048)
    rows = []
    for arm in arms:
        for step in steps:
            path = fit_dir / 'arms' / arm / f'step-{step:04d}.pt'
            sidecar = path.with_suffix('.sha256')
            exists = path.is_file()
            digest = sha(path) if exists else None
            receipt = (sidecar.read_text(encoding='ascii').strip()
                       if sidecar.is_file() else None)
            rows.append(dict(
                arm=arm, step=step, path=str(path), exists=exists,
                sha256=digest, sidecar=receipt,
                unchanged=bool(exists and digest is not None
                               and digest == receipt)))
    return rows


def run_inventory(root, fit_dir):
    root = Path(root).resolve()
    fit_dir = Path(fit_dir).resolve()
    components = []
    for item in COMPONENTS:
        path = root / item['path']
        exists = path.is_file()
        digest = sha(path) if exists else None
        found = {}
        if exists:
            text = path.read_text(encoding='utf-8', errors='ignore')
            for marker in item['markers']:
                found[marker] = marker in text
        components.append(dict(
            id=item['id'], path=item['path'], role=item['role'],
            exists=exists, sha256=digest, markers=found,
            markers_ok=all(found.values()) if found else True))
    checkpoints = _checkpoint_entries(root, fit_dir)
    direct_path = fit_dir / 'arms' / 'direct-frozen' / 'step-2048.pt'
    direct_sidecar = direct_path.with_suffix('.sha256')
    direct_digest = sha(direct_path) if direct_path.is_file() else None
    direct_receipt = (direct_sidecar.read_text(encoding='ascii').strip()
                      if direct_sidecar.is_file() else None)
    return dict(
        version='NEXUS-139',
        step='A',
        scope='read-only component inventory; no training, no network, no inference',
        root=str(root),
        fit_dir=str(fit_dir),
        components=components,
        competency_map=list(COMPETENCY_MAP),
        checkpoints=checkpoints,
        direct_frozen=dict(
            path=str(direct_path), exists=direct_path.is_file(),
            sha256=direct_digest, sidecar=direct_receipt,
            unchanged=bool(direct_digest is not None
                           and direct_digest == direct_receipt)),
        all_components_present=all(item['exists'] for item in components),
        all_markers_ok=all(item['markers_ok'] for item in components),
        all_checkpoints_unchanged=all(item['unchanged']
                                      for item in checkpoints),
    )


def write_inventory_report(path, inventory):
    lines = [
        '# NEXUS-139 Step A — read-only component inventory',
        '',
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
              '| Competency | Components | Use in NEXUS-139 |',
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
