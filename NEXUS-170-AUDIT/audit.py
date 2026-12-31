"""NEXUS-170-AUDIT — Native Educational Interface Inventory.

Read-only inventory of the latest L/W/P/C/S interfaces usable for teaching /
curriculum / educational evidence workflows in TRIL-Nexus.

Scope fixed by owner: ONLY the latest implemented versions of stages
L (Stage-L letter runtime), W (word concepts), P (phrase concepts),
C (composed structures), S (semantic runtime + latest Tier-4 semantic
lexicon expansion). No parser, HRL, discovery or external-curriculum
components are included in this audit.

Read-only static AST extraction + frozen-report verification only; no project
module imports/execution, no training/inference/network, no file edits.
Writes NATIVE_EDUCATIONAL_INTERFACE_INVENTORY.md, summary.json,
INTERFACE_INVENTORY.json, REUSE_MATRIX.md/JSON, REPORT.md and manifest.json.
`promotion=NONE`; INVENTORY_ONLY.
"""

import argparse
import ast
import hashlib
import json
from pathlib import Path
import time


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VERSION = 'NEXUS-170-AUDIT'
TITLE = 'NEXUS-170-AUDIT — Native Educational Interface Inventory'

ARTIFACTS = {
    'stage_l_summary': (
        ROOT / 'NEXUS-167R5R4' / 'runs' / 'orthographic-exams-r4-v1'
        / 'summary.json'),
    'stage_l_associations': (
        ROOT / 'NEXUS-167R5R4' / 'runs' / 'orthographic-exams-r4-v1'
        / 'letter-associations.json'),
    'stage_w_summary': (
        ROOT / 'NEXUS-167R6' / 'runs' / 'stage-w-words-v1'
        / 'summary.json'),
    'stage_p_summary': (
        ROOT / 'NEXUS-167R7' / 'runs' / 'stage-p-phrases-v1'
        / 'summary.json'),
    'stage_c_summary': (
        ROOT / 'NEXUS-167R8' / 'runs' / 'stage-c-structures-v1'
        / 'summary.json'),
    'stage_s_summary': (
        ROOT / 'NEXUS-167R9' / 'runs' / 'stage-s-semantics-v1'
        / 'summary.json'),
    'tier4_summary': (
        ROOT / 'NEXUS-167R11T4' / 'runs' / 'tier4-semantic-v1'
        / 'summary.json'),
    'tier4_lexicon': (
        ROOT / 'NEXUS-167R11T4' / 'runs' / 'tier4-semantic-v1'
        / 'tier4-lexicon.json'),
    'tier4_word_teaching': (
        ROOT / 'NEXUS-167R11T4' / 'runs' / 'tier4-semantic-v1'
        / 'tier4-word-teaching.json'),
}

COMPONENTS = [
    ('stage_l_letter_runtime', 'NEXUS-167R5/letter_runtime.py',
     'Latest Stage-L runtime unchanged by R5R4 evaluator wrapper: explicit '
     '26-letter concept space, associative forms, positional binding, order '
     'composition, orthographic memory reconstruction/verify/repair'),
    ('stage_w_word_runtime', 'NEXUS-167R6/word_runtime.py',
     'Latest Stage-W WordConceptMemory/WordRuntime: word form -> opaque '
     'concept, conflict fail-closed, single-substitution repair, journals'),
    ('stage_p_phrase_runtime', 'NEXUS-167R7/phrase_runtime.py',
     'Latest Stage-P PhraseConceptRuntime: ordered word-concept phrase '
     'concepts, composition, order discrimination, reconstruction/repair'),
    ('stage_c_structure_runtime', 'NEXUS-167R8/structure_runtime.py',
     'Latest Stage-C StructureConceptRuntime: explicit phrase/group/bind '
     'structure nodes, hierarchy, partial reconstruction, selective repair'),
    ('stage_s_semantic_runtime', 'NEXUS-167R9/semantic_runtime.py',
     'Latest Stage-S SemanticLexicon/SemanticRuntime: typed atom lexicon, '
     'semantic composition over structures, claims, semantic reconstruction/'
     'repair, conflict/retraction/cold reload'),
    ('stage_s_tier4_latest', 'NEXUS-167R11T4/tier4_runtime.py',
     'Latest Stage-S semantic lexicon expansion: Tier-4 3000-concept '
     'journal wrapper, legacy preservation, conflict/retraction/cold reload, '
     'exam dispatch'),
]

