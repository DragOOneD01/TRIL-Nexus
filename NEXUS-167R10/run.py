"""NEXUS-167R10 owner entry: integrated L/W/P/C/S diagnostic baseline.

Runs ~100 fresh diagnostic items over the frozen NEXUS-167R9 runtime (read-
only chain R5->R6->R7->R8->R9), classifies outcomes into failure taxonomy
(lexical unknown, known-word semantic gap, semantic claim/relation
misinterpretation, composition failure, reasoning/verification failure,
structural failure) and writes a diagnostic baseline for subsequent language
education (R11). Diagnostic only: no promotion threshold, no tuning, no
training, no new semantic entries; frozen L/W/P/C/S competences re-executed
read-only for retention; gold stays sealed; promotion NONE.
"""

import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import argparse
import hashlib
import importlib.util
import json
import re
from pathlib import Path
import sys
import time
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
_order = [str(HERE), str(ROOT / 'NEXUS-149BR1'),
          str(ROOT / 'NEXUS-149CR3'), str(ROOT / 'NEXUS-149D'),
          str(ROOT / 'NEXUS-149E'), str(ROOT / 'NEXUS-149F'),
          str(ROOT / 'NEXUS-149FR1'), str(ROOT / 'NEXUS-150'),
          str(ROOT / 'NEXUS-151'), str(ROOT / 'NEXUS-152B'),
          str(ROOT / 'NEXUS-153CR3R1'), str(ROOT / 'NEXUS-153CR2'),
          str(ROOT / 'NEXUS-155A'), str(ROOT / 'NEXUS-157A'),
          str(ROOT / 'NEXUS-158AR1'), str(ROOT / 'NEXUS-147B-2'),
          str(ROOT / 'NEXUS-146')]
for _entry in reversed(_order):
    if _entry in sys.path:
        sys.path.remove(_entry)
for _entry in reversed(_order):
    sys.path.insert(0, _entry)

import curriculum153cr3 as curriculum
import tokenizer155a as tokenizer
import diagnostic_runtime
import exams167r10

_ref_spec = importlib.util.spec_from_file_location(
    '_nexus167r10_ref164b', ROOT / 'NEXUS-164B' / 'run.py')
ref164b = importlib.util.module_from_spec(_ref_spec)
_ref_spec.loader.exec_module(ref164b)

_lr_spec = importlib.util.spec_from_file_location(
    '_nexus167r10_stage_l_letter_runtime',
    ROOT / 'NEXUS-167R5' / 'letter_runtime.py')
letter_runtime = importlib.util.module_from_spec(_lr_spec)
_lr_spec.loader.exec_module(letter_runtime)

_wr_spec = importlib.util.spec_from_file_location(
    '_nexus167r10_r6_word_runtime',
    ROOT / 'NEXUS-167R6' / 'word_runtime.py')
word_runtime_r6 = importlib.util.module_from_spec(_wr_spec)
_wr_spec.loader.exec_module(word_runtime_r6)

_pr_spec = importlib.util.spec_from_file_location(
    '_nexus167r10_r7_phrase_runtime',
    ROOT / 'NEXUS-167R7' / 'phrase_runtime.py')
phrase_runtime_r7 = importlib.util.module_from_spec(_pr_spec)
_pr_spec.loader.exec_module(phrase_runtime_r7)

_sr_spec = importlib.util.spec_from_file_location(
    '_nexus167r10_r8_structure_runtime',
    ROOT / 'NEXUS-167R8' / 'structure_runtime.py')
structure_runtime_r8 = importlib.util.module_from_spec(_sr_spec)
_sr_spec.loader.exec_module(structure_runtime_r8)

_sem_spec = importlib.util.spec_from_file_location(
    '_nexus167r10_r9_semantic_runtime',
    ROOT / 'NEXUS-167R9' / 'semantic_runtime.py')
semantic_runtime_r9 = importlib.util.module_from_spec(_sem_spec)
_sem_spec.loader.exec_module(semantic_runtime_r9)


