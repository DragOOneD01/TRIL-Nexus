"""NEXUS-167R5-AUDIT — read-only audit/design before any character-level
TRIL mechanism is implemented.

Checks (no training, no inference, no network, no corpus raw text reads):
- exact interfaces/symbols of 166A-1..4, 166B, 145B/139/140, 136R3/R4,
  149FR1/155A/164B, 167/R2/R3/R4, HRL 021R1/039, Academy learn loop;
- whether 166A acquisition/ConceptMemory/binding/native verifier can operate
  directly on letters/characters/positions;
- completed run summaries for 166A line, 166B, 167R2, 167R3R2;
- key checkpoint anchor hashes/sidecars;
- independent orthographic exam design L1-L4 + verify/repair, separated from
  the historical masked-character benchmark (threshold 0.40 preserved but not
  treated as the sole letter-competence proof).
Writes only fresh audit outputs under NEXUS-167R5-AUDIT/runs.
"""

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VERSION = 'NEXUS-167R5-AUDIT'

TARGETS = (
    ('NEXUS-166A/DESIGN_166A.md', '166A design', ()),
    ('NEXUS-166A-1/probes166a.py', '166A-1 invented word probes',
     ('build_streams', 'build_query_probes')),
    ('NEXUS-166A-1/run.py', '166A-1 stage 1-3 runner',
     ('main', 'reload_eval')),
    ('NEXUS-166A-2/probes166a2.py', '166A-2 composition/explanation probes',
     ('build_streams', 'build_explanation_episodes')),
    ('NEXUS-166A-3/probes166a3.py', '166A-3 generalization probes (failed)',
     ('build_streams', 'build_query_probes')),
    ('NEXUS-166A-3R1/probes166a3r1.py', '166A-3R1 fixed-world probes',
     ('build_query_probes', '_counterfactual_world')),
    ('NEXUS-166A-4/run.py', '166A-4 vocabulary internalization runner',
     ('_build_internalized_model', '_concept_alignment', 'main')),
    ('NEXUS-166B/model166b.py', '166B real-language ConceptMemory projection',
     ('TokenConceptProjection', 'ConceptMemorySeq2Seq',
      'train_concept_extractor')),
    ('NEXUS-145B/harness145b.py', '145B category/HRL hypothesis loop',
     ('run_hrl_loop_stage', 'make_category_entry')),
    ('NEXUS-139/binding139.py', '139 lexical alias binding/expansion',
     ('resolve_alias', 'expand_text')),
    ('NEXUS-140/binding140.py', '140 definition-to-target binding',
     ('acquire_binding', '_definition_entries')),
    ('NEXUS-136R3/model136.py', '136 ConceptMemory/HRLAdapter/Factor136',
     ('ConceptMemory', 'HRLAdapter', 'Factor136')),
    ('NEXUS-136R4/model136.py', '136R4 pooling-fixed Factor136',
     ('Factor136',)),
    ('NEXUS-136/train136.py', '136 restore/select/native verify',
     ('restore', 'select_objective', '_native_evaluate')),
    ('NEXUS-136R1/corpus136.py', '136 formal-inventory concept vocabulary',
     ('ACTIONS', 'ATTRIBUTES', 'OBJECTS', 'CONCEPT_IDS')),
    ('NEXUS-149FR1/charmodel149fr1.py', '149FR1 char seq2seq/model',
     ('CharMathSeq2Seq', 'encode_batch')),
    ('NEXUS-155A/tokenizer155a.py', '155A word/char hybrid tokenizer',
     ('token_keys', 'encode_tokens', 'build_vocab')),
    ('NEXUS-164B/run.py', '164B real silver evidence extractor',
     ('_eval_extraction', 'main')),
    ('NEXUS-167R2/curriculum167.py', '167 curriculum/concept labels',
     ('concept_vector', 'stage_subsets', 'word_type_split')),
    ('NEXUS-167/model167.py', '167 staged L/W/P/C models',
     ('WordConceptModel', 'PhraseConceptSeq2Seq', 'train_word_stage',
      'train_compose_stage')),
    ('NEXUS-167R3/stage_l.py', '167R3 Stage-L generic masked char model',
     ('MaskedCharGRU', 'stable_accuracy', 'train_arm')),
    ('NEXUS-167R4/stage_l_ext.py', '167R4 Stage-L extended generic model',
     ('MaskedCharGRU', 'train_arm_ext', '_mask_single_batch')),
    ('nexus021r1.py', '8-contract HRL CATALOG/composer',
     ('CATALOG', 'graph', 'Composer')),
    ('nexus039_frontier_core.py', 'frozen HRL Frontier core',
     ('FrozenFrontierEngine',)),
    ('nexus_academy_learn.py', 'historical Academy lesson/rollback/replay',
     ('run', 'self_test', 'main')),
    ('NEXUS-086R1/quant086.py', 'native inventory VM planner (4 group limit)',
     ('plan_for', 'inventory_key', 'token_value')),
    ('DOCS/docs/HISTORICAL_ARCHIVE.md', 'historical archive index',
     ('Historical Archive',)),
)