COMPETENCIES = [
    dict(
        id='L_orthographic_concepts',
        name='Orthographic letter-concept space + position binding/order + verify/repair',
        source='NEXUS-167R5R4 run over unchanged NEXUS-167R5 letter_runtime.py',
        reusable_for=('representing arbitrary taught English word spellings as '
                      'position-bound letter-concept sequences; learning '
                      'lowercase/uppercase form associations; order-sensitive '
                      'composition; unique one-letter repair and abstention; '
                      'orthographic front-end for new curriculum word forms'),
        interface_notes=('LetterConceptSpace(acquire/resolve/...), '
                         'PositionBinder(resolve_sequence/bind), '
                         'OrderComposer, OrthographicMemory(teach/recall/'
                         'reconstruct/verify/repair), LetterRuntime; '
                         'journals + cold reload'),
        caveats=('26 explicit orthogonal letter prototypes; no morphology, '
                 'synonyms or semantics; only unique single-substitution '
                 'repair; non-letter/punctuation forms fail closed unless a '
                 'new versioned letter space handles them')),
    dict(
        id='W_word_concept_memory',
        name='Word form -> opaque concept memory with fail-closed conflict and repair',
        source='NEXUS-167R6 Stage-W (STAGE_W_WORD_CONCEPTS_PASSED)',
        reusable_for=('teaching new English surface forms directly to stable '
                      'learned concept IDs; multiple surface forms may be '
                      'taught to the same concept ID (synonym entry point); '
                      'orthographic variants/typo repair; conflict/consistent '
                      'failing closed; word journals and cold reload'),
        interface_notes=('WordConceptMemory.learn(form, concept)/predict(form) '
                         '/journal/save/load; WordRuntime(public); '
                         'associations keyed by learned letter-concept '
                         'sequence (or raw hash in no-L arm) -> int concept; '
                         'learn returns bound/consistent/conflict/no_commitment'),
        caveats=('current contract is one concept per surface form: same '
                 'form -> different concept returns conflict; no native '
                 'polysemy/context-dependent sense split; concepts are opaque; '
                 'latest frozen vocabulary is the Tier-4 3000-word memory')),
    dict(
        id='P_phrase_concepts',
        name='Ordered phrase concepts over learned word concepts',
        source='NEXUS-167R7 Stage-P (STAGE_P_PHRASE_CONCEPTS_PASSED)',
        reusable_for=('teaching multi-word English phrases/constructions as '
                      'ordered word-concept sequences; composition/order '
                      'discrimination; unique reconstruction and phrase/'
                      'word-typo repair; synonyms automatically share phrase '
                      'key when mapped to same word concept'),
        interface_notes=('PhraseConceptRuntime.learn_phrase(tokens, '
                         'phrase_concept), compose(tokens), predict, '
                         'verify/repair/reconstruct, journal/save/load; '
                         'resolves tokens through frozen Stage-W memory; '
                         'phrase key = ordered tuple of word concepts'),
        caveats=('takes explicit token lists; no parser/syntax induction; '
                 'phrase identity is exact ordered concept tuple (no '
                 'built-in paraphrase/word-order equivalence beyond concept '
                 'mapping); no grammar discovery claim')),
    dict(
        id='C_composed_structures',
        name='Hierarchical group/bind structures with partial/selective repair',
        source='NEXUS-167R8 Stage-C (STAGE_C_COMPOSED_STRUCTURES_PASSED)',
        reusable_for=('curriculum-supplied hierarchical structures: phrase '
                      'leaves, ordered groups, cross-phrase binds, partial '
                      'missing-phrase reconstruction, selective leaf/bind '
                      'repair; structural carrier for semantic composition'),
        interface_notes=('Node schema: {"kind":"phrase","ref_id","tokens"}, '
                         '{"kind":"group","children"}, '
                         '{"kind":"bind","bind_id","ref_id","word_index"}, '
                         '{"kind":"missing_phrase"}; '
                         'StructureConceptRuntime.learn_structure/compose/'
                         'predict/verify/repair/reconstruct/save/load'),
        caveats=('explicit public structure nodes required; no automatic '
                 'English syntax parser, quantifier/negation or discourse '
                 'layer; hierarchy/order must be supplied by curriculum or '
                 'a future versioned extension')),
    dict(
        id='S_semantic_lexicon_and_composition',
        name='Typed semantic atoms + semantic composition/claims/reconstruction',
        source='NEXUS-167R9 Stage-S (STAGE_S_SEMANTIC_LAYER_PASSED)',
        reusable_for=('grounding learned word concepts in opaque typed atoms; '
                      'composing semantic trees over frozen structures; '
                      'verifying semantic claims; semantic-constrained '
                      'reconstruction and selective repair; explicit '
                      'abstention when lexicon/binds/claims unresolved'),
        interface_notes=('SemanticLexicon.acquire(concept, atom, atom_type, '
                         'evidence)/resolve/retract/journal/save/load; '
                         'SemanticRuntime.resolve_word_semantics, '
                         'compose_semantic, verify_claim, '
                         'reconstruct_semantic, repair_semantic; '
                         'bind_semantics toggle'),
        caveats=('atoms/types are opaque controlled labels supplied by public '
                 'curriculum; no real-world dictionary semantics; semantic '
                 'output is revisable reading only, never authority/veto over '
                 'HRL/evidence; grounding coverage limited to acquired '
                 'concepts')),
    dict(
        id='S_tier4_lexicon_scaling',
        name='Tier-4 3000-concept semantic lexicon journal + cold reload',
        source='NEXUS-167R11T4 (R11_TIER4_SEMANTIC_EXPANSION_PASSED)',
        reusable_for=('frozen latest semantic lexicon base (3000 grounded '
                      'concepts over 3000 learned word concepts) with legacy '
                      'preservation, conflict fail-closed, retraction/restore, '
                      'journal versioning and cold reload; base for extending '
                      'English curriculum semantics in a NEW version'),
        interface_notes=('Tier4SemanticLexicon.acquire/resolve/retract/'
                         'journal/save/load; evidence field retained; entries '
                         'keyed by concept id -> {atom,type,evidence}; '
                         'Tier4ExamRuntime dispatches controlled semantic '
                         'exam blocks to SemanticRuntime'),
        caveats=('legacy Tier-3 1000 mappings and 1200 word concepts preserved '
                 'exactly; all 3000 concepts are controlled opaque typed '
                 'atoms, not real-world dictionary senses; extending requires '
                 'a fresh version/journal with explicit compatibility checks')),
]

