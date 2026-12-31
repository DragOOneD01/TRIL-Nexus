"""NEXUS-170-AUDIT-R1 — Cognitive Educational Interface Inventory.

Read-only inventory focused on the cognitive interfaces required for a
learner that receives observations/feedback, not merely on L/W/P/C/S journals:
1. observation-driven knowledge acquisition (R12/R12R1);
2. reuse of HRL / Frontier and candidate-local relational selection;
3. hypothesis formulation and verification (R12 + reference components);
4. feedback, contradictions and error recovery;
5. persistence and isolation of learner cognitive state.

Static AST extraction + frozen artifact verification only; no project module
imports/execution, no training/inference/network, no file edits.
Writes COGNITIVE_EDUCATIONAL_INTERFACE_INVENTORY.md, summary.json,
INTERFACE_INVENTORY.json, REUSE_MATRIX.md/JSON, REPORT.md, manifest.json.
`promotion=NONE`; `capability_result=INVENTORY_ONLY`.
"""

import argparse
import ast
import hashlib
import json
from pathlib import Path
import time


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VERSION = 'NEXUS-170-AUDIT-R1'
TITLE = 'NEXUS-170-AUDIT-R1 — Cognitive Educational Interface Inventory'

ARTIFACTS = {
    'r12r1_summary': (
        ROOT / 'NEXUS-167R12R1' / 'runs' / 'r12-discovery-r1-v1'
        / 'summary.json'),
    'r12r1_report': (
        ROOT / 'NEXUS-167R12R1' / 'runs' / 'r12-discovery-r1-v1'
        / 'REPORT.md'),
    'r12r1_public': (
        ROOT / 'NEXUS-167R12R1' / 'runs' / 'r12-discovery-r1-v1'
        / 'r12-public.json'),
    'r12r1_journal': (
        ROOT / 'NEXUS-167R12R1' / 'runs' / 'r12-discovery-r1-v1'
        / 'r12-hypothesis-journal.json'),
    'r12r1_cold_predictions': (
        ROOT / 'NEXUS-167R12R1' / 'runs' / 'r12-discovery-r1-v1'
        / 'cold-reload' / 'r12_discovery' / 'predictions.json'),
    'audit169_summary': (
        ROOT / 'NEXUS-169-AUDIT' / 'runs' / 'audit-v1' / 'summary.json'),
    'r169a_summary': (
        ROOT / 'NEXUS-169A' / 'runs' / 'r169a-hard-native-v1'
        / 'summary.json'),
    'r169a_report': (
        ROOT / 'NEXUS-169A' / 'runs' / 'r169a-hard-native-v1'
        / 'REPORT.md'),
    'hrl_core_checkpoint': (
        ROOT / 'runs' / 'NEXUS-007' / 'replay' / 'selected.pt'),
    'hrl_head_checkpoint': (
        ROOT / 'runs' / 'NEXUS-005R7' / 'frontier_deep' / 'selected.pt'),
    'hrl_controller_checkpoint': (
        ROOT / 'runs' / 'NEXUS-006' / 'controller.pt'),
    'hrl_verifier_checkpoint': (
        ROOT / 'runs' / 'NEXUS-008' / 'verifier.pt'),
}
HRL_CHECKPOINT_LABELS = {
    'core': 'hrl_core_checkpoint',
    'head': 'hrl_head_checkpoint',
    'controller': 'hrl_controller_checkpoint',
    'verifier': 'hrl_verifier_checkpoint',
}