DATA_TARGETS = (
    ('academy_english_a1_rules.json', 'Academy reviewed rule pack'),
    ('academy_english_a1_composition.json', 'Academy composition recipes'),
)

SUMMARIES = (
    ('NEXUS-166A/runs/arch-audit-v1/summary.json', '166A Phase-0 audit'),
    ('NEXUS-166A-1/runs/grounding-v1/summary.json', '166A-1 stages 1-3'),
    ('NEXUS-166A-2/runs/grounding-stage46-v1/summary.json', '166A-2 stages 4-6'),
    ('NEXUS-166A-3/runs/grounding-generalization-v1/summary.json',
     '166A-3 failed generalization'),
    ('NEXUS-166A-3R1/runs/grounding-generalization-r1-v1/summary.json',
     '166A-3R1 fixed generalization'),
    ('NEXUS-166A-4/runs/conceptmemory-internalization-v1/summary.json',
     '166A-4 ConceptMemory vocab internalization'),
    ('NEXUS-166B/runs/conceptmemory-real-v1/summary.json',
     '166B real-language ConceptMemory pilot'),
    ('NEXUS-167R1/runs/staged-real-r1-v1/summary.json',
     '167R1 failed selfcheck'),
    ('NEXUS-167R2/runs/staged-real-r2-v1/summary.json',
     '167R2 staged L/W/P/C'),
    ('NEXUS-167R3R2/runs/stage-l-diagnostic-r2-v1/summary.json',
     '167R3R2 Stage-L-only diagnostic'),
)

ANCHORS = (
    ('NEXUS-136R4/runs/concept-acquisition-v1/arms/direct-frozen/step-2048.pt',
     '32540e9f0e7ecb7336644cf808f3e90da38074f4f25f7576941a985d3c4b5ea9',
     '136R4 direct-frozen anchor'),
    ('NEXUS-162A/runs/concept-math-v1/models/factor_math162a.pt',
     '521e9c8c4d3e223731978c19ad31850c7811332728fee2b17d7a2e548780f601',
     '162A concept-math baseline'),
    ('NEXUS-164B/runs/semantic-acq-v1/models/evidence164b.pt',
     'd88b840f7bad51d70dcb1b10f57a9a0aaee6e8bba6fe9f6b5bd9576fae25465f',
     '164B real silver evidence extractor'),
    ('NEXUS-166A-4/runs/conceptmemory-internalization-v1/internalized-model.pt',
     'a4dcfca8fa4e821cab8de69a316b4557290a6c417ca201dae856e78e23d7b6e9',
     '166A-4 internalized candidate'),
    ('NEXUS-166B/runs/conceptmemory-real-v1/models/conceptmemory166b.pt',
     '2f4dd9efb8ea8ed0c34cf5622dec6eacbc38d2abf8e54827fe487146f4afc3f3',
     '166B real-language ConceptMemory model'),
    ('NEXUS-167R3R2/runs/stage-l-diagnostic-r2-v1/models/'
     'stage_l_masked_bgru128.pt',
     '7f45230d7bf2feada3685fabb83fa235331a08c827d4b7b2ebb033475f1d49f6',
     '167R3R2 Stage-L best arm'),
)

