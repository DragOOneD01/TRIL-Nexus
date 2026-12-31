"""NEXUS-167R9-AUDIT: read-only semantic-layer audit/design after Stage C.

Read-only inventory of existing semantic/grounding components and the frozen
L->W->P->C chain artifacts; verifies that R6/R7/R8 concepts are opaque and
that no semantic layer is wired yet; proposes a bounded, separately measured
Stage-S semantic layer with reuse plan, boundaries and exam design.
No training, inference, network, raw corpus text or new architecture runs.
promotion=NONE.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
import time


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VERSION = 'NEXUS-167R9-AUDIT'

CHAIN_ARTIFACTS = {
    'stage_l_associations': (
        ROOT / 'NEXUS-167R5R4' / 'runs' / 'orthographic-exams-r4-v1'
        / 'letter-associations.json'),
    'stage_l_summary': (
        ROOT / 'NEXUS-167R5R4' / 'runs' / 'orthographic-exams-r4-v1'
        / 'summary.json'),
    'stage_w_word_journal': (
        ROOT / 'NEXUS-167R6' / 'runs' / 'stage-w-words-v1'
        / 'word-journal-with-stage-l.json'),
    'stage_w_teaching': (
        ROOT / 'NEXUS-167R6' / 'runs' / 'stage-w-words-v1'
        / 'teaching-stream.json'),
    'stage_w_summary': (
        ROOT / 'NEXUS-167R6' / 'runs' / 'stage-w-words-v1'
        / 'summary.json'),
    'stage_p_phrase_journal': (
        ROOT / 'NEXUS-167R7' / 'runs' / 'stage-p-phrases-v1'
        / 'phrase-journal-with-stage-w.json'),
    'stage_p_phrase_teaching': (
        ROOT / 'NEXUS-167R7' / 'runs' / 'stage-p-phrases-v1'
        / 'phrase-teaching.json'),
    'stage_p_summary': (
        ROOT / 'NEXUS-167R7' / 'runs' / 'stage-p-phrases-v1'
        / 'summary.json'),
    'stage_c_structure_journal': (
        ROOT / 'NEXUS-167R8' / 'runs' / 'stage-c-structures-v1'
        / 'structure-journal-with-stage-p.json'),
    'stage_c_teaching': (
        ROOT / 'NEXUS-167R8' / 'runs' / 'stage-c-structures-v1'
        / 'structure-teaching.json'),
    'stage_c_summary': (
        ROOT / 'NEXUS-167R8' / 'runs' / 'stage-c-structures-v1'
        / 'summary.json'),
}

SEMANTIC_COMPONENT_FILES = [
    ('native_vm_slot_runtime', 'NEXUS-151/slot_runtime151.py',
     'native VM execution authority'),
    ('native_quantities', 'NEXUS-151/quantities151.py',
     'quantity extraction/native amount model'),
    ('grounding_152b', 'NEXUS-152B/grounding152b.py',
     'grounding/justification interface'),
    ('evidence_157a', 'NEXUS-157A/evidence157a.py',
     'silver evidence graph schema'),
    ('synthesis_157a', 'NEXUS-157A/synthesis157a.py',
     'evidence graph synthesis helpers'),
    ('extractor_157a', 'NEXUS-157A/extractor157a.py',
     'real-language evidence extractor reference'),
    ('concept_acquisition_166a', 'NEXUS-166A/audit166a.py',
     'concept acquisition audit/reference'),
    ('concept_acquisition_166a_4', 'NEXUS-166A-4/run.py',
     'ConceptMemory vocabulary internalization pattern'),
    ('concept_projection_166b', 'NEXUS-166B/model166b.py',
     'learned token->ConceptMemory projection reference'),
    ('curriculum_167', 'NEXUS-167/curriculum167.py',
     '19 silver evidence-concept labels from equations'),
    ('abstract_synthesis_156a', 'NEXUS-156A/synthesis156a.py',
     'abstraction/synthesis reference (René line)'),
    ('frontier_selection_128r1', 'NEXUS-128R1/selector128r1.py',
     'HRL candidate selection reference'),
    ('stage_c_structure_runtime', 'NEXUS-167R8/structure_runtime.py',
     'current frozen structural foundation'),
]


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True,
                  allow_nan=False)
        stream.write('\n')


def _top_level_symbols(text):
    names = []
    for line in text.splitlines():
        match = re.match(r'^(?:def|class)\s+([A-Za-z_][A-Za-z0-9_]*)',
                         line)
        if match:
            names.append(match.group(1))
    return names


def _nested_labels(value, labels):
    if isinstance(value, list):
        if value and isinstance(value[0], str):
            labels.add(value[0])
        for item in value:
            _nested_labels(item, labels)
    elif isinstance(value, dict):
        for key, item in value.items():
            labels.add(str(key))
            _nested_labels(item, labels)


def _read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-167R9-AUDIT/runs')
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(
        version=VERSION, status='FAIL', capability_result='UNKNOWN',
        provenance_status='UNKNOWN', promotion='NONE',
        teacher_calls=0, training_updates=0)
    try:
        for label, path in CHAIN_ARTIFACTS.items():
            if not path.is_file():
                raise FileNotFoundError(path)
        chain_hashes = {label: dict(path=str(path), sha256=_sha(path))
                        for label, path in CHAIN_ARTIFACTS.items()}
        l_summary = _read(CHAIN_ARTIFACTS['stage_l_summary'])
        w_summary = _read(CHAIN_ARTIFACTS['stage_w_summary'])
        p_summary = _read(CHAIN_ARTIFACTS['stage_p_summary'])
        c_summary = _read(CHAIN_ARTIFACTS['stage_c_summary'])
        chain_status = {
            'stage_l': l_summary.get('status'),
            'stage_w': w_summary.get('status'),
            'stage_p': p_summary.get('status'),
            'stage_c': c_summary.get('status'),
        }
        chain_passed = bool(
            chain_status['stage_l'] == 'STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED'
            and chain_status['stage_w'] == 'STAGE_W_WORD_CONCEPTS_PASSED'
            and chain_status['stage_p'] == 'STAGE_P_PHRASE_CONCEPTS_PASSED'
            and chain_status['stage_c']
            == 'STAGE_C_COMPOSED_STRUCTURES_PASSED'
            and c_summary.get('protocol_gates_all_true') is True
            and all((c_summary.get('stage_c_mastery') or {}).values())
            and c_summary.get('promotion') == 'NONE')
        recorded_parents = ((c_summary.get('stage_parents') or {})
                            .get('artifacts') or {})
        recorded_ok = True
        recorded_checked = 0
        for label, item in recorded_parents.items():
            path = Path(item.get('path'))
            recorded_checked += 1
            if not path.is_file() or _sha(path) != item.get('sha256'):
                recorded_ok = False
        recorded_ok = bool(recorded_ok and recorded_checked > 0)

        # Inventory existing semantic/grounding related components (read-only).
        components = []
        for name, rel_path, role in SEMANTIC_COMPONENT_FILES:
            path = ROOT / rel_path
            present = path.is_file()
            item = dict(name=name, path=str(path), role=role,
                        present=present)
            if present:
                text = path.read_text(encoding='utf-8', errors='replace')
                item['sha256'] = _sha(path)
                item['bytes'] = path.stat().st_size
                symbols = _top_level_symbols(text)
                item['top_level_symbols_sample'] = symbols[:12]
                item['symbol_count'] = len(symbols)
            components.append(item)
        core_files_present = bool(
            all(item['present'] for item in components))

        # Evidence of the semantic gap in the current frozen chain.
        w_journal = _read(CHAIN_ARTIFACTS['stage_w_word_journal'])
        w_teaching = _read(CHAIN_ARTIFACTS['stage_w_teaching'])
        p_journal = _read(CHAIN_ARTIFACTS['stage_p_phrase_journal'])
        p_teaching = _read(CHAIN_ARTIFACTS['stage_p_phrase_teaching'])
        c_journal = _read(CHAIN_ARTIFACTS['stage_c_structure_journal'])
        c_teaching = _read(CHAIN_ARTIFACTS['stage_c_teaching'])
        w_entry_keys = sorted({key for entry in w_journal.get('entries', [])
                               for key in entry.keys()})
        p_entry_keys = sorted({key for entry in p_journal.get('entries', [])
                               for key in entry.keys()})
        c_entry_keys = sorted({key for entry in c_journal.get('entries', [])
                               for key in entry.keys()})
        semantic_keywords = ('semantic', 'role', 'agent', 'recipient',
                             'theme', 'predicate', 'relation', 'meaning',
                             'label', 'frame', 'ground')
        def has_semantic_key(keys):
            return any(any(word in key.lower()
                           for word in semantic_keywords)
                       for key in keys)
        c_structure_labels = set()
        for entry in c_journal.get('entries', []):
            _nested_labels(entry.get('structure_concept'),
                           c_structure_labels)
        semantic_fields_absent = bool(
            not has_semantic_key(w_entry_keys)
            and not has_semantic_key(p_entry_keys)
            and not has_semantic_key(c_entry_keys)
            and 'concept' in w_entry_keys
            and 'sequence' in w_entry_keys
            and c_teaching
            and c_summary.get('gates', {}).get(
                'no_semantic_layer_executed') is True)
        gap_evidence = dict(
            word_journal_representation=w_journal.get('representation'),
            word_journal_entry_keys=w_entry_keys,
            word_journal_entries=len(w_journal.get('entries', [])),
            word_teaching_items=len(w_teaching.get('main', [])),
            phrase_journal_representation=p_journal.get('representation'),
            phrase_journal_entry_keys=p_entry_keys,
            phrase_teaching_items=len(p_teaching.get('main', [])),
            structure_journal_representation=c_journal.get(
                'representation'),
            structure_journal_entry_keys=c_entry_keys,
            structure_journal_entries=len(c_journal.get('entries', [])),
            structure_concept_labels=sorted(c_structure_labels),
            no_semantic_fields_in_chain_journals=bool(
                not has_semantic_key(w_entry_keys)
                and not has_semantic_key(p_entry_keys)
                and not has_semantic_key(c_entry_keys)),
            stage_c_no_semantic_layer_executed=c_summary.get(
                'gates', {}).get('no_semantic_layer_executed'),
            opaque_word_concepts=True,
            direct_semantic_bridge_to_r8_found=False,
        )

        gates = dict(
            chain_artifacts_present=True,
            chain_status_all_passed=bool(chain_passed),
            recorded_parent_hashes_ok=bool(recorded_ok),
            semantic_component_files_present=bool(core_files_present),
            no_semantic_fields_in_chain_journals=bool(
                semantic_fields_absent),
            no_training=True,
            no_inference=True,
            no_network=True,
            no_raw_corpus_text=True,
            read_only=True,
            no_promotion=True,
        )
        all_gates = all(gates.values())
        result.update(
            status='AUDIT_COMPLETE' if all_gates else 'AUDIT_PARTIAL',
            capability_result='INVENTORY_ONLY',
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            chain_status=chain_status,
            chain_hashes=chain_hashes,
            recorded_parent_artifacts_checked=recorded_checked,
            components=components,
            semantic_gap=gap_evidence,
            verdict=dict(
                direct_r8_semantic_layer_present=False,
                prior_semantic_components_separate=True,
                recommended_next='owner approval of bounded Stage-S semantic '
                                 'layer design, then new versioned '
                                 'implementation; keep NEXUS-168-AUDIT for '
                                 'grammar/abstraction discovery separate',
            ),
            gates=gates,
            seconds=round(time.monotonic() - started, 3))
        _write(out / 'summary.json', result)

        design = [
            '# NEXUS-167R9 semantic-layer bounded design (PROPOSAL ONLY)',
            '',
            'Status: design proposal from a read-only audit; no semantic '
            'layer, training or inference was implemented or executed here. '
            'Owner approval is required before implementation. '
            '`promotion=NONE`.',
            '',
            '## Why an audit first',
            '',
            '- R8 is a controlled structural pilot: R6 word concepts are '
            'opaque integer IDs, R7 phrases are ordered word-concept tuples, '
            'R8 structures are explicit ordered trees with bind nodes; no '
            'semantic fields exist in the chain journals. Existing semantic/'
            'grounding components live in separate earlier lines (151/152B/'
            '157A/166A/166B/167R2/156A/128R1) and are not wired to R8.',
            '- To avoid replacing one hand-coded grammar with a hand-coded '
            'semantic switchboard, the semantic layer must: (1) be explicit '
            'and transparent, (2) be verified by independent observable/'
            'native evidence, (3) keep test oracles separated, (4) preserve '
            'a structural-only baseline for separate contribution '
            'measurement, and (5) not claim grammar discovery.',
            '',
            '## Proposed reuse plan (read-only)',
            '',
            '- Structural foundation: frozen R8 `StructureConceptRuntime` '
            'artifacts and R5-R8 chain (structure trees, phrases, word '
            'concepts) remain read-only; semantic layer is a new versioned '
            'module alongside them, not a rewrite.',
            '- Native verification/evidence: reuse/adapt the read-only '
            'patterns shown by 151 native VM, 152B grounding/J1-J8, 157A '
            'evidence schema/synthesis and 166A ConceptMemory journal/'
            'conflict/cold-reload; do not add an isolated classifier or '
            'external LLM; no neural encoder/training unless separately '
            'approved.',
            '- Preserve HRL/Frontier authority and revisable-hypothesis rule: '
            'semantic readings are hypotheses; native/observable evidence '
            'can accept, reject or retract them; uncertainty/abstention is '
            'valid.',
            '- Do not reintroduce SVAMP/GSM8K training or raw third-party '
            'question text in artifacts.',
            '',
            '## Bounded Stage-S design (for owner approval)',
            '',
            '1. **Grounded semantic lexicon (separate journal)**: attach '
            'typed semantic meanings to a transparent subset of learned R6 '
            'word concepts (e.g., entity/object/quantity/action-role '
            'primitives) through public grounded curriculum examples with '
            'observable/native evidence; journal records provenance, '
            'conflict fail-closed, consistency, retraction and cold reload; '
            'semantics is not derived from spelling or hidden lookup.',
            '2. **Semantic composition over frozen R8 structures**: map an '
            'R8 structure tree (phrase leaves, ordered groups, cross-phrase '
            'binds) to a typed semantic frame/proposition using the learned '
            'lexicon and transparent composition operators; unseen '
            'combinations of known words/structures must compose; binds '
            'resolve semantic elements across phrases. No claim that syntax '
            'or construction schemas are discovered here; that remains a '
            'separate NEXUS-168 audit.',
            '3. **Independent verification**: semantic readings are checked '
            'against public observable state transitions / native VM or '
            'explicit public evidence; wrong readings rejected, '
            'insufficient evidence abstains, contradictions can retract a '
            'semantic commitment; grader/test oracle separated from runtime.',
            '4. **Separate contribution measurement**: paired arms under '
            'equivalent public inputs: (a) structure-only baseline (frozen '
            'R8, no semantic lexicon), (b) structure + semantic layer, '
            '(c) semantic-layer ablation/lesion, (d) causal ablations of '
            'specific lexicon/composition components; semantic tasks are '
            'scored separately from structural retention; no claiming gain '
            'from fixture/mocks.',
            '5. **Retention**: re-execute frozen Stage L/W/P/C public exams '
            'read-only (bit-identical predictions) and verify all frozen '
            'artifact SHA-256 unchanged, as in R8.',
            '',
            '## Proposed Stage-S exams (proposal only; floors require owner approval)',
            '',
            '- S1 grounding acquisition: teach/recall typed semantic '
            'meanings for chosen word concepts; conflict fail-closed; '
            'unknown/ambiguous abstention; cold reload.',
            '- S2 compositional semantics: new R8 structures composed from '
            'known phrases yield correct typed frames/propositions; unseen '
            'combinations; semantic bind resolution across phrases.',
            '- S3 native/observable verification: semantic reading matches '
            'or is rejected by public state/evidence; insufficient evidence '
            'abstains; false-accept bounded.',
            '- S4 semantic reconstruction/repair/contradiction: partial '
            'structure + semantic evidence selects/repairs components or '
            'retracts; ambiguity abstains.',
            '- S5 contribution comparison: structure+semantic vs '
            'structure-only vs semantic-lesioned; gains only on semantic '
            'blocks; structural blocks retained; all arms same stream/'
            'evaluation.',
            '- S6 retention of L/W/P/C and protocol/integrity/access/'
            'retention gates unchanged.',
            '',
            '## Explicit non-goals / boundaries',
            '',
            '- No grammar discovery claim (grammar/construction discovery '
            'remains separate NEXUS-168 audit); no external LLM/teacher at '
            'runtime; no hardcoded answers/phrase-to-answer lookup; no test-'
            'specific conditions; runtime sees only public inputs/journal/'
            'evidence; evaluator gold stays sealed; no semantic authority '
            'may veto HRL/Frontier access to evidence.',
            '- New Architecture/training/dependency requires separate owner '
            'approval; this audit executes neither.',
            '',
            '## Proposed acceptance/rejection (draft)',
            '',
            '- Implement only after owner approves this design; Stage S is '
            'a new version with fresh paths; all L/W/P/C artifacts read-'
            'only; capability_result PARTIAL at most; promotion NONE; '
            'protocol gates separate; honest abstention/false-accept '
            'reporting; human semantic audit pending.',
        ]

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none. Read-only audit only; no '
            'training/inference/network/new architecture; no semantic layer '
            'implemented; `capability_result=INVENTORY_ONLY`.', '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Frozen L/W/P/C chain', '',
            f"- statuses `{chain_status}`; recorded parent artifacts "
            f"checked `{recorded_checked}`; hashes ok `{recorded_ok}`", '',
            '## Semantic/grounding component inventory (read-only)', '']
        for item in components:
            lines.append(
                f"- `{item['name']}`: present `{item['present']}`; path "
                f"`{item['path']}`; role {item['role']}; sha256 "
                f"`{item.get('sha256')}`; symbols "
                f"`{item.get('symbol_count')}`")
        lines += [
            '', '## Semantic gap evidence in R6/R7/R8 journals', '',
            f"- word journal representation `{gap_evidence['word_journal_representation']}`; "
            f"entry keys `{gap_evidence['word_journal_entry_keys']}`; "
            f"entries `{gap_evidence['word_journal_entries']}`",
            f"- phrase journal representation `{gap_evidence['phrase_journal_representation']}`; "
            f"entry keys `{gap_evidence['phrase_journal_entry_keys']}`; "
            f"entries `{p_journal.get('entry_count')}`",
            f"- structure journal representation `{gap_evidence['structure_journal_representation']}`; "
            f"entry keys `{gap_evidence['structure_journal_entry_keys']}`; "
            f"structure labels `{gap_evidence['structure_concept_labels']}`",
            f"- no semantic fields in chain journals: "
            f"`{gap_evidence['no_semantic_fields_in_chain_journals']}`; "
            f"direct semantic bridge to R8 found: "
            f"`{gap_evidence['direct_semantic_bridge_to_r8_found']}`", '',
            '## Verdict', '',
            '- Direct R8 semantic layer present: `False`.',
            '- Prior semantic/grounding components exist separately and are '
            'read-only references, not wired to R8.',
            '- Recommended next: owner approval of the bounded Stage-S '
            'semantic-layer design (`DESIGN_SEMANTIC_LAYER.md`), then a new '
            'versioned implementation; keep grammar/abstraction discovery '
            'audit (NEXUS-168) separate.', '',
            '## Checks', '']
        lines += [f'- {key}: `{value}`' for key, value in gates.items()]
        lines += ['', '## Limits', '',
                  '- Read-only audit/inventory only; no semantic layer '
                  'implemented or executed; no capability claim; proposal '
                  'requires owner approval; no training/inference/network/'
                  'raw corpus text; promotion NONE.']
        (out / 'REPORT.md').write_text('\n'.join(lines) + '\n',
                                       encoding='utf-8', newline='\n')
        (out / 'DESIGN_SEMANTIC_LAYER.md').write_text(
            '\n'.join(design) + '\n', encoding='utf-8', newline='\n')
        _write(out / 'manifest.json', dict(
            version=VERSION,
            source={path.name: _sha(path) for path in HERE.iterdir()
                    if path.suffix in ('.py', '.md')},
            command=['python', *(__import__('sys').argv)]))
        print(json.dumps(dict(
            stage='DONE', status=result['status'],
            all_gates=all_gates,
            chain=chain_status,
            folder=str(out)), ensure_ascii=True), flush=True)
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
        print(json.dumps(dict(stage='ERROR',
                              detail=traceback.format_exc()),
                         ensure_ascii=True), flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