COMPONENTS = [
    ('r12_hypothesis_runtime', 'NEXUS-167R12/hypothesis_runtime.py',
     'R12 DiscoveryRuntime/HypothesisGenerator/ObservableVerifier: public '
     'observation acquisition, evidence_need, acquire/retract/conflict, '
     'equivalent, journal/cold reload'),
    ('r12_exams', 'NEXUS-167R12/exams167r12.py',
     'R12 public curriculum/exams: before/after observations, unknown-word '
     'evidence loop, conflict/retraction/insufficient probes, sealed gold'),
    ('r12_controls', 'NEXUS-167R12/controls167r12.py',
     'R12 controls/baselines/ablations for discovery, feedback and evidence'),
    ('r12_entry', 'NEXUS-167R12/run.py',
     'R12 integration entry: frozen HRL selector injection, staged protocol, '
     'cold-reload child without gold, retention/gates'),
    ('r12r1_entry', 'NEXUS-167R12R1/run.py',
     'R12R1 dependency-path fix wrapper; same cognitive protocol/output '
     'isolation under fresh runs path'),
    ('hrl_frontier_core', 'nexus039_frontier_core.py',
     'Frozen HRL Frontier engine: neural multi-hop reachability over graphs'),
    ('hrl_frontier_selector', 'NEXUS-126/frontier126.py',
     'FrontierEvidenceSelector: candidate/evidence reachability over evidence '
     'sets, frozen-config/hash reporting'),
    ('hrl_structural_evidence', 'NEXUS-126/structural126.py',
     'Native structural evidence behavior enumeration over public probes'),
    ('relational_127', 'NEXUS-127/relational127.py',
     'Relational evidence graph over one-step public-probe behavior relations'),
    ('relational_128', 'NEXUS-128/relational128.py',
     'LocalRelationalSelector: candidate-local anchors/goals/relations '
     'HRL reachability selection'),
    ('hypothesis_inventory_144b', 'NEXUS-144B/inventory144b.py',
     'Autonomous hypothesis/observation inventory reference'),
    ('hypothesis_probes_144b', 'NEXUS-144B/probes144b.py',
     'Retrieval-driven hypothesis/evidence observation probes reference'),
    ('hypothesis_probes_145b', 'NEXUS-145B-R1/probes145b.py',
     'Progressive epistemic/evidence-loop probe reference'),
    ('native_synthesis_156a', 'NEXUS-156A/synthesis156a.py',
     'Native structured-evidence synthesis + justification reference'),
    ('grounding_152b', 'NEXUS-152B/grounding152b.py',
     'J1-J8 evidence/justification verification/grounding reference'),
    ('native_access_090r1', 'NEXUS-090R1/access090r1.py',
     'Native access/evidence authority and revisable reading/reconsideration '
     'interface'),
    ('native_gates_090r1', 'NEXUS-090R1/gates090r1.py',
     'Native access/reconsideration regression gates'),
    ('native_runtime_090r4', 'NEXUS-090R4/runtime090r4.py',
     'Native dialogue/runtime interpretation + evidence/reconsideration '
     'integration'),
    ('native_evidence_090r4', 'NEXUS-090R4/evidence090r4.py',
     'Native evidence state/receipt reference'),
    ('native_dialogue_090r4', 'NEXUS-090R4/dialogue090r4.py',
     'Native dialogue/checkpoint interaction reference'),
    ('episodic_memory_010', 'nexus010.py',
     'Content-addressed episodic memory: persistent state/retrieval reference'),
]