FEASIBILITY = (
    dict(
        competence='L1 letter identity/discrimination',
        existing_candidate='166A lexical association + ConceptMemory',
        direct_reuse_as_is=False,
        verdict='NO_DIRECT_PATH_FOUND_AS_IS',
        reusable=['journal/conflict/retraction schema pattern',
                  'cold-reload pattern', 'ablation pattern'],
        missing=['character/letter concept targets in ConceptMemory',
                 'explicit letter-form identity data/equivalence',
                 'proof that 166A binding works on single-character surfaces'],
        verification=('No native orthographic verifier in 166A/VM; letter '
                      'identity is currently a transparent tokenizer symbol, '
                      'not a learned ConceptMemory target.')),
    dict(
        competence='L2 position/order binding',
        existing_candidate='140 binding + HRL typed_binding contract',
        direct_reuse_as_is=False,
        verdict='PATTERN_REUSE_ONLY; ADAPTER_OR_NEW_EVIDENCE_REQUIRED',
        reusable=['typed slot binding idea', 'HRL planner scheduling pattern',
                  'association persistence'],
        missing=['positional character slots as typed records',
                 'binding verification on character sequences',
                 'independent position/order exam'],
        verification=('021R1 typed_binding/verify_repair operate on formal '
                      'expression/program typed records, not character '
                      'strings.')),
    dict(
        competence='L3 composition/order discrimination',
        existing_candidate='166A compositional substitution + native VM',
        direct_reuse_as_is=False,
        verdict='NO_NATIVE_ORTHOGRAPHIC_VERIFIER_WITHOUT_NEW_ORACLE',
        reusable=['compositional probe style', 'contrast/negative probe style',
                  'causal lesion style'],
        missing=['string-sequence semantics/verifier',
                 'ordered sequence composition target',
                 'novel sequence exam separated from real words'],
        verification=('166A native VM verifies inventory/quantity state '
                      'transformations; no spelling/order equivalence verifier '
                      'exists for arbitrary letter sequences.')),
    dict(
        competence='L4 orthographic memory/reconstruction',
        existing_candidate='associative memory/journal/cold reload',
        direct_reuse_as_is=False,
        verdict='MEMORY_PATTERN_REUSABLE; NEW EVIDENCE-SUFFICIENCY DESIGN NEEDED',
        reusable=['persistent journal + cold reload',
                  'retract/rollback + causal ablation',
                  'Academy-style replay/safe-step pattern'],
        missing=['separation of memorized reconstruction vs masked-letter '
                 'prediction under ambiguity',
                 'evidence-sufficient reconstruction and verify/repair exams',
                 'mastery thresholds declared independently of 0.40 masked '
                 'benchmark'],
        verification=('167R3R2 masked-character score 0.3525 conflates '
                      'identity, position, memory and prediction; it cannot '
                      'by itself prove/disprove letter knowledge.')),
)

EXAM_SPECS = (
    dict(
        id='L1_letter_identity_discrimination',
        competence='letter identity and form discrimination',
        description=('Present letter forms/symbols and same/different or '
                     'identity queries over the controlled alphabet; include '
                     'upper/lower or equivalent-form pairs only if an explicit '
                     'form map is declared.'),
        inputs='letter or form pair; identity/discrimination query',
        outputs='same/different or identity label',
        evidence='public alphabet/form table; no held-out answer key',
        verifier='exact symbolic comparison against declared target',
        separate_from_masked_prediction=True,
        metrics=['identity_accuracy', 'discrimination_accuracy',
                 'false_accept_rate'],
        threshold_status='proposed; owner must approve before first run',
        proposed_floor=0.95,
    ),
    dict(
        id='L2_position_binding',
        competence='letter-to-position binding and order',
        description=('Given a sequence and a letter, identify its position(s); '
                     'or given sequence and position, identify the letter. '
                     'Include repeated letters, unseen sequences and real-word '
                     'heldout sequences.'),
        inputs='sequence + query position/letter',
        outputs='exact letter/position tuple or no-commitment',
        evidence='public sequence and explicit position query',
        verifier='exact index/symbol comparison',
        separate_from_masked_prediction=True,
        metrics=['binding_exact', 'order_exact', 'abstention_on_ambiguity'],
        threshold_status='proposed; owner must approve before first run',
        proposed_floor=0.90,
    ),
    dict(
        id='L3_composition_order_discrimination',
        competence='sequence composition and order discrimination',
        description=('Construct/copy/reverse/rotate/permutation outputs; '
                     'discriminate CAT vs ACT/TAC/ATC and novel sequences with '
                     'same letters; no requirement that sequence be a word.'),
        inputs='source sequence + explicit operation or two sequence forms',
        outputs='composed sequence or same/different-order label',
        evidence='public operation definition and sequence',
        verifier='exact sequence equality/inequality and structural order check',
        separate_from_masked_prediction=True,
        metrics=['compose_exact', 'order_discrimination_accuracy',
                 'false_accept_rate'],
        threshold_status='proposed; owner must approve before first run',
        proposed_floor=0.90,
    ),
    dict(
        id='L4_orthographic_memory_reconstruction',
        competence='orthographic memory, evidence-sufficient reconstruction, '
                    'verify/repair',
        description=('(a) recall previously taught sequences after cold reload; '
                     '(b) reconstruct only with sufficient evidence (explicit '
                     'candidate set/cue); (c) detect and repair corruption when '
                     'evidence suffices; otherwise abstain. Masked-character '
                     'benchmark remains a separate historical diagnostic.'),
        inputs='taught sequence or corrupted sequence + public evidence/cues',
        outputs='exact sequence or no-commitment with evidence_need',
        evidence='teaching trace, public candidate/cue, explicit corruption flag',
        verifier='exact sequence comparison + evidence-sufficiency guard',
        separate_from_masked_prediction=True,
        metrics=['memory_recall_exact', 'reconstruction_exact',
                 'repair_exact', 'false_accept_rate',
                 'abstention_on_insufficient_evidence'],
        threshold_status='proposed; owner must approve before first run',
        proposed_floor=0.90,
    ),
    dict(
        id='MASKED_CHARACTER_HISTORICAL_BENCHMARK',
        competence='joint orthographic prediction under ambiguity (diagnostic)',
        description=('Keep 167R3/R4 all-position single-mask benchmark and '
                     'threshold 0.40 for historical comparison; never use it as '
                     'the sole proof of learned letters or as the only Stage-L '
                     'gate.'),
        inputs='held-out real word with one character masked',
        outputs='predicted character',
        evidence='train-only real word-type split; no dev/sealed text',
        verifier='exact character comparison with bootstrap CI',
        separate_from_masked_prediction=False,
        metrics=['stable_all_position_accuracy', 'CI95', 'strata'],
        threshold_status='fixed historical threshold 0.40 (unchanged)',
        proposed_floor=0.40,
    ),
)