EDUCATIONAL_INTERFACE_MATRIX = [
    dict(
        stage='L', runtime='NEXUS-167R5/letter_runtime.py',
        classes=['LetterConceptSpace', 'PositionBinder', 'OrderComposer',
                 'OrthographicMemory', 'LetterRuntime'],
        teach=('LetterConceptSpace form->letter-concept acquisition '
               '(including learned case variants); OrthographicMemory.teach '
               'for word/sequence forms and positions'),
        query=('LetterRuntime.predict / OrthographicMemory.recall, '
               'reconstruct, verify, repair; position/order resolution'),
        evidence_and_safety=('learned associations only; conflict/unknown '
                             'fail closed; unique single-substitution repair; '
                             'abstention on ambiguity/insufficient evidence; '
                             'journal/cold reload'),
        educational_role=('first stage for new English word spellings: '
                          'teach orthographic forms as letter-concept '
                          'sequences and reuse binding/repair before W')),
    dict(
        stage='W', runtime='NEXUS-167R6/word_runtime.py',
        classes=['WordConceptMemory', 'WordRuntime'],
        teach=('learn(form, concept) explicit public lessons; multiple forms '
               'may be taught to the same concept ID (synonym/paradigm '
               'surface forms)'),
        query=('predict(form) -> concept or no_commitment; WordRuntime public '
               'exam prediction'),
        evidence_and_safety=('same form -> different concept fails closed as '
                             'conflict; consistent repeats accepted; unique '
                             'one-letter repair only via Stage-L; journal/'
                             'cold reload'),
        educational_role=('core lexical acquisition interface: word form -> '
                          'stable opaque concept; curriculum decides concept '
                          'IDs/synonym grouping; no parser required')),
    dict(
        stage='P', runtime='NEXUS-167R7/phrase_runtime.py',
        classes=['PhraseConceptRuntime'],
        teach=('learn_phrase(tokens, phrase_concept) explicit phrase tuple '
               'lessons; resolved through frozen W memory'),
        query=('compose(tokens) -> word-concept sequence/phrase concept; '
               'recall, partial reconstruction, verify and repair through '
               'public exam/predict interfaces'),
        evidence_and_safety=('phrase key is exact ordered word-concept '
                             'tuple; conflicts fail closed; phrase/word-typo '
                             'repair with abstention; journal/cold reload'),
        educational_role=('teach multi-word English phrases/constructions; '
                          'shared word concepts make synonyms collapse to '
                          'the same phrase concept; order remains explicit')),
    dict(
        stage='C', runtime='NEXUS-167R8/structure_runtime.py',
        classes=['StructureConceptRuntime'],
        teach=('learn_structure(node, structure_concept) over explicit '
               'phrase/group/bind/missing_phrase public node schema'),
        query=('compose(node), partial reconstruction, verify and selective '
               'leaf/bind repair; structure public predict interface'),
        evidence_and_safety=('hierarchical groups and cross-phrase binds; '
                             'order/hierarchy discrimination; exact schema '
                             'validation with fail-closed errors; journal/'
                             'cold reload'),
        educational_role=('curriculum supplies structured English '
                          'constructions (phrase leaves, ordered groups, '
                          'binds) for compositional semantic teaching')),
    dict(
        stage='S', runtime='NEXUS-167R9/semantic_runtime.py',
        classes=['SemanticLexicon', 'SemanticRuntime'],
        teach=('SemanticLexicon.acquire(concept, atom, atom_type, evidence) '
               'typed atom curriculum; SemanticRuntime composes over frozen '
               'C structures and binds'),
        query=('resolve_word_semantics, compose_semantic, verify_claim, '
               'reconstruct_semantic, repair_semantic; explicit abstention '
               'on ungrounded/unknown/ambiguous cases'),
        evidence_and_safety=('lexicon conflict/retraction/cold reload; '
                             'semantic claims verified over learned atoms/'
                             'binds; semantic reading is revisable only '
                             '(no veto over HRL/evidence)'),
        educational_role=('ground learned word concepts and structures in '
                          'typed semantic atoms and verify semantic claims/'
                          'reconstructions')),
    dict(
        stage='S-Tier4', runtime='NEXUS-167R11T4/tier4_runtime.py',
        classes=['Tier4SemanticLexicon', 'Tier4ExamRuntime'],
        teach=('Tier4SemanticLexicon.acquire with evidence; legacy Tier-3 '
               '1000 mappings/1200 word concepts preserved in frozen base'),
        query=('resolve(concept), journal inspection; Tier4ExamRuntime '
               'dispatches controlled semantic exam blocks to runtime'),
        evidence_and_safety=('3000 grounded concepts over 3000 word concepts; '
                             'conflict fail-closed; retraction/restore; '
                             'legacy compatibility; cold reload'),
        educational_role=('latest semantic lexicon base (3000 concepts) for '
                          'extending English curriculum semantics in a fresh '
                          'version while preserving legacy mappings')),
]