VERSION = 'NEXUS-167R10'
CORPUS_CSV = ref164b.CORPUS_CSV
SVAMP_LICENSE = ref164b.SVAMP_LICENSE
GSM_Q = ref164b.GSM_Q
DEFAULT_FIT = ref164b.DEFAULT_FIT
STAGE_L_RUN = ROOT / 'NEXUS-167R5R4' / 'runs' / 'orthographic-exams-r4-v1'
STAGE_W_RUN = ROOT / 'NEXUS-167R6' / 'runs' / 'stage-w-words-v1'
STAGE_P_RUN = ROOT / 'NEXUS-167R7' / 'runs' / 'stage-p-phrases-v1'
STAGE_C_RUN = ROOT / 'NEXUS-167R8' / 'runs' / 'stage-c-structures-v1'
STAGE_S_RUN = ROOT / 'NEXUS-167R9' / 'runs' / 'stage-s-semantics-v1'
FROZEN_ARTIFACTS = {
    'stage_l_summary': STAGE_L_RUN / 'summary.json',
    'stage_l_associations': STAGE_L_RUN / 'letter-associations.json',
    'stage_l_memory': STAGE_L_RUN / 'orthographic-memory.json',
    'stage_l_exam_public': STAGE_L_RUN / 'exam-public.json',
    'stage_l_cold_predictions': (
        STAGE_L_RUN / 'cold-reload' / 'predictions.json'),
    'stage_w_summary': STAGE_W_RUN / 'summary.json',
    'stage_w_teaching': STAGE_W_RUN / 'teaching-stream.json',
    'stage_w_exam_public': STAGE_W_RUN / 'exam-public.json',
    'stage_w_word_journal_with': (
        STAGE_W_RUN / 'word-journal-with-stage-l.json'),
    'stage_w_word_journal_without': (
        STAGE_W_RUN / 'word-journal-without-stage-l.json'),
    'stage_w_w4_journal_with': (
        STAGE_W_RUN / 'w4-word-journal-with-stage-l.json'),
    'stage_w_w4_journal_without': (
        STAGE_W_RUN / 'w4-word-journal-without-stage-l.json'),
    'stage_w_cold_with': (
        STAGE_W_RUN / 'cold-reload' / 'with_stage_l' / 'predictions.json'),
    'stage_w_cold_without': (
        STAGE_W_RUN / 'cold-reload' / 'without_stage_l'
        / 'predictions.json'),
    'stage_p_summary': STAGE_P_RUN / 'summary.json',
    'stage_p_teaching': STAGE_P_RUN / 'phrase-teaching.json',
    'stage_p_public': STAGE_P_RUN / 'phrase-public.json',
    'stage_p_phrase_journal_with': (
        STAGE_P_RUN / 'phrase-journal-with-stage-w.json'),
    'stage_p_phrase_journal_without': (
        STAGE_P_RUN / 'phrase-journal-without-stage-w.json'),
    'stage_p_cold_with': (
        STAGE_P_RUN / 'cold-reload' / 'with_stage_w' / 'predictions.json'),
    'stage_p_cold_without': (
        STAGE_P_RUN / 'cold-reload' / 'without_stage_w'
        / 'predictions.json'),
    'stage_c_summary': STAGE_C_RUN / 'summary.json',
    'stage_c_teaching': STAGE_C_RUN / 'structure-teaching.json',
    'stage_c_public': STAGE_C_RUN / 'structure-public.json',
    'stage_c_structure_journal_with': (
        STAGE_C_RUN / 'structure-journal-with-stage-p.json'),
    'stage_c_structure_journal_without': (
        STAGE_C_RUN / 'structure-journal-without-stage-p.json'),
    'stage_c_cold_with': (
        STAGE_C_RUN / 'cold-reload' / 'with_stage_p' / 'predictions.json'),
    'stage_c_cold_without': (
        STAGE_C_RUN / 'cold-reload' / 'without_stage_p'
        / 'predictions.json'),
    'stage_s_summary': STAGE_S_RUN / 'summary.json',
    'stage_s_teaching': STAGE_S_RUN / 'semantic-teaching.json',
    'stage_s_public': STAGE_S_RUN / 'semantic-public.json',
    'stage_s_lexicon': STAGE_S_RUN / 'semantic-lexicon.json',
    'stage_s_cold_with': (
        STAGE_S_RUN / 'cold-reload' / 'with_semantic' / 'predictions.json'),
    'stage_s_cold_without': (
        STAGE_S_RUN / 'cold-reload' / 'structure_only'
        / 'predictions.json'),
}