COGNITIVE_DOMAINS = [
    dict(
        id='D1_observation_acquisition',
        title='Knowledge acquisition through observations',
        interfaces=[
            'DiscoveryRuntime.discover(experiences, selector, ...)',
            'DiscoveryRuntime.observe_acquire(tokens, before, after)',
            'DiscoveryRuntime.predict_sentence / equivalent',
            'Evidence_need from unknown surface tokens',
        ],
        reusable_for=('a learner can receive public before/after state '
                      'observations and acquire/extend a surface schema '
                      'without a target grammar table; unknown forms request '
                      'before_after_inventories instead of fabricating'),
        evidence_controls=('R12 primary/paraphrase discovery, unknown-word '
                           'before/after, conflict/retraction/restore, '
                           'insufficient states; R169-A limits measured'),
        caveats=('R12 generator reasons over declared single-frame delta '
                 'roles (lose/gain/object/quantity); R169-A showed gaps for '
                 'multi-event, context, same-surface remapping, new length '
                 'templates, type guards; observations must be public and '
                 'structured enough to extract a delta')),
    dict(
        id='D2_hrl_frontier_reuse',
        title='Reuse of HRL and Frontier',
        interfaces=[
            'FrozenFrontierEngine.distances(edges, pairs, size, case_id)',
            'FrontierEvidenceSelector.evaluate/config',
            'LocalRelationalSelector.select/evaluate_candidate',
            'candidate_infos {anchors, goals, relations}',
        ],
        reusable_for=('frozen candidate-local selection over public evidence '
                      'graphs; no new parameters/weight updates; checkpoint '
                      'hashes and call counts recorded; ties/full-goal sets '
                      'retained without Python fallback in owner runs'),
        evidence_controls=('R12R1 HRL config frozen CPU, 12 main calls/76 '
                           'total in R12R1, 4 checkpoint hashes unchanged; '
                           'R169-A protocol HRL frozen'),
        caveats=('graph capacity capped at 16; external independent audit '
                 'found reachability-equivalent-to-BFS and much slower '
                 '(Phase 7A), and HRL is not wired into raw-language or '
                 '151C semantic certification; retain as frozen resource, do '
                 'not regress or claim language gains from HRL alone')),
    dict(
        id='D3_hypothesis_formulation_verification',
        title='Hypothesis formulation and verification',
        interfaces=[
            'HypothesisGenerator.generate(experiences)',
            'ObservableVerifier.verify(hypothesis, experiences)',
            'ReachabilitySelector / HRL selector candidate selection',
            'DiscoveryRuntime.discover report counts',
        ],
        reusable_for=('generic hypothesis generation over declared observable '
                      'primitives, independent public-state replay '
                      'verification, candidate selection separate from '
                      'generation/verification, hand-coded/selection-only '
                      'baseline separation'),
        evidence_controls=('R12 reports generator enumeration/proposals, '
                           'verifier verified/inconsistent, selector '
                           'selection; R169-A H1 12/12 vs harder categories '
                           'failed (H2 0/8, H3 4/12, H4 4/8, H5 8/12, '
                           'H6 4/12)'),
        caveats=('current generator enumerates role-position alignments '
                 'consistent with public observations; R12 is a saturated '
                 'pilot (hand-coded/selection-only also 1.0); reference '
                 '144B/145B/156A/152B patterns are historical/reference, not '
                 'a single unified native hypothesis engine')),
    dict(
        id='D4_feedback_contradiction_recovery',
        title='Feedback, contradictions and error recovery',
        interfaces=[
            'observe_acquire statuses: acquired / consistent / conflict / '
            'no_commitment + evidence_need',
            'retract(tokens) -> retracted/no_commitment',
            'predict_sentence/equivalent no_commitment + reason',
            '090R1 native access/reconsideration gates; 090R4 runtime/'
            'dialogue/evidence',
        ],
        reusable_for=('fail-closed conflict recording, explicit retraction '
                      'and restoration, safe abstention with evidence_need; '
                      'native access/reconsideration checks; rejection of '
                      'silent fabrication'),
        evidence_controls=('R12R1 conflict/retraction/restore/insufficient '
                           'protocol all true; R169-A H3 conflict retained '
                           'old commitment (4 false accepts), H4 same-surface '
                           'remapping unsupported, H6 invalid-slot false '
                           'accepts; controls random/language-only/ablations'),
        caveats=('R12 observe_acquire conflict currently records conflict but '
                 'keeps the previous commitment (R169-A showed unsafe '
                 'confidence on conflicting feedback); no general feedback '
                 'event/update API or rollback of an accepted hypothesis in '
                 'R12; references 090R1/090R4/144B/145B are separate native '
                 'components, not yet wired into a single learner loop')),
    dict(
        id='D5_persistence_isolation',
        title='Persistence and isolation of learner cognitive state',
        interfaces=[
            'DiscoveryRuntime.journal/save/load (schemas, acquisitions, '
            'conflicts, retractions, discovery_history)',
            'R12 cold-reload child loads journal without gold',
            'R12R1 fresh output folder; frozen HRL checkpoints read-only',
            'nexus010 episodic memory persistent store; 090R4 dialogue/'
            'checkpoint references',
        ],
        reusable_for=('reloadable learner state from public journals without '
                      'gold; conflicts/retractions preserved; immutable '
                      'frozen HRL checkpoints; separate runtime instances and '
                      'run folders for test isolation'),
        evidence_controls=('R12R1 cold reload predictions equal True; '
                           'R169-A cold reload verified; frozen artifacts '
                           'SHA-256 unchanged; R12R1 recorded 63 parent '
                           'hashes ok'),
        caveats=('R12 isolation is per-runtime-object/journal/run-folder, '
                 'there is no explicit multi-learner tenant/session/merge '
                 'API or per-learner evidence scope in the current runtime; '
                 'new educational version needs an explicit isolation '
                 'contract before sharing a learner store')),
]