REUSE_GAPS = [
    'Scope: only latest L/W/P/C/S runtimes are audited; no parser, HRL discovery, external curriculum or Transformer component is included here.',
    'No raw-English parser/tokenizer/syntax constructor exists in L/W/P/C/S: inputs are taught forms, token sequences and explicit structure nodes supplied publicly by curriculum.',
    'Stage-W key is surface form (letter-concept sequence) -> one concept; same form with a different concept conflicts fail-closed. Polysemy/context-dependent senses need a new versioned multi-sense interface, not an in-place edit.',
    'Multiple surface forms can map to one concept by explicit teaching (synonyms/paradigm forms); Stage-P phrase keys then collapse when token concepts match. No automatic synonym discovery exists.',
    'Non-letter characters/punctuation/multi-word tokenization are outside the current 26-letter Stage-L space and fail closed; a new versioned letter/form extension is needed if curriculum uses them.',
    'Stage-P phrase concepts are exact ordered tuples of word concepts; word-order/paraphrase equivalence is not inferred automatically; curriculum must teach the equivalence or use shared concepts/structures.',
    'Stage-C structure nodes (phrase/group/bind/missing_phrase) are explicit public schemas; hierarchy, scope, quantifiers, negation and discourse are not parsed automatically.',
    'Stage-S atoms are opaque typed labels, not a real dictionary; all semantic groundings and claim evidence must be taught publicly; no external dictionary/network/LLM.',
    'Stage-S/Tier4 semantic layer is a revisable reading only and never a veto over HRL/evidence; extending it must preserve legacy entries and cold-reload/conflict/retraction tests.',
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
    l = _read(ARTIFACTS['stage_l_summary'])
    w = _read(ARTIFACTS['stage_w_summary'])
    p = _read(ARTIFACTS['stage_p_summary'])
    c = _read(ARTIFACTS['stage_c_summary'])
    s = _read(ARTIFACTS['stage_s_summary'])
    t4 = _read(ARTIFACTS['tier4_summary'])
    checks = dict(
        stage_l=bool(
            l.get('status') == 'STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED'
            and l.get('protocol_gates_all_true') is True
            and l.get('promotion') == 'NONE'
            and (l.get('results') or {}).get('all_mastery') is True),
        stage_w=bool(
            w.get('status') == 'STAGE_W_WORD_CONCEPTS_PASSED'
            and w.get('protocol_gates_all_true') is True
            and w.get('promotion') == 'NONE'
            and all((w.get('stage_w_mastery') or {}).values())),
        stage_p=bool(
            p.get('status') == 'STAGE_P_PHRASE_CONCEPTS_PASSED'
            and p.get('protocol_gates_all_true') is True
            and p.get('promotion') == 'NONE'
            and all((p.get('stage_p_mastery') or {}).values())),
        stage_c=bool(
            c.get('status') == 'STAGE_C_COMPOSED_STRUCTURES_PASSED'
            and c.get('protocol_gates_all_true') is True
            and c.get('promotion') == 'NONE'
            and all((c.get('stage_c_mastery') or {}).values())),
        stage_s=bool(
            s.get('status') == 'STAGE_S_SEMANTIC_LAYER_PASSED'
            and s.get('protocol_gates_all_true') is True
            and s.get('promotion') == 'NONE'
            and all((s.get('stage_s_mastery') or {}).values())),
        tier4=bool(
            t4.get('status') == 'R11_TIER4_SEMANTIC_EXPANSION_PASSED'
            and t4.get('protocol_gates_all_true') is True
            and t4.get('promotion') == 'NONE'
            and all((t4.get('stage_tier4_mastery') or {}).values())),
    )
    recorded = ((t4.get('stage_parents') or {}).get('artifacts') or {})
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
    return dict(
        hashes=hashes,
        summaries=dict(
            stage_l=dict(status=l.get('status'),
                         capability_result=l.get('capability_result'),
                         provenance_status=l.get('provenance_status'),
                         promotion=l.get('promotion')),
            stage_w=dict(status=w.get('status'),
                         capability_result=w.get('capability_result'),
                         provenance_status=w.get('provenance_status'),
                         promotion=w.get('promotion')),
            stage_p=dict(status=p.get('status'),
                         capability_result=p.get('capability_result'),
                         provenance_status=p.get('provenance_status'),
                         promotion=p.get('promotion')),
            stage_c=dict(status=c.get('status'),
                         capability_result=c.get('capability_result'),
                         provenance_status=c.get('provenance_status'),
                         promotion=c.get('promotion')),
            stage_s=dict(status=s.get('status'),
                         capability_result=s.get('capability_result'),
                         provenance_status=s.get('provenance_status'),
                         promotion=s.get('promotion')),
            tier4=dict(status=t4.get('status'),
                       capability_result=t4.get('capability_result'),
                       provenance_status=t4.get('provenance_status'),
                       promotion=t4.get('promotion'))),
        checks=checks,
        recorded_parent_artifacts_checked=len(recorded_checks),
        recorded_parent_checks=recorded_checks)


def selfcheck():
    tree = ast.parse(
        'class A:\n  def f(self, x):\n    pass\n'
        'def g(a, b=1):\n  pass\n')
    checks = dict(
        ast_class_extract=[n.name for n in tree.body
                           if isinstance(n, ast.ClassDef)] == ['A'],
        ast_function_extract=[n.name for n in tree.body
                              if isinstance(n, ast.FunctionDef)] == ['g'],
        components_exact_scope=bool(
            len(COMPONENTS) == 6
            and [c[0] for c in COMPONENTS] == [
                'stage_l_letter_runtime', 'stage_w_word_runtime',
                'stage_p_phrase_runtime', 'stage_c_structure_runtime',
                'stage_s_semantic_runtime', 'stage_s_tier4_latest']),
        competencies_exact_scope=bool(
            len(COMPETENCIES) == 6
            and all(c['id'].startswith(('L_', 'W_', 'P_', 'C_', 'S_'))
                    for c in COMPETENCIES)),
        reuse_gaps_declared=len(REUSE_GAPS) >= 6)
    return dict(checks=checks, all_ok=all(checks.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-170-AUDIT/runs')
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(
        version=VERSION, title=TITLE,
        deliverable='Native Educational Interface Inventory',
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
            raise RuntimeError(f'frozen L/W/P/C/S checks failed: '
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
            scope=('latest L/W/P/C/S interfaces only; static AST; no module '
                   'imports; no raw third-party text'),
            components=inventory))
        _write(out / 'REUSE_MATRIX.json', dict(
            version=VERSION, competencies=COMPETENCIES, gaps=REUSE_GAPS))

        gates = dict(
            selfcheck=bool(sc['all_ok']),
            artifacts_present=True,
            frozen_L_W_P_C_S_statuses_verified=bool(
                all(chain['checks'].values())),
            recorded_parent_hashes_ok=bool(
                chain['checks']['recorded_parent_hashes_ok']),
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
            scope=('only latest implemented L/W/P/C/S versions: Stage-L '
                   'letter_runtime, Stage-W word_runtime, Stage-P '
                   'phrase_runtime, Stage-C structure_runtime, Stage-S '
                   'semantic_runtime, latest Tier-4 semantic lexicon runtime'),
            educational_interface_matrix=(
                EDUCATIONAL_INTERFACE_MATRIX),
            frozen_chain=dict(
                summaries=chain['summaries'], checks=chain['checks'],
                recorded_parent_artifacts_checked=(
                    chain['recorded_parent_artifacts_checked']),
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
            competencies=COMPETENCIES,
            reuse_gaps=REUSE_GAPS,
            verdict=dict(
                latest_lineage='L -> W -> P -> C -> S -> Tier-4 semantic lexicon',
                reusable_core=(
                    'learned letter/word/phrase/structure/semantic concept '
                    'stack with journals, conflict/retraction fail-closed, '
                    'repair and cold reload'),
                principal_gap=(
                    'English curriculum/acquisition of synonyms, paradigms, '
                    'phrases/constructions and semantic groundings; the stack '
                    'takes public taught forms/token lists/structure nodes and '
                    'does not contain a raw-English parser'),
                recommended_next=(
                    'owner-approved new version feeding the English '
                    'curriculum through W/P/C/S interfaces, preserving all '
                    'legacy journals and adding multi-sense/morphology only '
                    'as explicit new versioned extensions; sealed evaluation '
                    'separate')),
            gates=gates,
            seconds=round(time.monotonic() - started, 3))
        _write(out / 'summary.json', result)

        educational_lines = [
            f'# {TITLE}', '',
            f'**Status:** {result["status"]} · `capability_result='
            'INVENTORY_ONLY` · `provenance_status='
            f'{result["provenance_status"]}` · `promotion=NONE`', '',
            'Read-only static inventory of the **latest L/W/P/C/S native '
            'educational interfaces** in TRIL-Nexus. Scope excludes parser, '
            'HRL discovery, external curriculum, Transformer and non-L/W/P/C/S '
            'components, per owner clarification. No project module was '
            'imported or executed; no training/inference/network/file edits.', '',
            '## Educational interface matrix', '']
        for entry in EDUCATIONAL_INTERFACE_MATRIX:
            educational_lines += [
                f"### {entry['stage']} — `{entry['runtime']}`", '',
                f"- **Classes:** `{entry['classes']}`",
                f"- **Teaching interface:** {entry['teach']}",
                f"- **Query/verification interface:** {entry['query']}",
                f"- **Evidence/safety contract:** {entry['evidence_and_safety']}",
                f"- **Educational role:** {entry['educational_role']}", '']
        educational_lines += ['## Static interface inventory (AST)', '']
        for item in inventory:
            iface = item.get('interface') or {}
            educational_lines.append(
                f"### `{item['id']}` — `{item['relative']}`")
            educational_lines.append('')
            educational_lines.append(f"- present `{item['present']}`, parsed "
                                     f"`{item.get('parsed')}`; sha256 "
                                     f"`{iface.get('sha256')}`; lines "
                                     f"`{iface.get('lines')}`")
            for cls in iface.get('classes') or []:
                educational_lines.append(
                    f"- class `{cls['name']}`: public methods "
                    f"`{cls['public_methods']}`")
            if iface.get('public_function_names'):
                educational_lines.append(
                    f"- top-level functions: `{iface['public_function_names']}`")
            educational_lines.append('')
        educational_lines += [
            '## Reusable competencies for the English curriculum', '']
        for comp in COMPETENCIES:
            educational_lines.append(
                f"- **{comp['id']} — {comp['name']}**: reuse for "
                f"{comp['reusable_for']}; caveats: {comp['caveats']}")
        educational_lines += ['', '## Reuse gaps / constraints', '']
        educational_lines += [f'- {gap}' for gap in REUSE_GAPS]
        educational_lines += ['', '## Verdict', '',
                              f"- latest lineage: {result['verdict']['latest_lineage']}",
                              f"- reusable core: {result['verdict']['reusable_core']}",
                              f"- principal gap: {result['verdict']['principal_gap']}",
                              f"- recommended next: {result['verdict']['recommended_next']}",
                              '', '## Checks', '']
        educational_lines += [f'- {key}: `{value}`'
                              for key, value in gates.items()]
        educational_lines += ['', '## Limits', '',
                              '- Static read-only inventory only; interfaces '
                              'collected via AST, not executed; no R170 '
                              'implementation, training, inference, network or '
                              'raw corpus text; owner approval required before '
                              'implementation; promotion NONE.']
        (out / 'NATIVE_EDUCATIONAL_INTERFACE_INVENTORY.md').write_text(
            '\n'.join(educational_lines) + '\n', encoding='utf-8',
            newline='\n')

        lines = [
            f'# {TITLE} — {result["status"]}', '',
            'Production promotion — none. Read-only audit of ONLY the latest '
            'L/W/P/C/S interfaces and reusable competencies; static AST and '
            'frozen-report verification; no parser/HRL/external curriculum '
            'components audited here; no training/inference/network/imports; '
            'promotion NONE.', '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{result['capability_result']}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Frozen L/W/P/C/S chain verified', '',
            f"- summaries `{chain['summaries']}`",
            f"- recorded Tier-4 parent artifacts checked "
            f"`{chain['recorded_parent_artifacts_checked']}` ok "
            f"`{chain['checks']['recorded_parent_hashes_ok']}`", '',
            '## Native Educational Interface Inventory (L/W/P/C/S)', '',
            'See `NATIVE_EDUCATIONAL_INTERFACE_INVENTORY.md` for the full '
            'educational matrix; static interfaces below.', '']
        for item in inventory:
            iface = item.get('interface') or {}
            lines.append(
                f"- `{item['id']}`: present `{item['present']}` parsed "
                f"`{item.get('parsed')}` path `{item['relative']}`; "
                f"classes `{iface.get('public_class_names')}`; top-level "
                f"functions `{iface.get('public_function_names')}`")
            for cls in iface.get('classes') or []:
                if cls.get('public_methods'):
                    lines.append(
                        f"  - `{cls['name']}` public methods: "
                        f"`{cls['public_methods']}`")
        lines += ['', '## Competencies reusable for English curriculum', '']
        for comp in COMPETENCIES:
            lines.append(
                f"- **{comp['id']} — {comp['name']}** ({comp['source']}): "
                f"reuse for {comp['reusable_for']}; interfaces: "
                f"{comp['interface_notes']}; caveats: {comp['caveats']}")
        lines += ['', '## Reuse gaps / constraints inside L/W/P/C/S', '']
        lines += [f'- {gap}' for gap in REUSE_GAPS]
        lines += ['', '## Verdict', '',
                  f"- latest lineage: {result['verdict']['latest_lineage']}",
                  f"- reusable core: {result['verdict']['reusable_core']}",
                  f"- principal gap: {result['verdict']['principal_gap']}",
                  f"- recommended next: {result['verdict']['recommended_next']}",
                  '', '## Checks', '']
        lines += [f'- {key}: `{value}`' for key, value in gates.items()]
        lines += ['', '## Limits', '',
                  '- Static read-only audit only; interfaces collected via '
                  'AST, not executed; no R170 implementation, training, '
                  'inference, network or raw corpus text; owner approval '
                  'required before implementation; promotion NONE.']
        (out / 'REPORT.md').write_text(
            '\n'.join(lines) + '\n', encoding='utf-8', newline='\n')

        matrix = [
            '# Reuse Matrix — latest L/W/P/C/S for English curriculum', '',
            'Read-only NEXUS-170-AUDIT output. Scope: latest implemented '
            'L/W/P/C/S versions only. No parser is assumed; reuse is at '
            'learned form/word/phrase/structure/semantic interfaces.', '']
        for comp in COMPETENCIES:
            matrix += [
                f"## {comp['id']} — {comp['name']}", '',
                f"- **Source:** {comp['source']}",
                f"- **Reuse for:** {comp['reusable_for']}",
                f"- **Interface:** {comp['interface_notes']}",
                f"- **Caveats:** {comp['caveats']}", '']
        matrix += ['## Gaps to respect in a fresh version', '']
        matrix += [f'- {gap}' for gap in REUSE_GAPS]
        matrix += ['', '## Non-negotiable constraints', '',
                   '- No in-place edits; every implementation/fix is a fresh '
                   'version directory.',
                   '- No external LLM/network/external agent at runtime; no '
                   'hardcoded answers/grammar table; parser/semantic layer '
                   'advises, never vetoes HRL/evidence.',
                   '- Preserve frozen L/W/P/C/S observations and legacy '
                   'journals/mappings; sealed evaluation separate; human '
                   'semantic audit pending; promotion NONE.', '']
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