def _sha_file(path):
    digest = sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _scan_python(path, expected):
    text = Path(path).read_text(encoding='utf-8')
    tree = ast.parse(text, filename=str(path))
    functions, classes, constants = [], {}, []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            functions.append(node.name)
        elif isinstance(node, ast.AsyncFunctionDef):
            functions.append(node.name)
        elif isinstance(node, ast.ClassDef):
            classes[node.name] = [
                child.name for child in node.body
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))]
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    constants.append(target.id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            constants.append(node.target.id)
    top = set(functions) | set(classes) | set(constants)
    missing = [name for name in expected if name not in top]
    return dict(
        sha256=_sha_file(path), lines=len(text.splitlines()),
        functions=functions, classes=classes, constants=constants,
        expected_symbols=list(expected), missing_symbols=missing,
        symbols_present=not missing)


def _json_data_shape(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    out = dict(sha256=_sha_file(path), top_level_type=type(data).__name__)
    if isinstance(data, dict):
        out['keys'] = sorted(data.keys())
        if 'rules' in data and isinstance(data['rules'], list):
            rules = data['rules']
            out['rule_count'] = len(rules)
            out['reviewed_rule_count'] = sum(
                1 for item in rules
                if isinstance(item, dict)
                and item.get('review_status') == 'REVIEWED')
            out['rules_with_prerequisites'] = sum(
                1 for item in rules
                if isinstance(item, dict)
                and item.get('prerequisite_units'))
        if 'recipes' in data and isinstance(data['recipes'], list):
            out['recipe_count'] = len(data['recipes'])
            out['recipe_ids'] = [item.get('id') for item in data['recipes']
                                 if isinstance(item, dict)]
        if 'level' in data:
            out['level'] = data.get('level')
    return out


def _markers(relative, fields):
    text = Path(ROOT / relative).read_text(encoding='utf-8')
    lowered = text.casefold()
    return {field: bool(token in lowered) for field, token in fields.items()}


def _concept_vocab_audit():
    path = ROOT / 'NEXUS-136R1/corpus136.py'
    tree = ast.parse(path.read_text(encoding='utf-8'))
    values = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in (
                        'ACTIONS', 'ATTRIBUTES', 'OBJECTS'):
                    try:
                        values[target.id] = ast.literal_eval(node.value)
                    except Exception:
                        values[target.id] = None
    concept_ids = []
    for key in ('ACTIONS', 'ATTRIBUTES', 'OBJECTS'):
        rows = values.get(key) or []
        concept_ids.extend([row[0] for row in rows if row])
    letter_like = [name for name in concept_ids
                   if len(str(name)) == 1 and str(name).isalpha()]
    return dict(
        concept_ids=concept_ids, concept_count=len(concept_ids),
        letter_like_concepts=letter_like,
        letter_like_concept_count=len(letter_like),
        all_have_role_prefix=bool(concept_ids) and all(
            any(str(name).startswith(prefix)
                for prefix in ('obj:', 'attr:', 'act:', 'cat:', 'prop:'))
            for name in concept_ids))


def _summarize_summary(path):
    if not path.is_file():
        return dict(present=False, path=str(path))
    data = json.loads(path.read_text(encoding='utf-8'))
    out = dict(
        present=True, path=str(path), sha256=_sha_file(path),
        status=data.get('status'),
        capability_result=data.get('capability_result'),
        provenance_status=data.get('provenance_status'),
        promotion=data.get('promotion'),
        protocol_gates_all_true=data.get('protocol_gates_all_true'))
    for key in ('mastery', 'baselines', 'best_arm', 'baseline'):
        if key in data:
            out[key] = data.get(key)
    if 'arms' in data and isinstance(data['arms'], dict):
        out['arms'] = {
            name: dict(
                final_stable=(item.get('final_stable') or {}).get('accuracy'),
                final_legacy=(item.get('final_legacy') or {}).get('accuracy'),
                rollbacks=(item.get('early_stop') or {}).get('rollback_count'))
            for name, item in data['arms'].items()}
    for key in ('dev_extraction', 'sealed_extraction', 'dev_end2end',
                'sealed_end2end', 'svamp_end2end'):
        if key in data:
            out[key] = data.get(key)
    if data.get('stages') and isinstance(data['stages'], dict):
        out['stages'] = {
            stage: dict(mastery=info.get('mastery'))
            for stage, info in data['stages'].items()}
    if data.get('error'):
        out['error_excerpt'] = str(data['error']).splitlines()[0][:200]
    return out


def _check_anchor(path, expected, label):
    if not path.is_file():
        return dict(label=label, path=str(path), present=False,
                    intact=False)
    actual = _sha_file(path)
    sidecar = path.with_suffix('.sha256')
    sidecar_value = sidecar.read_text(encoding='ascii').strip() \
        if sidecar.is_file() else None
    return dict(
        label=label, path=str(path), present=True, sha256=actual,
        expected_sha256=expected,
        sidecar_present=sidecar.is_file(), sidecar_sha256=sidecar_value,
        sidecar_matches=bool(sidecar_value == actual)
        if sidecar_value is not None else None,
        intact=bool(actual == expected))


def selfcheck():
    checks = dict(
        feasibility_rows=bool(len(FEASIBILITY) == 4),
        exam_specs=bool(len(EXAM_SPECS) == 5),
        unique_exam_ids=bool(
            len({item['id'] for item in EXAM_SPECS}) == len(EXAM_SPECS)),
        masked_benchmark_separate=bool(
            [item for item in EXAM_SPECS
             if not item['separate_from_masked_prediction']][0]['proposed_floor']
            == 0.40),
        no_execution_flags=True,
    )
    return dict(checks=checks, all_ok=all(checks.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-167R5-AUDIT/runs')
    out.mkdir(parents=True, exist_ok=False)
    check = selfcheck()
    if not check['all_ok']:
        raise RuntimeError(f'audit selfcheck failed: {check}')

    inventory = []
    missing_files = []
    missing_symbols = []
    for relative, role, expected in TARGETS:
        path = ROOT / relative
        if not path.is_file():
            missing_files.append(relative)
            inventory.append(dict(file=relative, role=role, present=False,
                                  expected_symbols=list(expected),
                                  missing_symbols=list(expected)))
            continue
        if path.suffix == '.py':
            scan = _scan_python(path, expected)
            if scan['missing_symbols']:
                missing_symbols.append(dict(file=relative,
                                            missing=scan['missing_symbols']))
            inventory.append(dict(
                file=relative, role=role, present=True, kind='python',
                sha256=scan['sha256'], lines=scan['lines'],
                functions=scan['functions'], classes=scan['classes'],
                constants=scan['constants'],
                expected_symbols=scan['expected_symbols'],
                missing_symbols=scan['missing_symbols'],
                symbols_present=scan['symbols_present']))
        else:
            text = path.read_text(encoding='utf-8')
            missing = [name for name in expected if name not in text]
            if missing:
                missing_symbols.append(dict(file=relative, missing=missing))
            inventory.append(dict(
                file=relative, role=role, present=True, kind='markdown',
                sha256=_sha_file(path), lines=len(text.splitlines()),
                expected_symbols=list(expected), missing_symbols=missing,
                symbols_present=not missing))

    data_shapes = {}
    for relative, role in DATA_TARGETS:
        path = ROOT / relative
        if not path.is_file():
            missing_files.append(relative)
            data_shapes[relative] = dict(role=role, present=False)
        else:
            data_shapes[relative] = dict(
                role=role, present=True, **_json_data_shape(path))

    concept_audit = _concept_vocab_audit()
    marker_audit = dict(
        probes_166a1=_markers('NEXUS-166A-1/probes166a.py', {
            'letter': 'letter', 'character': 'character',
            'position': 'position', 'surface_field': "'surface'",
            'utterance_field': "'utterance'"}),
        probes_166a4=_markers('NEXUS-166A-4/run.py', {
            'internalized_vocab': 'token_embed',
            'prototype_geometry': 'prototype',
            'character_encoder': 'charmodel',
            'character_features': 'char_features'}),
        binding140=_markers('NEXUS-140/binding140.py', {
            'means_definition': 'means', 'calibration': 'calibration',
            'model_ids_required': 'model.ids',
            'conflict': 'conflict',
            'definition_entry_position_index': 'position=index',
            'character_position_binding': 'character_position',
            'letter_position_binding': 'letter_position'}),
        harness145b=_markers('NEXUS-145B/harness145b.py', {
            'category_loop': 'category', 'hrl_planner': 'graph',
            'native_verify': 'native_evaluate',
            'character_probe': 'character'}),
        native_vm=_markers('NEXUS-086R1/quant086.py', {
            'inventory_planner': 'plan_for',
            'inventory_limit': 'len(groups) > 4',
            'orthographic_verifier': 'orthograph',
            'spelling_verifier': 'spelling'}),
        hrl021=_markers('nexus021r1.py', {
            'recall': 'recall', 'typed_binding': 'typed_binding',
            'verify_repair': 'verify_repair', 'formal_vm': 'formal_vm',
            'character_verifier': 'character'}),
        academy_learn=_markers('nexus_academy_learn.py', {
            'teacher_verified': 'teacher_verified',
            'replay': 'replay', 'kl_distill': 'kl_div',
            'cosine_distill': 'cosine_similarity',
            'safe_history': 'safe_history',
            'rollback_lr_halve': 'lr=max(a.lr/64,lr*.5)',
            'mastery_90': 'a.mastery',
            'structured_only': 'Only structured compositions'}),
        stage_l_r3=_markers('NEXUS-167R3/stage_l.py', {
            'masked_char': 'masked', 'gru': 'gru',
            'concept_memory': 'conceptmemory',
            'typed_binding': 'typed_binding',
            'verify_repair': 'verify_repair',
            'position_exam': 'position_binding'}),
        stage_l_r4=_markers('NEXUS-167R4/stage_l_ext.py', {
            'masked_char': 'mask', 'single_mask_objective':
            'single_mask_positions', 'gru': 'gru',
            'concept_memory': 'conceptmemory',
            'typed_binding': 'typed_binding', 'verify_repair': 'verify_repair'}),
    )
    contract_info = None
    hrl_path = ROOT / 'nexus021r1.py'
    if hrl_path.is_file():
        tree = ast.parse(hrl_path.read_text(encoding='utf-8'))
        for node in tree.body:
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id == 'CATALOG':
                        try:
                            catalog = ast.literal_eval(node.value)
                            contract_info = [row[0] for row in catalog]
                        except Exception:
                            contract_info = None

    summaries = {
        relative: _summarize_summary(ROOT / relative)
        for relative, _label in SUMMARIES}
    summary_labels = {relative: label for relative, label in SUMMARIES}
    anchors = {}
    for relative, expected, label in ANCHORS:
        anchors[relative] = _check_anchor(ROOT / relative, expected, label)

    direct_reuse_flags = dict(
        character_probes_in_166a1=bool(
            marker_audit['probes_166a1']['letter']
            or marker_audit['probes_166a1']['character']),
        letter_like_concepts_in_concept_memory=concept_audit[
            'letter_like_concept_count'],
        orthographic_verifier_in_native_vm=bool(
            marker_audit['native_vm']['orthographic_verifier']
            or marker_audit['native_vm']['spelling_verifier']),
        position_binding_in_binding140=bool(
            marker_audit['binding140']['character_position_binding']
            or marker_audit['binding140']['letter_position_binding']),
        character_verifier_in_hrl021=bool(
            marker_audit['hrl021']['character_verifier']),
        character_encoder_in_166a4=bool(
            marker_audit['probes_166a4']['character_encoder']
            or marker_audit['probes_166a4']['character_features']),
        masked_char_curriculum_in_r3=bool(
            marker_audit['stage_l_r3']['masked_char']),
        concept_memory_in_r3=bool(
            marker_audit['stage_l_r3']['concept_memory']),
        verify_repair_exam_in_r3=bool(
            marker_audit['stage_l_r3']['verify_repair']),
        verify_repair_exam_in_r4=bool(
            marker_audit['stage_l_r4']['verify_repair']),
        academy_historical_safe_loop_present=bool(
            marker_audit['academy_learn']['safe_history']
            and marker_audit['academy_learn']['rollback_lr_halve']
            and marker_audit['academy_learn']['replay']),
    )
    direct_reuse_verdict = dict(
        direct_166a_character_reuse_established=False,
        reason=('166A probes are lexical surface words; 136 ConceptMemory has '
                'no letter-like concepts; binding140 expects a known model '
                'target/alias and calibration; native VM verifies inventory '
                'quantities, not spelling; 166A-4 internalizes vocabulary '
                'rows but has no character encoder.'),
        pattern_reuse_available=[
            'association journal / conflict / retraction / cold reload pattern',
            'HRL planner + Frontier pattern',
            'causal ablation pattern',
            'Academy safe-step/replay/rollback methodology (historical code '
            'present; exact integration not yet verified)'],
        what_must_be_audited_next=[
            'whether a letter concept/prototype target space is valid and '
            'verifiable',
            'whether existing binding/harness can be imported over character '
            'records or needs a minimal adapter',
            'how native verification can be defined for identity/position/'
            'composition without inventing a fake semantic authority',
            'separate exam thresholds approved before any training'],
        no_new_character_architecture_implemented=True)

    feasibility = dict(
        version=VERSION,
        feasibility_rows=FEASIBILITY,
        exam_specs=EXAM_SPECS,
        direct_reuse_flags=direct_reuse_flags,
        direct_reuse_verdict=direct_reuse_verdict,
        masked_benchmark_policy=dict(
            keep_metric=True, keep_threshold=0.40,
            role='historical diagnostic / joint prediction under ambiguity',
            not_sole_letter_mastery_proof=True))
    _write_json(out / 'interface-inventory.json', dict(
        version=VERSION, targets=inventory, data_shapes=data_shapes,
        concept_vocab=concept_audit, markers=marker_audit,
        hrl_contracts=contract_info))
    _write_json(out / 'feasibility-matrix.json', feasibility)
    _write_json(out / 'exam-specs.json', dict(
        version=VERSION, exams=EXAM_SPECS,
        thresholds_policy=('proposed floors are not executed here; owner '
                           'must approve before first Stage-L exam run; '
                           'masked-character 0.40 remains historical only')))
    _write_json(out / 'source-summaries.json', dict(
        version=VERSION,
        summaries={relative: dict(label=summary_labels[relative],
                                  **value)
                   for relative, value in summaries.items()},
        checkpoint_anchors=anchors))

    required_present = bool(not missing_files)
    summaries_present = all(item.get('present') for item in summaries.values())
    anchors_intact = all(item.get('intact') for item in anchors.values())
    gates = dict(
        selfcheck=bool(check['all_ok']),
        required_files_present=required_present,
        expected_symbols_present=bool(not missing_symbols),
        source_summaries_present=summaries_present,
        checkpoint_anchors_intact=anchors_intact,
        no_training_or_inference=True,
        no_network_or_external_llm=True,
        no_raw_third_party_text_read=True,
        no_new_architecture_implemented=True,
        masked_benchmark_kept_at_0_40=True,
        downstream_stages_not_run=True,
        no_promotion=True)
    all_gates = all(gates.values())
    result = dict(
        version=VERSION,
        status='AUDIT_COMPLETE' if all_gates else 'AUDIT_PARTIAL',
        capability_result='INVENTORY_ONLY',
        provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
        promotion='NONE',
        protocol_gates_all_true=bool(all_gates),
        teacher_calls=0,
        training_updates=0,
        note=('167R5 read-only audit: 166A mechanism reuse feasibility for '
              'letters/characters + independent L1-L4 orthographic exam design; '
              'no architecture/training; masked benchmark threshold 0.40 '
              'preserved separately; owner review required before Stage L '
              'implementation.'),
        direct_reuse_verdict=direct_reuse_verdict,
        direct_reuse_flags=direct_reuse_flags,
        concept_vocab=concept_audit,
        hrl_contracts=contract_info,
        markers=marker_audit,
        source_summaries={relative: dict(label=summary_labels[relative],
                                         **value)
                          for relative, value in summaries.items()},
        checkpoint_anchors=anchors,
        exam_specs=EXAM_SPECS,
        feasibility=FEASIBILITY,
        gates=gates,
        missing_files=missing_files,
        missing_symbols=missing_symbols,
        reviewer_decision_required=[
            'approve or amend independent L1-L4 + verify/repair exam specs and '
            'their proposed floors',
            'decide whether to reuse binding/journal/HRL patterns through a '
            'minimal adapter or provide an explicit letter-concept target '
            'space',
            'define native/explicit orthographic verifier boundaries before '
            'any training; no fake semantic authority',
            'keep masked-character benchmark 0.40 historical and not sole gate'])
    _write_json(out / 'summary.json', result)

    lines = [
        f'# {VERSION} — {result["status"]}', '',
        'Production promotion — none. Read-only audit only; no training, '
        'inference, new architecture or downstream Stage W/P/C.', '',
        f"protocol_gates_all_true — `{all_gates}`",
        f"capability_result — `{result['capability_result']}`",
        f"provenance_status — `{result['provenance_status']}`",
        'promotion — `NONE`.', '',
        '## Audit verdict', '',
        f"- direct 166A->character reuse established: "
        f"`{direct_reuse_verdict['direct_166a_character_reuse_established']}`",
        f"- reason: {direct_reuse_verdict['reason']}",
        f"- concept vocabulary: `{concept_audit['concept_count']}` concepts, "
        f"letter-like concepts `{concept_audit['letter_like_concept_count']}`",
        f"- 166A-1 character/letter probes present: "
        f"`{direct_reuse_flags['character_probes_in_166a1']}`",
        f"- native VM orthographic verifier present: "
        f"`{direct_reuse_flags['orthographic_verifier_in_native_vm']}`",
        f"- binding140 position binding present: "
        f"`{direct_reuse_flags['position_binding_in_binding140']}`",
        f"- 166A-4 character encoder present: "
        f"`{direct_reuse_flags['character_encoder_in_166a4']}`",
        f"- R3/R4 concept memory / verify-repair exams present: "
        f"`{direct_reuse_flags['concept_memory_in_r3']}` / "
        f"`{direct_reuse_flags['verify_repair_exam_in_r3']}` / "
        f"`{direct_reuse_flags['verify_repair_exam_in_r4']}`", '',
        '## Completed-line summaries read (no raw text)', '',
        '| summary | status | capability | provenance | promotion | gates |',
        '|---|---|---|---|---|---:|']
    for relative, item in result['source_summaries'].items():
        lines.append(
            f"| `{relative}` | `{item.get('status')}` | "
            f"`{item.get('capability_result')}` | "
            f"`{item.get('provenance_status')}` | "
            f"`{item.get('promotion')}` | "
            f"`{item.get('protocol_gates_all_true')}` |")
    lines += ['', '## Feasibility by orthographic competency', '',
              '| competency | direct reuse? | verdict | reusable | missing |',
              '|---|---|---|---|---|']
    for row in FEASIBILITY:
        lines.append(
            f"| {row['competence']} | `{row['direct_reuse_as_is']}` | "
            f"{row['verdict']} | {', '.join(row['reusable'])} | "
            f"{', '.join(row['missing'])} |")
    lines += ['', '## Independent exam design (proposed; floors need owner approval)', '']
    for exam in EXAM_SPECS:
        lines.append(
            f"- **{exam['id']}** — {exam['competence']}: {exam['description']} "
            f"Metrics `{exam['metrics']}`; proposed floor `{exam['proposed_floor']}`; "
            f"threshold status `{exam['threshold_status']}`")
    lines += ['', '## Policy retained', '',
              '- masked-character benchmark keeps historical threshold `0.40`; '
              'it is a joint prediction-under-ambiguity diagnostic, not sole '
              'proof of letter mastery;',
              '- no Stage W/P/C; no threshold relaxation; no new '
              'LetterConceptMemory/encoder architecture implemented before this '
              'audit;',
              '- no raw third-party text read/stored; no LLM/Colab/cloud; '
              'official GSM8K untouched; promotion NONE.', '',
              '## Checks', '']
    lines += [f'- {key}: `{value}`' for key, value in gates.items()]
    lines += ['', '## Owner decision required before next version', '']
    lines += [f'- {item}' for item in result['reviewer_decision_required']]
    if missing_files:
        lines += ['', '## Missing files', '']
        lines += [f'- `{item}`' for item in missing_files]
    if missing_symbols:
        lines += ['', '## Missing symbols', '']
        lines += [f'- `{item}`' for item in missing_symbols]
    (out / 'REPORT.md').write_text('\n'.join(lines) + '\n',
                                   encoding='utf-8', newline='\n')
    manifest = dict(
        version=VERSION,
        source={p.name: _sha_file(p) for p in HERE.iterdir()
                if p.suffix in ('.py', '.md')},
        command=['python', str(Path(__file__).resolve()), '--out', str(out)])
    _write_json(out / 'manifest.json', manifest)
    with ZipFile(out / 'results.zip', 'x', ZIP_DEFLATED,
                 compresslevel=5) as archive:
        for path in sorted(out.rglob('*')):
            if path.is_file() and path.suffix != '.zip':
                archive.write(path, 'run/' + path.relative_to(out).as_posix())
        for path in HERE.iterdir():
            if path.suffix in ('.py', '.md'):
                archive.write(path, 'source/' + VERSION + '/' + path.name)
    print(json.dumps(dict(
        stage='DONE', status=result['status'],
        protocol_gates_all_true=all_gates,
        direct_reuse_established=False,
        exams=len(EXAM_SPECS),
        feasibility_rows=len(FEASIBILITY),
        anchors_intact=anchors_intact,
        missing_files=missing_files,
        missing_symbols=missing_symbols,
        folder=str(out)), ensure_ascii=True), flush=True)
    return 0 if all_gates else 2


def _write_json(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


if __name__ == '__main__':
    raise SystemExit(main())