COMPETENCIES = [
    dict(
        id='CE1_observation_delta_acquisition',
        name='Public observation -> delta extraction -> acquired schema',
        source='NEXUS-167R12 hypothesis_runtime; R12R1 run',
        reusable_for='teaching new surface constructions/roles from before/after inventory observations; active evidence_need for unknown tokens',
        interfaces='DiscoveryRuntime.observe_acquire/predict_sentence/equivalent, HypothesisGenerator, ObservableVerifier',
        caveats='single-frame declared delta roles; no raw-language parser; context/multi-event/remap gaps from R169-A'),
    dict(
        id='CE2_frozen_hrl_candidate_selection',
        name='Frozen HRL Frontier candidate-local selection',
        source='nexus039_frontier_core, NEXUS-126/127/128; R12R1 integration',
        reusable_for='selecting candidates over public evidence graphs with frozen checkpoints and no Python fallback in owner run',
        interfaces='FrozenFrontierEngine.distances, FrontierEvidenceSelector, LocalRelationalSelector',
        caveats='16-node cap; external audit finds reachability equivalent BFS/slower; not wired into raw language'),
    dict(
        id='CE3_generator_verifier_separation',
        name='Hypothesis generation + independent public-state verification',
        source='NEXUS-167R12 hypothesis_runtime; R169-A exam',
        reusable_for='separating proposals from evidence verification and selection; reporting generator/verifier/selector metrics honestly',
        interfaces='HypothesisGenerator.generate, ObservableVerifier.verify, ReachabilitySelector/compatibility_select',
        caveats='R12 saturated pilot; R169-A exposes structural limits; reference 144B/145B/156A/152B are historical patterns'),
    dict(
        id='CE4_conflict_retraction_abstention',
        name='Fail-closed conflict, retraction, evidence_need and recovery',
        source='R12/R12R1 protocol; R169-A; 090R1 native access; 090R4 dialogue/evidence',
        reusable_for='explicit feedback/contradiction handling without fabrication; retraction/restore and safe abstention; native reconsideration gates',
        interfaces='observe_acquire conflict/no_commitment, retract, evidence_need, 090R1 access/gates',
        caveats='conflict currently preserves old commitment in R12; no unified feedback-update/recovery loop yet'),
    dict(
        id='CE5_learner_state_journal_cold_reload',
        name='Journaled learner state + cold reload + per-run isolation',
        source='R12 schema/acquisition/conflict/retraction journal; R12R1 cold child; nexus010 persistent memory reference',
        reusable_for='persisting learned schemas/evidence state, deterministic cold reload without gold, separate run/journal per learner/experiment',
        interfaces='journal/save/load, cold-reload child, fresh output directories, immutable HRL checkpoint hashes',
        caveats='no explicit multi-learner/session/merge/evidence-scope contract in current R12 runtime; needs new versioned interface'),
]

REUSE_GAPS = [
    'R12 cognitive discovery is a bounded single-frame pilot; R169-A showed gaps in multi-event composition (0/8), ambiguity/context (4/12), same-surface counterfactual remap (4/8), new length-7 construction (8/12), and invalid-slot false-accept guards (4/12).',
    'No raw-English parser/tokenizer/observation front-end in R12/L/W/P/C/S; educational observations must arrive as public tokens/before-after states or explicit structures; do not hide a parser.',
    'R12 observe_acquire conflict records the event but preserves the old schema commitment; a learner feedback interface must add explicit contradiction state/retraction/recovery policy in a new version, never silently keep a contradicted answer.',
    'HRL/Frontier is frozen and reusable, but external independent Phase 7A found reachability equivalent to BFS and ~1000-1500x slower; it is not causal in 151C or raw-language semantics; preserve as architecture without overclaiming language gains.',
    'R12 learner state is per runtime instance/journal/run folder; no explicit multi-learner isolation, scoped sharing/merge, or tenant evidence boundary exists yet.',
    'Reference native components (090R1 access/gates, 090R4 runtime/evidence/dialogue, 144B/145B probes, 152B justification, 156A synthesis, nexus010 memory) are separate historical/native surfaces; integrating them into an educational learner loop requires a fresh versioned implementation and owner approval.',
    'No external LLM/network/agent at runtime; every educational observation/feedback must be public/evidence-scoped; preserve HRL/evidence authority and avoid parser/semantic veto; promotion NONE.',
]


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True,
                  allow_nan=False)
        stream.write('\n')


def _arg_names(node):
    a = node.args
    args = [arg.arg for arg in getattr(a, 'posonlyargs', [])]
    args += [arg.arg for arg in a.args]
    if a.vararg is not None:
        args.append('*' + a.vararg.arg)
    args += [arg.arg for arg in a.kwonlyargs]
    if a.kwarg is not None:
        args.append('**' + a.kwarg.arg)
    return args


def _doc_first(node):
    doc = ast.get_docstring(node) or ''
    return doc.strip().splitlines()[0][:160] if doc.strip() else None


def _interface(path):
    text = Path(path).read_text(encoding='utf-8', errors='replace')
    tree = ast.parse(text)
    classes = []
    functions = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            methods = []
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    methods.append(dict(
                        name=child.name, args=_arg_names(child),
                        public=not child.name.startswith('_'),
                        doc=_doc_first(child)))
            classes.append(dict(
                name=node.name,
                bases=[ast.unparse(base) for base in node.bases],
                doc=_doc_first(node), methods=methods,
                public_methods=[m['name'] for m in methods
                                if m['public']]))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append(dict(
                name=node.name, args=_arg_names(node),
                public=not node.name.startswith('_'), doc=_doc_first(node)))
    return dict(
        sha256=_sha(path), bytes=Path(path).stat().st_size,
        lines=len(text.splitlines()),
        module_doc=(ast.get_docstring(tree) or '').strip().splitlines()[:2],
        classes=classes, functions=functions,
        class_count=len(classes), function_count=len(functions),
        public_class_names=[c['name'] for c in classes],
        public_function_names=[f['name'] for f in functions if f['public']])