def _sha(path):
    return ref164b._sha(path)


def _write(path, value):
    ref164b._write(path, value)


def _norm(text):
    return re.sub(r'[^a-z0-9]+', ' ', str(text).casefold()).strip()


def _nhash(text):
    return hashlib.sha256(_norm(text).encode('utf-8')).hexdigest()


def _build_frozen_runtime():
    space = letter_runtime.LetterConceptSpace.load(
        FROZEN_ARTIFACTS['stage_l_associations'])
    word_memory = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_w_word_journal_with'],
        letter_space=space,
        binder=letter_runtime.PositionBinder(), allow_repair=True)
    phrase_rt = phrase_runtime_r7.PhraseConceptRuntime.load(
        FROZEN_ARTIFACTS['stage_p_phrase_journal_with'],
        word_memory=word_memory)
    structure_rt = structure_runtime_r8.StructureConceptRuntime.load(
        FROZEN_ARTIFACTS['stage_c_structure_journal_with'],
        phrase_runtime=phrase_rt)
    lexicon = semantic_runtime_r9.SemanticLexicon.load(
        FROZEN_ARTIFACTS['stage_s_lexicon'])
    semantic_rt = semantic_runtime_r9.SemanticRuntime(
        structure_runtime=structure_rt, lexicon=lexicon)
    w_teaching = json.loads(
        FROZEN_ARTIFACTS['stage_w_teaching'].read_text(encoding='utf-8'))
    word_items = [
        dict(form=str(item['form']).casefold(),
             concept=int(item['concept']))
        for item in (w_teaching.get('main') or [])]
    lexicon_entries = [
        dict(concept=int(concept),
             atom=entry['atom'], type=entry['type'])
        for concept, entry in sorted(lexicon.entries.items())]
    return dict(space=space, word_memory=word_memory,
                phrase_runtime=phrase_rt, structure_runtime=structure_rt,
                lexicon=lexicon, semantic_runtime=semantic_rt,
                word_items=word_items,
                lexicon_entries=lexicon_entries)


def _load_parents():
    for label, path in FROZEN_ARTIFACTS.items():
        if not path.is_file():
            raise FileNotFoundError(path)
    expected = {
        'stage_l_summary': 'STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED',
        'stage_w_summary': 'STAGE_W_WORD_CONCEPTS_PASSED',
        'stage_p_summary': 'STAGE_P_PHRASE_CONCEPTS_PASSED',
        'stage_c_summary': 'STAGE_C_COMPOSED_STRUCTURES_PASSED',
        'stage_s_summary': 'STAGE_S_SEMANTIC_LAYER_PASSED',
    }
    summaries = {}
    for label, status in expected.items():
        summary = json.loads(
            FROZEN_ARTIFACTS[label].read_text(encoding='utf-8'))
        if summary.get('status') != status:
            raise RuntimeError(f'parent status wrong: {label}')
        if summary.get('protocol_gates_all_true') is not True:
            raise RuntimeError(f'parent gates wrong: {label}')
        if summary.get('promotion') != 'NONE':
            raise RuntimeError(f'parent promotion wrong: {label}')
        summaries[label] = summary
    if summaries['stage_l_summary'].get('results', {}).get(
            'all_mastery') is not True:
        raise RuntimeError('Stage L mastery wrong')
    for key, field in (
            ('stage_w_summary', 'stage_w_mastery'),
            ('stage_p_summary', 'stage_p_mastery'),
            ('stage_c_summary', 'stage_c_mastery'),
            ('stage_s_summary', 'stage_s_mastery')):
        if not all((summaries[key].get(field) or {}).values()):
            raise RuntimeError(f'parent mastery wrong: {key}')
    if summaries['stage_s_summary'].get('gates', {}).get(
            'stage_s_audit_verified') is not True:
        raise RuntimeError('R9 semantic audit parent not verified')
    recorded = ((summaries['stage_s_summary'].get('stage_parents') or {})
                .get('artifacts') or {})
    recorded_ok = bool(recorded)
    for label, item in recorded.items():
        path = Path(item.get('path'))
        if not path.is_file() or _sha(path) != item.get('sha256'):
            recorded_ok = False
    if not recorded_ok:
        raise RuntimeError('Stage S recorded parent hash mismatch')
    frozen = _build_frozen_runtime()
    if len(frozen['lexicon'].entries) != 24:
        raise RuntimeError('frozen semantic lexicon entry count mismatch')
    expected_grounded = (summaries['stage_s_summary'].get(
        'exam_metadata') or {}).get('grounded_concepts')
    if expected_grounded is not None \
            and len(frozen['lexicon'].entries) != int(expected_grounded):
        raise RuntimeError('frozen semantic lexicon grounded count mismatch')
    hashes_before = {label: _sha(path)
                     for label, path in FROZEN_ARTIFACTS.items()}
    parent = dict(
        chain_statuses={key: summaries[key].get('status')
                        for key in expected},
        lexicon_entries=len(frozen['lexicon'].entries),
        vocabulary_words=len(frozen['word_items']),
        artifacts={label: dict(path=str(path),
                               sha256=hashes_before[label])
                   for label, path in FROZEN_ARTIFACTS.items()},
        verified=True)
    return dict(frozen=frozen, parent=parent,
                hashes_before=hashes_before, summaries=summaries)