def _verify_chain():
    for label, path in ARTIFACTS.items():
        if not path.is_file():
            raise FileNotFoundError(f'missing artifact: {label}: {path}')
    hashes = {label: dict(path=str(path), sha256=_sha(path))
              for label, path in ARTIFACTS.items()}
    r12 = _read(ARTIFACTS['r12r1_summary'])
    a169 = _read(ARTIFACTS['audit169_summary'])
    r169a = _read(ARTIFACTS['r169a_summary'])
    checks = dict(
        r12r1_status=bool(
            r12.get('status') == 'R12_BOUNDED_DISCOVERY_PASSED'
            and r12.get('protocol_gates_all_true') is True
            and r12.get('capability_result') == 'PARTIAL'
            and r12.get('provenance_status') == 'VERIFIED'
            and r12.get('promotion') == 'NONE'
            and all((r12.get('stage_mastery') or {}).values())),
        audit169_status=bool(
            a169.get('status') == 'AUDIT_COMPLETE'
            and a169.get('protocol_gates_all_true') is True
            and a169.get('capability_result') == 'INVENTORY_ONLY'
            and a169.get('promotion') == 'NONE'),
        r169a_status=bool(
            r169a.get('status') == 'R169A_HARD_EXAM_COMPLETED'
            and r169a.get('protocol_gates_all_true') is True
            and r169a.get('capability_result') == 'PARTIAL'
            and r169a.get('promotion') == 'NONE'),
    )
    recorded = ((r12.get('stage_parents') or {}).get('artifacts') or {})
    recorded_checks = []
    recorded_ok = bool(recorded)
    for label, item in recorded.items():
        path = Path(item.get('path'))
        exists = path.is_file()
        actual = _sha(path) if exists else None
        ok = bool(exists and actual == item.get('sha256'))
        recorded_checks.append(dict(label=label, path=str(path),
                                    exists=exists, unchanged=ok))
        if not ok:
            recorded_ok = False
    checks['recorded_parent_hashes_ok'] = bool(recorded_ok)

    hrl_config = r12.get('hrl_config') or {}
    configured = hrl_config.get('checkpoint_hashes') or {}
    hrl_checks = {}
    for name, artifact_label in HRL_CHECKPOINT_LABELS.items():
        path = ARTIFACTS[artifact_label]
        actual = _sha(path)
        expected = configured.get(name)
        hrl_checks[name] = dict(
            path=str(path), actual_sha256=actual,
            recorded_sha256=expected,
            matched=bool(expected is not None and actual == expected))
    checks['hrl_checkpoint_hashes_match'] = bool(
        len(hrl_checks) == 4
        and all(item['matched'] for item in hrl_checks.values())
        and hrl_config.get('frozen') is True
        and hrl_config.get('new_parameters') == 0
        and hrl_config.get('weight_updates') == 0)
    return dict(
        hashes=hashes,
        summaries=dict(
            r12r1=dict(status=r12.get('status'),
                       capability_result=r12.get('capability_result'),
                       provenance_status=r12.get('provenance_status'),
                       promotion=r12.get('promotion'),
                       hrl_config=hrl_config,
                       hrl_calls_main=r12.get('hrl_calls_main'),
                       hrl_calls_total=r12.get('hrl_calls_total')),
            audit169=dict(status=a169.get('status')),
            r169a=dict(status=r169a.get('status'),
                       capability_result=r169a.get('capability_result'))),
        checks=checks,
        recorded_parent_artifacts_checked=len(recorded_checks),
        recorded_parent_checks=recorded_checks,
        hrl_checkpoint_checks=hrl_checks)


def selfcheck():
    tree = ast.parse(
        'class A:\n  def f(self, x):\n    pass\n'
        'def g(a, b=1):\n  pass\n')
    checks = dict(
        ast_class_extract=[n.name for n in tree.body
                           if isinstance(n, ast.ClassDef)] == ['A'],
        ast_function_extract=[n.name for n in tree.body
                              if isinstance(n, ast.FunctionDef)] == ['g'],
        components_cover_five_domains=len(COMPONENTS) >= 15,
        domains_declared=[d['id'] for d in COGNITIVE_DOMAINS] == [
            'D1_observation_acquisition', 'D2_hrl_frontier_reuse',
            'D3_hypothesis_formulation_verification',
            'D4_feedback_contradiction_recovery',
            'D5_persistence_isolation'],
        competencies_declared=len(COMPETENCIES) >= 5,
        reuse_gaps_declared=len(REUSE_GAPS) >= 5)
    return dict(checks=checks, all_ok=all(checks.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-170-AUDIT-R1/runs')
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(
        version=VERSION, title=TITLE,
        deliverable='Cognitive Educational Interface Inventory',
        status='FAIL', capability_result='UNKNOWN',
        provenance_status='UNKNOWN', promotion='NONE',
        teacher_calls=0, training_updates=0, inference_calls=0,
        transformer_calls=0)
    try:
        sc = selfcheck()
        if not sc['all_ok']:
            raise RuntimeError(f'selfcheck failed: {sc}')
        chain = _verify_chain()
        if not all(chain['checks'].values()):
            raise RuntimeError(f'frozen cognitive chain checks failed: '
                               f'{chain["checks"]}')

        inventory = []
        hashes_before = {}
        for name, rel, role in COMPONENTS:
            path = ROOT / rel
            item = dict(id=name, path=str(path), relative=rel, role=role,
                        present=path.is_file())
            if path.is_file():
                hashes_before[str(path)] = _sha(path)
                try:
                    item['interface'] = _interface(path)
                    item['parsed'] = True
                except Exception as exc:
                    item['parsed'] = False
                    item['parse_error'] = repr(exc)
            else:
                item['parsed'] = False
            inventory.append(item)
        components_present = all(i['present'] for i in inventory)
        components_parsed = all(i.get('parsed') for i in inventory)
        hashes_after = {p: _sha(p) for p in hashes_before}
        components_unchanged = bool(hashes_before == hashes_after)

        _write(out / 'INTERFACE_INVENTORY.json', dict(
            version=VERSION,
            scope=('cognitive educational interfaces: observation '
                   'acquisition, HRL/Frontier, hypothesis/verification, '
                   'feedback/contradiction/recovery, persistence/isolation; '
                   'static AST; no project imports; no raw text'),
            components=inventory))
        _write(out / 'REUSE_MATRIX.json', dict(
            version=VERSION,
            domains=COGNITIVE_DOMAINS,
            competencies=COMPETENCIES,
            gaps=REUSE_GAPS))

        gates = dict(
            selfcheck=bool(sc['all_ok']),
            artifacts_present=True,
            frozen_r12r1_audit169_r169a_verified=bool(
                all(chain['checks'].values())),
            recorded_parent_hashes_ok=bool(
                chain['checks']['recorded_parent_hashes_ok']),
            hrl_checkpoint_hashes_match=bool(
                chain['checks']['hrl_checkpoint_hashes_match']),
            components_present=bool(components_present),
            components_parsed=bool(components_parsed),
            components_unchanged=bool(components_unchanged),
            no_training=True,
            no_inference=True,
            no_network=True,
            no_source_imports_executed=True,
            no_raw_corpus_text=True,
            read_only=True,
            no_promotion=True)
        all_gates = all(gates.values())
        result.update(
            status='AUDIT_COMPLETE' if all_gates else 'AUDIT_PARTIAL',
            capability_result='INVENTORY_ONLY',
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            selfcheck=sc,
            scope=('focused only on cognitive educational interfaces: '
                   'observation acquisition (R12/R12R1), HRL/Frontier, '
                   'hypothesis formulation/verification, feedback/contradiction/
                   'recovery, persistence/isolation; complements '
                   'NEXUS-170-AUDIT L/W/P/C/S inventory'),
            frozen_chain=dict(
                summaries=chain['summaries'], checks=chain['checks'],
                recorded_parent_artifacts_checked=(
                    chain['recorded_parent_artifacts_checked']),
                hrl_checkpoint_checks=chain['hrl_checkpoint_checks'],
                artifact_hashes=chain['hashes']),
            inventory_summary=dict(
                component_count=len(inventory),
                components_present=components_present,
                components_parsed=components_parsed,
                components_unchanged=components_unchanged,
                components=[dict(
                    id=i['id'], relative=i['relative'], present=i['present'],
                    parsed=i.get('parsed'),
                    class_count=(i.get('interface') or {}).get('class_count'),
                    function_count=(i.get('interface') or {}).get(
                        'function_count'),
                    public_classes=(i.get('interface') or {}).get(
                        'public_class_names'),
                    public_functions=(i.get('interface') or {}).get(
                        'public_function_names'))
                    for i in inventory]),
            cognitive_domains=COGNITIVE_DOMAINS,
            competencies=COMPETENCIES,
            reuse_gaps=REUSE_GAPS,
            verdict=dict(
                purpose=('cognitive educational interface inventory '
                         'complementing L/W/P/C/S inventory'),
                core_answer=('R12/R12R1 provides observation-driven schema '
                             'acquisition, generic hypothesis generation, '
                             'public-state verification, fail-closed '
                             'conflict/retraction/evidence_need and cold-'
                             'reloadable journals; HRL/Frontier provides '
                             'frozen candidate-local selection. These are '
                             'reusable cognitive ingredients, but a complete '
                             'learner feedback/recovery and multi-learner '
                             'isolation loop is not yet unified.'),
                principal_gap=('No unified educational feedback/recovery '
                               'protocol with contradiction-driven '
                               'retraction and explicit per-learner state '
                               'isolation/merge; current R12 conflict keeps '
                               'old commitment and isolation is per runtime/'
                               'journal/run folder.'),
                recommended_next=('owner-approved fresh version defining a '
                                  'Cognitive Educational Interface that '
                                  'accepts public observations/feedback, '
                                  'uses R12 generator/verifier + frozen HRL '
                                  'selection, exposes contradiction/'
                                  'retraction/evidence_need and explicit '
                                  'per-learner journal isolation; no parser, '
                                  'no hidden LLM, preserve access authority')),
            gates=gates,
            seconds=round(time.monotonic() - started, 3))
        _write(out / 'summary.json', result)

        title_lines = [
            f'# {TITLE}', '',
            f'**Status:** {result["status"]} · '
            f'`capability_result={result["capability_result"]}` · '
            f'`provenance_status={result["provenance_status"]}` · '
            '`promotion=NONE`', '',
            'Read-only static inventory of cognitive educational interfaces '
            'that complement `NEXUS-170-AUDIT` (latest L/W/P/C/S). Scope is '
            'focused exclusively on: observation-driven acquisition, HRL/'
            'Frontier reuse, hypothesis formulation/verification, feedback/'
            'contradictions/recovery, and persistence/isolation of learner '
            'cognitive state. No project module was imported or executed; no '
            'training/inference/network/file edits.', '',
            '## Cognitive educational domains', '']
        for dom in COGNITIVE_DOMAINS:
            title_lines += [
                f"### {dom['id']} — {dom['title']}", '',
                f"- **Interfaces:** `{dom['interfaces']}`",
                f"- **Reusable for:** {dom['reusable_for']}",
                f"- **Evidence/controls:** {dom['evidence_controls']}",
                f"- **Caveats:** {dom['caveats']}", '']
        title_lines += ['## Static component interfaces (AST)', '']
        for item in inventory:
            iface = item.get('interface') or {}
            title_lines.append(
                f"- `{item['id']}` (`{item['relative']}`): present "
                f"`{item['present']}`, parsed `{item.get('parsed')}`, "
                f"sha256 `{iface.get('sha256')}`; classes "
                f"`{iface.get('public_class_names')}`; functions "
                f"`{iface.get('public_function_names')}`")
            for cls in iface.get('classes') or []:
                if cls.get('public_methods'):
                    title_lines.append(
                        f"  - `{cls['name']}` public methods: "
                        f"`{cls['public_methods']}`")
        title_lines += ['', '## Reusable cognitive competencies', '']
        for comp in COMPETENCIES:
            title_lines.append(
                f"- **{comp['id']} — {comp['name']}** ({comp['source']}): "
                f"reuse for {comp['reusable_for']}; interfaces: "
                f"{comp['interfaces']}; caveats: {comp['caveats']}")
        title_lines += ['', '## Gaps to resolve in a new version', '']
        title_lines += [f'- {gap}' for gap in REUSE_GAPS]
        title_lines += ['', '## Frozen chain / HRL checkpoints verified', '',
                        f"- summaries `{chain['summaries']}`",
                        f"- recorded R12R1 parent artifacts checked "
                        f"`{chain['recorded_parent_artifacts_checked']}` ok "
                        f"`{chain['checks']['recorded_parent_hashes_ok']}`",
                        f"- HRL checkpoints matched: "
                        f"`{all(x['matched'] for x in chain['hrl_checkpoint_checks'].values())}`",
                        '', '## Checks', '']
        title_lines += [f'- {key}: `{value}`'
                        for key, value in gates.items()]
        title_lines += ['', '## Limits', '',
                        '- Static read-only inventory only; interfaces '
                        'collected via AST, not executed; no implementation, '
                        'training, inference, network or raw corpus text; '
                        'owner approval required before implementation; '
                        'promotion NONE.']
        (out / 'COGNITIVE_EDUCATIONAL_INTERFACE_INVENTORY.md').write_text(
            '\n'.join(title_lines) + '\n', encoding='utf-8', newline='\n')

        hrl_match_summary = {
            key: value['matched']
            for key, value in chain['hrl_checkpoint_checks'].items()}
        lines = [
            f'# {TITLE} — {result["status"]}', '',
            'Production promotion — none. Read-only cognitive educational '
            'interface audit; complements NEXUS-170-AUDIT; no training/'
            'inference/network/imports; promotion NONE.', '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{result['capability_result']}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Frozen R12R1 / audit169 / R169-A verification', '',
            f"- summaries `{chain['summaries']}`",
            f"- recorded R12R1 parent artifacts `{chain['recorded_parent_artifacts_checked']}` "
            f"ok `{chain['checks']['recorded_parent_hashes_ok']}`",
            f"- HRL checkpoint hashes match `{chain['checks']['hrl_checkpoint_hashes_match']}` "
            f"({hrl_match_summary})",
            '', '## Cognitive domains', '']
        for dom in COGNITIVE_DOMAINS:
            lines.append(
                f"- **{dom['id']} — {dom['title']}**: reuse for "
                f"{dom['reusable_for']}; caveats: {dom['caveats']}")
        lines += ['', '## Reusable competencies', '']
        for comp in COMPETENCIES:
            lines.append(
                f"- **{comp['id']} — {comp['name']}**: {comp['reusable_for']}; "
                f"caveats: {comp['caveats']}")
        lines += ['', '## Gaps', '']
        lines += [f'- {gap}' for gap in REUSE_GAPS]
        lines += ['', '## Checks', '']
        lines += [f'- {key}: `{value}`' for key, value in gates.items()]
        lines += ['', '## Limits', '',
                  '- Static read-only audit only; interfaces collected via '
                  'AST, not executed; no R170 implementation, training, '
                  'inference, network or raw corpus text; owner approval '
                  'required before implementation; promotion NONE.']
        (out / 'REPORT.md').write_text(
            '\n'.join(lines) + '\n', encoding='utf-8', newline='\n')

        matrix = [
            f'# {TITLE} — Reuse Matrix', '',
            'Read-only NEXUS-170-AUDIT-R1 output. Focus: observation '
            'acquisition, HRL/Frontier, hypothesis formulation/verification, '
            'feedback/contradictions/recovery, persistence/isolation.', '']
        for dom in COGNITIVE_DOMAINS:
            matrix += [
                f"## {dom['id']} — {dom['title']}", '',
                f"- **Interfaces:** {dom['interfaces']}",
                f"- **Reusable for:** {dom['reusable_for']}",
                f"- **Evidence/controls:** {dom['evidence_controls']}",
                f"- **Caveats:** {dom['caveats']}", '']
        matrix += ['## Gaps to resolve in a fresh version', '']
        matrix += [f'- {gap}' for gap in REUSE_GAPS]
        matrix += ['', '## Non-negotiable constraints', '',
                   '- No in-place edits; every implementation/fix is a fresh '
                   'version directory.',
                   '- No external LLM/network/agent at runtime; no hardcoded '
                   'answers/grammar table; preserve HRL/evidence authority; '
                   'parser/semantic layer never vetoes evidence.',
                   '- Learner observations/feedback must be public and '
                   'evidence-scoped; preserve frozen artifacts and prior '
                   'competences; promotion NONE.', '']
        (out / 'REUSE_MATRIX.md').write_text(
            '\n'.join(matrix) + '\n', encoding='utf-8', newline='\n')
        _write(out / 'manifest.json', dict(
            version=VERSION,
            source={p.name: _sha(p) for p in HERE.iterdir()
                    if p.suffix in ('.py', '.md')},
            command=[__import__('sys').executable,
                     *(__import__('sys').argv)]))
        print(json.dumps(dict(
            stage='DONE', status=result['status'], all_gates=all_gates,
            components=len(inventory), folder=str(out)),
            ensure_ascii=True), flush=True)
        return 0 if all_gates else 2
    except Exception:
        import traceback
        result.update(status='FAIL', capability_result='FAIL',
                      provenance_status='UNKNOWN',
                      error=traceback.format_exc())
        error_path = out / 'summary.json'
        if error_path.exists():
            error_path = out / 'error-summary.json'
        _write(error_path, result)
        print(json.dumps(dict(stage='ERROR', detail=traceback.format_exc()),
                         ensure_ascii=True), flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