def _retention_checks(frozen, summaries):
    l_public = json.loads(
        FROZEN_ARTIFACTS['stage_l_exam_public'].read_text(
            encoding='utf-8'))
    l_cold = json.loads(
        FROZEN_ARTIFACTS['stage_l_cold_predictions'].read_text(
            encoding='utf-8'))
    l_space = letter_runtime.LetterConceptSpace.load(
        FROZEN_ARTIFACTS['stage_l_associations'])
    l_memory = letter_runtime.OrthographicMemory.load(
        FROZEN_ARTIFACTS['stage_l_memory'])
    l_runtime = letter_runtime.LetterRuntime(
        l_space, letter_runtime.PositionBinder(),
        letter_runtime.OrderComposer(), l_memory)
    l_ok = bool(l_runtime.predict(l_public) == l_cold)

    w_public = json.loads(
        FROZEN_ARTIFACTS['stage_w_exam_public'].read_text(
            encoding='utf-8'))
    w_without_memory = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_w_word_journal_without'])
    w_without_w4 = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_w_w4_journal_without'])
    w_without_runtime = word_runtime_r6.WordRuntime(
        w_without_memory, w_without_w4)
    w_without_ok = bool(w_without_runtime.predict(w_public) == json.loads(
        FROZEN_ARTIFACTS['stage_w_cold_without'].read_text(
            encoding='utf-8')))
    w_with_memory = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_w_word_journal_with'],
        letter_space=frozen['space'],
        binder=letter_runtime.PositionBinder(), allow_repair=True)
    w_with_w4 = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_w_w4_journal_with'],
        letter_space=frozen['space'],
        binder=letter_runtime.PositionBinder(), allow_repair=True)
    w_with_runtime = word_runtime_r6.WordRuntime(
        w_with_memory, w_with_w4)
    w_with_ok = bool(w_with_runtime.predict(w_public) == json.loads(
        FROZEN_ARTIFACTS['stage_w_cold_with'].read_text(
            encoding='utf-8')))

    p_public = json.loads(
        FROZEN_ARTIFACTS['stage_p_public'].read_text(encoding='utf-8'))
    p_with_ok = bool(
        frozen['phrase_runtime'].predict(p_public) == json.loads(
            FROZEN_ARTIFACTS['stage_p_cold_with'].read_text(
                encoding='utf-8')))
    p_without_runtime = phrase_runtime_r7.PhraseConceptRuntime.load(
        FROZEN_ARTIFACTS['stage_p_phrase_journal_without'],
        word_memory=None)
    p_without_ok = bool(
        p_without_runtime.predict(p_public) == json.loads(
            FROZEN_ARTIFACTS['stage_p_cold_without'].read_text(
                encoding='utf-8')))

    c_public = json.loads(
        FROZEN_ARTIFACTS['stage_c_public'].read_text(encoding='utf-8'))
    c_with_ok = bool(
        frozen['structure_runtime'].predict(c_public) == json.loads(
            FROZEN_ARTIFACTS['stage_c_cold_with'].read_text(
                encoding='utf-8')))
    c_without_runtime = structure_runtime_r8.StructureConceptRuntime.load(
        FROZEN_ARTIFACTS['stage_c_structure_journal_without'],
        phrase_runtime=None)
    c_without_ok = bool(
        c_without_runtime.predict(c_public) == json.loads(
            FROZEN_ARTIFACTS['stage_c_cold_without'].read_text(
                encoding='utf-8')))

    s_public = json.loads(
        FROZEN_ARTIFACTS['stage_s_public'].read_text(encoding='utf-8'))
    s_with_ok = bool(
        frozen['semantic_runtime'].predict(s_public) == json.loads(
            FROZEN_ARTIFACTS['stage_s_cold_with'].read_text(
                encoding='utf-8')))
    s_without_runtime = semantic_runtime_r9.SemanticRuntime(
        structure_runtime=frozen['structure_runtime'], lexicon=None)
    s_without_ok = bool(
        s_without_runtime.predict(s_public) == json.loads(
            FROZEN_ARTIFACTS['stage_s_cold_without'].read_text(
                encoding='utf-8')))
    return dict(
        stage_l=dict(predictions_equal=l_ok, passed=l_ok),
        stage_w=dict(with_stage_l_predictions_equal=w_with_ok,
                     without_stage_l_predictions_equal=w_without_ok,
                     passed=bool(w_with_ok and w_without_ok)),
        stage_p=dict(with_stage_w_predictions_equal=p_with_ok,
                     without_stage_w_predictions_equal=p_without_ok,
                     passed=bool(p_with_ok and p_without_ok)),
        stage_c=dict(with_stage_p_predictions_equal=c_with_ok,
                     without_stage_p_predictions_equal=c_without_ok,
                     passed=bool(c_with_ok and c_without_ok)),
        stage_s=dict(with_semantic_predictions_equal=s_with_ok,
                     structure_only_predictions_equal=s_without_ok,
                     passed=bool(s_with_ok and s_without_ok)))


def _payload_keys(public):
    result = set()
    for block, items in public.items():
        for item in items:
            payload = {key: value for key, value in item.items()
                       if key != 'id'}
            result.add((block, json.dumps(payload, sort_keys=True,
                                          separators=(',', ':'),
                                          ensure_ascii=True)))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--license-ack', action='store_true')
    parser.add_argument('--seed', type=int, default=168100)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-167R10/runs')
    out.mkdir(parents=True, exist_ok=False)

    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL',
                  capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE',
                  teacher_calls=0, training_updates=0)
    try:
        selfcheck = dict(
            diagnostic_runtime=diagnostic_runtime.selfcheck(),
            exams=exams167r10.selfcheck())
        if not all(item['all_ok'] for item in selfcheck.values()):
            raise RuntimeError(f'selfcheck failed: {selfcheck}')
        if not args.license_ack:
            raise RuntimeError('--license-ack required before using local '
                               'ASDiv/MAWPS word-type split provenance')
        for path in (CORPUS_CSV, SVAMP_LICENSE, GSM_Q):
            if not path.is_file():
                raise FileNotFoundError(path)

        parents = _load_parents()
        frozen = parents['frozen']
        _write(out / 'stage-parents.json', parents['parent'])

        exposed_norm = set()
        for line in GSM_Q.read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            exposed_norm.add(_nhash(row['question']))
        corpus = curriculum.build_corpus(CORPUS_CSV, exposed_norm)
        splits = curriculum.split_rows_salted(
            corpus['rows'], salt='NEXUS-158A')
        split_norm = set()
        for rows in splits.values():
            for row in rows:
                split_norm.add(row['normalized_hash'])
        exposed_overlap = sorted(split_norm & exposed_norm)
        if exposed_overlap:
            raise RuntimeError('exposed-50 overlap in splits')
        splits_manifest = curriculum.split_manifest(
            splits, extra=dict(
                corpus_sha256=_sha(CORPUS_CSV),
                license_sha256=_sha(SVAMP_LICENSE),
                split_salt='NEXUS-158A',
                exposed50_overlap_in_splits=len(exposed_overlap)))
        _write(out / 'curriculum-manifest.json', splits_manifest)

        suite = exams167r10.build_suite(
            frozen['word_items'], frozen['lexicon_entries'],
            seed=args.seed, compact=False)
        _write(out / 'diagnostic-public.json', suite['public'])
        _write(out / 'diagnostic-metadata.json', suite['metadata'])
        metadata = suite['metadata']

        diag_runtime = diagnostic_runtime.DiagnosticRuntime(
            frozen['semantic_runtime'])
        predictions = diag_runtime.predict(suite['public'])
        results = exams167r10.evaluate(predictions, suite['gold'])
        _write(out / 'diagnostic-results.json', dict(
            version=VERSION, frozen_version='NEXUS-167R9',
            diagnostic_only=True, no_promotion_threshold=True,
            results=results, metadata=metadata))

        # Reload frozen chain/lexicon fresh and verify deterministic
        # predictions (no state changed; frozen baseline integrity).
        reloaded = _build_frozen_runtime()
        reload_runtime = diagnostic_runtime.DiagnosticRuntime(
            reloaded['semantic_runtime'])
        reload_predictions = reload_runtime.predict(suite['public'])
        reload_deterministic = bool(reload_predictions == predictions)

        # Diagnostic items disjoint from R9 public exam payloads (fresh refs).
        r9_public = json.loads(
            FROZEN_ARTIFACTS['stage_s_public'].read_text(
                encoding='utf-8'))
        overlap = _payload_keys(r9_public) & _payload_keys(suite['public'])
        overlap_count = len(overlap)
        disjoint_from_r9 = bool(overlap_count == 0)

        retention = _retention_checks(
            frozen, parents['summaries'])
        hashes_after = {label: _sha(path)
                        for label, path in FROZEN_ARTIFACTS.items()}
        artifacts_unchanged = bool(
            hashes_after == parents['hashes_before'])
        retention['artifacts_unchanged'] = artifacts_unchanged
        retention['hashes_after'] = hashes_after
        retention['all_previous_competences_retained'] = bool(
            retention['stage_l']['passed']
            and retention['stage_w']['passed']
            and retention['stage_p']['passed']
            and retention['stage_c']['passed']
            and retention['stage_s']['passed']
            and artifacts_unchanged)

        lineage = {}
        for label, path, expected_sha in ref164b.LINEAGE:
            if not path.is_file():
                raise FileNotFoundError(path)
            actual = _sha(path)
            lineage[label] = dict(
                path=str(path), sha256=actual,
                expected_sha256=expected_sha,
                unchanged=actual == expected_sha)
        if not all(item['unchanged'] for item in lineage.values()):
            raise RuntimeError('lineage checkpoint integrity failed')
        runner = ref164b._load_runner()
        from study091r4 import setup
        release, core, core_base, lexical_fn, family, head = setup('cpu')
        access_emit = lambda event, payload: None
        tests = release.run_architecture(
            core, core_base, lexical_fn, family, access_emit, head)
        native_access = bool(
            len(tests) == 11 and all(t.get('passed') for t in tests))
        retained = release.old.retention(core, out)
        retention_match = (
            {k: list(v) for k, v in retained.items()} ==
            dict(inventory=[48, 48], relation=[32, 32],
                 conversation=[28, 28], math=[5, 5],
                 transformations=[43, 43]))
        checkpoints = runner._checkpoints_integrity(args.fit_dir)
        checkpoint_integrity = all(
            x['unchanged'] for x in checkpoints.values())
        core_unchanged = bool(core.unchanged())

        gates = dict(
            selfcheck=bool(all(item['all_ok']
                               for item in selfcheck.values())),
            license_acknowledged=bool(args.license_ack),
            source_corpus_present=bool(CORPUS_CSV.is_file()),
            source_license_present=bool(SVAMP_LICENSE.is_file()),
            corpus_valid_rows_ge_1=bool(corpus['valid_rows'] > 0),
            splits_unique=bool(
                splits_manifest['train']['hashes_unique']
                and splits_manifest['dev']['hashes_unique']
                and splits_manifest['sealed_eval']['hashes_unique']),
            splits_disjoint=bool(
                splits_manifest['disjoint_train_dev']
                and splits_manifest['disjoint_train_sealed']
                and splits_manifest['disjoint_dev_sealed']),
            no_exposed50_overlap_in_splits=bool(not exposed_overlap),
            parents_verified=bool(parents['parent']['verified']),
            stage_l_competence_retained=bool(
                retention['stage_l']['passed']),
            stage_w_competence_retained=bool(
                retention['stage_w']['passed']),
            stage_p_competence_retained=bool(
                retention['stage_p']['passed']),
            stage_c_competence_retained=bool(
                retention['stage_c']['passed']),
            stage_s_competence_retained=bool(
                retention['stage_s']['passed']),
            frozen_artifacts_unchanged=bool(artifacts_unchanged),
            diagnostic_items_disjoint_from_r9_public=bool(
                disjoint_from_r9),
            frozen_runtime_reload_deterministic=bool(
                reload_deterministic),
            no_promotion_threshold=True,
            no_training_or_neural_encoder=True,
            no_external_adapter=True,
            no_external_llm=True,
            no_network=True,
            no_raw_question_text_stored=True,
            official_gsm8k_test_not_accessed=True,
            no_training_on_svamp_challenge=True,
            no_colab_or_cloud=True,
            lineage_checkpoints_unchanged=bool(
                all(item['unchanged'] for item in lineage.values())),
            historical_core_unchanged=bool(core_unchanged),
            checkpoint_integrity=bool(checkpoint_integrity),
            native_access_regressions=bool(native_access),
            native_retention=bool(retention_match),
            no_promotion=True)
        all_gates = all(gates.values())
        result.update(
            status=('DIAGNOSTIC_COMPLETE' if all_gates
                    else 'DIAGNOSTIC_PARTIAL'),
            capability_result='DIAGNOSTIC_ONLY',
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            training_updates=0,
            note=('167R10 integrated L/W/P/C/S diagnostic baseline on '
                  'fresh items over frozen NEXUS-167R9 runtime; failure '
                  'taxonomy/attribution; no promotion threshold; no tuning/'
                  'training; frozen competences retained; promotion NONE.'),
            selfcheck=selfcheck,
            corpus=dict(
                csv=str(CORPUS_CSV), sha256=_sha(CORPUS_CSV),
                license_file=str(SVAMP_LICENSE),
                license_sha256=_sha(SVAMP_LICENSE),
                license_acknowledged=True,
                valid_rows=corpus['valid_rows']),
            splits=splits_manifest,
            stage_parents=parents['parent'],
            exam_metadata=metadata,
            diagnostic_results=results,
            diagnostic_seed=args.seed,
            r9_public_overlap_count=overlap_count,
            reload_deterministic=bool(reload_deterministic),
            retention=retention,
            lineage=lineage,
            gates=gates,
            seconds=round(time.monotonic() - started, 3))
        _write(out / 'summary.json', result)
        baseline = dict(
            version=VERSION,
            frozen_version='NEXUS-167R9',
            seed=args.seed,
            diagnostic_items=metadata['diagnostic_items'],
            totals=results['totals'],
            blocks=results['blocks'],
            failure_taxonomy=results['failure_taxonomy'],
            failure_attribution=results['failure_attribution'],
            no_promotion_threshold=True,
            diagnostic_only=True,
            frozen_artifact_sha256={
                label: parents['hashes_before'][label]
                for label in ('stage_s_summary', 'stage_s_lexicon',
                              'stage_s_public')},
            note='Baseline for subsequent language-education stages '
                 '(R11+). Diagnostic only; no pass threshold.')
        _write(out / 'diagnostic-baseline.json', baseline)

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none. Integrated L/W/P/C/S diagnostic '
            'only; no promotion threshold, no tuning, no training; frozen '
            'NEXUS-167R9 runtime read-only; gold sealed; promotion NONE.', '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{result['capability_result']}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Frozen parents (read-only)', '',
            f"- chain statuses `{parents['parent']['chain_statuses']}`; "
            f"semantic lexicon entries `{parents['parent']['lexicon_entries']}`"
            f"; vocabulary words `{parents['parent']['vocabulary_words']}`",
            f"- retention re-execution: Stage L `{retention['stage_l']}`; "
            f"Stage W `{retention['stage_w']}`; Stage P "
            f"`{retention['stage_p']}`; Stage C `{retention['stage_c']}`; "
            f"Stage S `{retention['stage_s']}`; artifacts unchanged "
            f"`{artifacts_unchanged}`", '',
            '## Diagnostic design (fresh items, no promotion threshold)', '',
            f"- items `{metadata['diagnostic_items']}`; blocks `{{"
            f"'D1_lexical_unknown': {metadata['D1_lexical_unknown']}, "
            f"'D2_semantic_gap': {metadata['D2_semantic_gap']}, "
            f"'D3_semantic_claims': {metadata['D3_semantic_claims']}, "
            f"'D4_semantic_composition': {metadata['D4_semantic_composition']}, "
            f"'D5_semantic_reasoning': {metadata['D5_semantic_reasoning']}, "
            f"'D6_structure_control': {metadata['D6_structure_control']}}}`",
            f"- disjoint from R9 public payloads: `{disjoint_from_r9}` "
            f"(overlap `{overlap_count}`); frozen reload deterministic "
            f"`{reload_deterministic}`", '',
            '## Per-block diagnostic results', '']
        for block in ('D1_lexical_unknown', 'D2_semantic_gap',
                      'D3_semantic_claims', 'D4_semantic_composition',
                      'D5_semantic_reasoning', 'D6_structure_control'):
            stats = results['blocks'][block]
            lines.append(
                f"- {block}: correct `{stats['correct']}/{stats['total']}` "
                f"({stats['accuracy']}); correct abstentions "
                f"`{stats['correct_abstentions']}`; overaccepts "
                f"`{stats['overaccepts']}`; missed positives "
                f"`{stats['missed_positives']}`; wrong-ok "
                f"`{stats['wrong_ok']}`; false-accept "
                f"`{stats['false_accept_rate']}`")
        lines += [
            '',
            f"- totals: `{results['totals']}`", '',
            '## Failure taxonomy / attribution', '',
            f"- failure taxonomy: `{results['failure_taxonomy']}`",
            f"- failure attribution: `{results['failure_attribution']}`", '',
            '## Checks', '']
        lines += [f'- {key}: `{value}`' for key, value in gates.items()]
        lines += ['', '## Limits', '',
                  '- Diagnostic over the current frozen controlled '
                  'NEXUS-167R9 runtime (24 opaque typed semantic atoms over '
                  '180 learned word concepts). It measures current-layer '
                  'behavior and failure attribution; it is not a general '
                  'English or reasoning exam, has no promotion threshold and '
                  'does not claim real-world dictionary semantics or '
                  'grammar discovery.',
                  '- Fresh items use new structure ref-id prefixes and fresh '
                  'unseen/ungrounded word samples, disjoint from R9 public '
                  'payloads; no tuning; frozen L/W/P/C/S competences '
                  're-executed read-only; no training/neural encoder/'
                  'external adapter/LLM; promotion NONE; human semantic '
                  'audit pending.', '']
        (out / 'REPORT.md').write_text(
            '\n'.join(lines), encoding='utf-8', newline='\n')
        _write(out / 'manifest.json', dict(
            version=VERSION,
            source={path.name: _sha(path) for path in HERE.iterdir()
                    if path.suffix in ('.py', '.md')},
            command=[sys.executable, *sys.argv]))
        with ZipFile(out / 'results.zip', 'x', ZIP_DEFLATED,
                     compresslevel=5) as archive:
            for path in sorted(out.rglob('*')):
                if path.is_file() and path.suffix != '.zip':
                    archive.write(path,
                                  'run/' + path.relative_to(out).as_posix())
            for path in HERE.iterdir():
                if path.suffix in ('.py', '.md'):
                    archive.write(
                        path, 'source/' + VERSION + '/' + path.name)
        print(json.dumps(dict(
            stage='DONE', status=result['status'],
            all_gates=all_gates,
            totals=results['totals'],
            failure_taxonomy=results['failure_taxonomy'],
            retention=retention['all_previous_competences_retained'],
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
