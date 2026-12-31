"""NEXUS-167R9 owner entry: Stage-S bounded semantic layer over frozen Stage C.

Implements the owner-approved audit design (NEXUS-167R9-AUDIT): a separate
grounded semantic lexicon journal over 24 selected learned word concepts
(public typed-atom curriculum, conflict fail-closed, consistency, retraction,
cold reload), semantic composition over frozen R8 structure trees (ordered
hierarchy + cross-phrase binds), semantic claim verification with abstention,
and semantically constrained reconstruction/selective repair. Structure-only
baseline, lexicon-lesion ablation and no-semantic-bind ablation are compared
under equivalent public inputs. Frozen Stage L/W/P/C competences are
re-executed read-only for retention; all artifacts read-only; no training/
neural encoder/external adapter/LLM/network/raw question text; no grammar
discovery claim; semantic layer is a revisable reading only, no authority
veto; promotion NONE.
"""

import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import argparse
import hashlib
import importlib.util
import json
import re
from pathlib import Path
import subprocess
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
import semantic_runtime
import exams167r9

_ref_spec = importlib.util.spec_from_file_location(
    '_nexus167r9_ref164b', ROOT / 'NEXUS-164B' / 'run.py')
ref164b = importlib.util.module_from_spec(_ref_spec)
_ref_spec.loader.exec_module(ref164b)

_lr_spec = importlib.util.spec_from_file_location(
    '_nexus167r9_stage_l_letter_runtime',
    ROOT / 'NEXUS-167R5' / 'letter_runtime.py')
letter_runtime = importlib.util.module_from_spec(_lr_spec)
_lr_spec.loader.exec_module(letter_runtime)

_wr_spec = importlib.util.spec_from_file_location(
    '_nexus167r9_r6_word_runtime',
    ROOT / 'NEXUS-167R6' / 'word_runtime.py')
word_runtime_r6 = importlib.util.module_from_spec(_wr_spec)
_wr_spec.loader.exec_module(word_runtime_r6)

_pr_spec = importlib.util.spec_from_file_location(
    '_nexus167r9_r7_phrase_runtime',
    ROOT / 'NEXUS-167R7' / 'phrase_runtime.py')
phrase_runtime_r7 = importlib.util.module_from_spec(_pr_spec)
_pr_spec.loader.exec_module(phrase_runtime_r7)

_sr_spec = importlib.util.spec_from_file_location(
    '_nexus167r9_r8_structure_runtime',
    ROOT / 'NEXUS-167R8' / 'structure_runtime.py')
structure_runtime_r8 = importlib.util.module_from_spec(_sr_spec)
_sr_spec.loader.exec_module(structure_runtime_r8)


VERSION = 'NEXUS-167R9'
CORPUS_CSV = ref164b.CORPUS_CSV
SVAMP_LICENSE = ref164b.SVAMP_LICENSE
GSM_Q = ref164b.GSM_Q
DEFAULT_FIT = ref164b.DEFAULT_FIT
STAGE_L_RUN = ROOT / 'NEXUS-167R5R4' / 'runs' / 'orthographic-exams-r4-v1'
STAGE_W_RUN = ROOT / 'NEXUS-167R6' / 'runs' / 'stage-w-words-v1'
STAGE_P_RUN = ROOT / 'NEXUS-167R7' / 'runs' / 'stage-p-phrases-v1'
STAGE_C_RUN = ROOT / 'NEXUS-167R8' / 'runs' / 'stage-c-structures-v1'
AUDIT_RUN = ROOT / 'NEXUS-167R9-AUDIT' / 'runs' / 'audit-v1'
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
    'stage_s_audit_summary': AUDIT_RUN / 'summary.json',
}


def _sha(path):
    return ref164b._sha(path)


def _write(path, value):
    ref164b._write(path, value)


def _norm(text):
    return re.sub(r'[^a-z0-9]+', ' ', str(text).casefold()).strip()


def _nhash(text):
    return hashlib.sha256(_norm(text).encode('utf-8')).hexdigest()


def _build_structure_runtime(stage_l_space, word_memory,
                             structure_journal, phrase_journal):
    phrase_rt = phrase_runtime_r7.PhraseConceptRuntime.load(
        phrase_journal, word_memory=word_memory)
    return structure_runtime_r8.StructureConceptRuntime.load(
        structure_journal, phrase_runtime=phrase_rt)


def _load_parents():
    for label, path in FROZEN_ARTIFACTS.items():
        if not path.is_file():
            raise FileNotFoundError(path)
    summaries = {}
    for stage, key, expected_status in (
            ('l', 'stage_l_summary', 'STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED'),
            ('w', 'stage_w_summary', 'STAGE_W_WORD_CONCEPTS_PASSED'),
            ('p', 'stage_p_summary', 'STAGE_P_PHRASE_CONCEPTS_PASSED'),
            ('c', 'stage_c_summary', 'STAGE_C_COMPOSED_STRUCTURES_PASSED')):
        summary = json.loads(
            FROZEN_ARTIFACTS[key].read_text(encoding='utf-8'))
        if summary.get('status') != expected_status:
            raise RuntimeError(f'Stage {stage.upper()} parent status wrong')
        if summary.get('protocol_gates_all_true') is not True:
            raise RuntimeError(f'Stage {stage.upper()} parent gates wrong')
        if summary.get('promotion') != 'NONE':
            raise RuntimeError(f'Stage {stage.upper()} parent promotion')
        summaries[stage] = summary
    if summaries['l'].get('results', {}).get('all_mastery') is not True:
        raise RuntimeError('Stage L parent mastery wrong')
    if not all((summaries['w'].get('stage_w_mastery') or {}).values()):
        raise RuntimeError('Stage W parent mastery wrong')
    if not all((summaries['p'].get('stage_p_mastery') or {}).values()):
        raise RuntimeError('Stage P parent mastery wrong')
    if not all((summaries['c'].get('stage_c_mastery') or {}).values()):
        raise RuntimeError('Stage C parent mastery wrong')
    audit_summary = json.loads(
        FROZEN_ARTIFACTS['stage_s_audit_summary'].read_text(
            encoding='utf-8'))
    if audit_summary.get('status') != 'AUDIT_COMPLETE' \
            or audit_summary.get('protocol_gates_all_true') is not True \
            or audit_summary.get('promotion') != 'NONE':
        raise RuntimeError('Stage-S semantic audit not complete')
    recorded = ((summaries['c'].get('stage_parents') or {})
                .get('artifacts') or {})
    recorded_ok = bool(recorded)
    for label, item in recorded.items():
        path = Path(item.get('path'))
        if not path.is_file() or _sha(path) != item.get('sha256'):
            recorded_ok = False
    if not recorded_ok:
        raise RuntimeError('Stage C recorded parent artifact hash mismatch')

    stage_l_space = letter_runtime.LetterConceptSpace.load(
        FROZEN_ARTIFACTS['stage_l_associations'])
    if len(stage_l_space.forms) != 52:
        raise RuntimeError('Stage L letter associations count mismatch')
    word_memory = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_w_word_journal_with'],
        letter_space=stage_l_space,
        binder=letter_runtime.PositionBinder(), allow_repair=True)
    w_teaching = json.loads(
        FROZEN_ARTIFACTS['stage_w_teaching'].read_text(encoding='utf-8'))
    word_items = []
    seen_forms = set()
    seen_concepts = set()
    for item in w_teaching.get('main') or []:
        form = str(item['form']).casefold()
        concept = int(item['concept'])
        if form in seen_forms or concept in seen_concepts:
            raise RuntimeError('duplicate Stage W vocabulary item')
        seen_forms.add(form)
        seen_concepts.add(concept)
        prediction = word_memory.predict(form)
        if prediction.get('status') != 'ok' \
                or prediction.get('concept') != concept:
            raise RuntimeError('frozen Stage W memory vocabulary mismatch')
        word_items.append(dict(form=form, concept=concept))
    frozen_structure_runtime = _build_structure_runtime(
        stage_l_space, word_memory,
        FROZEN_ARTIFACTS['stage_c_structure_journal_with'],
        FROZEN_ARTIFACTS['stage_p_phrase_journal_with'])
    hashes_before = {label: _sha(path)
                     for label, path in FROZEN_ARTIFACTS.items()}
    parent = dict(
        chain_statuses={
            'stage_l': summaries['l'].get('status'),
            'stage_w': summaries['w'].get('status'),
            'stage_p': summaries['p'].get('status'),
            'stage_c': summaries['c'].get('status')},
        audit_status=audit_summary.get('status'),
        vocabulary_words=len(word_items),
        artifacts={label: dict(path=str(path),
                               sha256=hashes_before[label])
                   for label, path in FROZEN_ARTIFACTS.items()},
        verified=True)
    return dict(space=stage_l_space, word_memory=word_memory,
                word_items=word_items,
                structure_runtime=frozen_structure_runtime,
                parent=parent, hashes_before=hashes_before,
                audit_summary=audit_summary)


def _build_semantic_runtime_from_journals(
        arm, structure_journal, phrase_journal, word_journal,
        stage_l_associations, semantic_journal=None):
    space = letter_runtime.LetterConceptSpace.load(
        Path(stage_l_associations))
    word_memory = word_runtime_r6.WordConceptMemory.load(
        Path(word_journal), letter_space=space,
        binder=letter_runtime.PositionBinder(), allow_repair=True)
    structure_rt = _build_structure_runtime(
        space, word_memory, Path(structure_journal),
        Path(phrase_journal))
    lexicon = None
    if arm == 'with_semantic':
        if semantic_journal is None:
            raise RuntimeError(
                'with_semantic infer requires --semantic-journal')
        lexicon = semantic_runtime.SemanticLexicon.load(
            Path(semantic_journal))
    return semantic_runtime.SemanticRuntime(
        structure_runtime=structure_rt, lexicon=lexicon)


def infer_mode(args):
    public = json.loads(
        Path(args.semantic_public).read_text(encoding='utf-8'))
    runtime = _build_semantic_runtime_from_journals(
        args.arm, args.stage_c_structure_journal,
        args.stage_p_phrase_journal, args.stage_w_word_journal,
        args.stage_l_associations, args.semantic_journal)
    predictions = runtime.predict(public)
    _write(args.out / 'predictions.json', predictions)
    print(json.dumps(dict(stage='DONE', mode='infer', arm=args.arm,
                          folder=str(args.out)), ensure_ascii=True),
          flush=True)
    return 0


def _run_cold_child(out, arm, semantic_public, semantic_journal):
    child_out = out / 'cold-reload' / arm
    command = [
        sys.executable, '-u', '-B', str(HERE / 'run.py'),
        '--mode', 'infer', '--arm', arm,
        '--semantic-public', str(Path(semantic_public).resolve()),
        '--stage-c-structure-journal',
        str(FROZEN_ARTIFACTS['stage_c_structure_journal_with'].resolve()),
        '--stage-p-phrase-journal',
        str(FROZEN_ARTIFACTS['stage_p_phrase_journal_with'].resolve()),
        '--stage-w-word-journal',
        str(FROZEN_ARTIFACTS['stage_w_word_journal_with'].resolve()),
        '--stage-l-associations',
        str(FROZEN_ARTIFACTS['stage_l_associations'].resolve()),
        '--out', str(child_out)]
    if arm == 'with_semantic':
        command += ['--semantic-journal',
                    str(Path(semantic_journal).resolve())]
    proc = subprocess.run(command, cwd=ROOT, check=False)
    predictions = {}
    if (child_out / 'predictions.json').is_file():
        predictions = json.loads(
            (child_out / 'predictions.json').read_text(encoding='utf-8'))
    return dict(command=command, returncode=proc.returncode,
                predictions=predictions)


def _retention_checks(stage_l_space, phrase_runtime_frozen,
                      structure_runtime_frozen):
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
        letter_space=stage_l_space,
        binder=letter_runtime.PositionBinder(), allow_repair=True)
    w_with_w4 = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_w_w4_journal_with'],
        letter_space=stage_l_space,
        binder=letter_runtime.PositionBinder(), allow_repair=True)
    w_with_runtime = word_runtime_r6.WordRuntime(
        w_with_memory, w_with_w4)
    w_with_ok = bool(w_with_runtime.predict(w_public) == json.loads(
        FROZEN_ARTIFACTS['stage_w_cold_with'].read_text(
            encoding='utf-8')))

    p_public = json.loads(
        FROZEN_ARTIFACTS['stage_p_public'].read_text(encoding='utf-8'))
    p_with_ok = bool(
        phrase_runtime_frozen.predict(p_public) == json.loads(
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
        structure_runtime_frozen.predict(c_public) == json.loads(
            FROZEN_ARTIFACTS['stage_c_cold_with'].read_text(
                encoding='utf-8')))
    c_without_runtime = structure_runtime_r8.StructureConceptRuntime.load(
        FROZEN_ARTIFACTS['stage_c_structure_journal_without'],
        phrase_runtime=None)
    c_without_ok = bool(
        c_without_runtime.predict(c_public) == json.loads(
            FROZEN_ARTIFACTS['stage_c_cold_without'].read_text(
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
                     passed=bool(c_with_ok and c_without_ok)))


def _acc(metric):
    if isinstance(metric, dict):
        return metric.get('accuracy')
    return None


def _ge(value, floor):
    return value is not None and value >= floor


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--license-ack', action='store_true')
    parser.add_argument('--seed', type=int, default=167900)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--mode', choices=('all', 'infer'), default='all')
    parser.add_argument('--semantic-public', type=Path)
    parser.add_argument('--semantic-journal', type=Path)
    parser.add_argument('--arm',
                        choices=('with_semantic', 'structure_only'))
    parser.add_argument('--stage-c-structure-journal', type=Path)
    parser.add_argument('--stage-p-phrase-journal', type=Path)
    parser.add_argument('--stage-w-word-journal', type=Path)
    parser.add_argument('--stage-l-associations', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-167R9/runs')
    if args.mode == 'infer':
        required = ('semantic_public', 'arm',
                    'stage_c_structure_journal',
                    'stage_p_phrase_journal', 'stage_w_word_journal',
                    'stage_l_associations')
        if any(getattr(args, attr) is None for attr in required):
            parser.error('infer mode requires --semantic-public, --arm, '
                         '--stage-c-structure-journal, '
                         '--stage-p-phrase-journal, '
                         '--stage-w-word-journal, --stage-l-associations')
        if args.arm == 'with_semantic' \
                and args.semantic_journal is None:
            parser.error('with_semantic infer requires --semantic-journal')
        for attr in required + ('semantic_journal',):
            value = getattr(args, attr)
            if value is not None and attr != 'arm':
                setattr(args, attr, Path(value).resolve())
        out.mkdir(parents=True, exist_ok=False)
        return infer_mode(args)
    out.mkdir(parents=True, exist_ok=False)

    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL',
                  capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE',
                  teacher_calls=0, training_updates=0)
    try:
        selfcheck = dict(semantic_runtime=semantic_runtime.selfcheck(),
                         exams=exams167r9.selfcheck())
        if not all(item['all_ok'] for item in selfcheck.values()):
            raise RuntimeError(f'selfcheck failed: {selfcheck}')
        if not args.license_ack:
            raise RuntimeError('--license-ack required before using local '
                               'ASDiv/MAWPS word-type split provenance')
        for path in (CORPUS_CSV, SVAMP_LICENSE, GSM_Q):
            if not path.is_file():
                raise FileNotFoundError(path)

        parents = _load_parents()
        _write(out / 'stage-parents.json', parents['parent'])
        stage_l_space = parents['space']
        word_items = parents['word_items']
        frozen_structure_runtime = parents['structure_runtime']
        phrase_runtime_frozen = (
            frozen_structure_runtime.phrase_runtime)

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

        suite = exams167r9.build_suite(
            word_items, seed=args.seed, compact=False)
        _write(out / 'semantic-public.json', suite['public'])
        _write(out / 'semantic-teaching.json', suite['teaching'])
        metadata = suite['metadata']
        teaching_main = suite['teaching']['main']

        lexicon = semantic_runtime.SemanticLexicon()
        statuses = {}
        for item in teaching_main:
            outcome = lexicon.acquire(
                item['concept'], item['atom'], item['type'],
                item['evidence'])
            status = outcome.get('status')
            statuses[status] = statuses.get(status, 0) + 1
        first = teaching_main[0]
        conflict_probe = lexicon.acquire(
            first['concept'], first['atom'] + '_alt',
            first['type'] + '_alt', 'probe-conflict')
        first_resolved = lexicon.resolve(first['concept'])
        conflict_fail_closed = bool(
            conflict_probe.get('status') == 'conflict'
            and conflict_probe.get('existing_target', {}).get('atom')
            == first['atom']
            and first_resolved.get('status') == 'ok'
            and first_resolved.get('atom') == first['atom']
            and first_resolved.get('type') == first['type'])
        second = teaching_main[1]
        retracted = lexicon.retract(second['concept'])
        after_retract = lexicon.resolve(second['concept'])
        restored = lexicon.acquire(
            second['concept'], second['atom'], second['type'],
            second['evidence'])
        after_restore = lexicon.resolve(second['concept'])
        retraction_roundtrip_ok = bool(
            retracted.get('status') == 'retracted'
            and after_retract.get('status') == 'no_commitment'
            and restored.get('status') == 'bound'
            and after_restore.get('status') == 'ok'
            and after_restore.get('atom') == second['atom']
            and after_restore.get('type') == second['type'])
        lexicon.save(out / 'semantic-lexicon.json')
        _write(out / 'acquisition-results.json', dict(
            version=VERSION,
            statuses=statuses,
            entries=len(lexicon.entries),
            conflicts=len(lexicon.conflicts),
            conflict_probe=conflict_probe,
            conflict_fail_closed=conflict_fail_closed,
            retraction_probe=dict(
                retracted=retracted, after_retract=after_retract,
                restored=restored, after_restore=after_restore),
            retraction_roundtrip_ok=retraction_roundtrip_ok))

        runtime_with = semantic_runtime.SemanticRuntime(
            structure_runtime=frozen_structure_runtime, lexicon=lexicon)
        runtime_structure_only = semantic_runtime.SemanticRuntime(
            structure_runtime=frozen_structure_runtime, lexicon=None)
        predictions_with = runtime_with.predict(suite['public'])
        predictions_structure_only = runtime_structure_only.predict(
            suite['public'])
        results_with = exams167r9.evaluate(
            predictions_with, suite['gold'])
        results_structure_only = exams167r9.evaluate(
            predictions_structure_only, suite['gold'])
        _write(out / 'exam-results-with-semantic.json', dict(
            version=VERSION, arm='with_semantic', results=results_with,
            metadata=metadata, thresholds=exams167r9.STAGE_S_FLOORS,
            max_false_accept=exams167r9.MAX_FALSE_ACCEPT))
        _write(out / 'exam-results-structure-only.json', dict(
            version=VERSION, arm='structure_only',
            results=results_structure_only, metadata=metadata,
            thresholds=exams167r9.STAGE_S_FLOORS,
            max_false_accept=exams167r9.MAX_FALSE_ACCEPT))

        # Causal ablations.
        lesion_lexicon = semantic_runtime.SemanticLexicon.load(
            out / 'semantic-lexicon.json')
        lesioned_types = ('entity', 'object', 'quantity')
        lesioned_concepts = []
        for concept in list(lesion_lexicon.entries):
            if lesion_lexicon.entries[concept]['type'] in lesioned_types:
                outcome = lesion_lexicon.retract(concept)
                if outcome.get('status') == 'retracted':
                    lesioned_concepts.append(int(concept))
        lesion_runtime = semantic_runtime.SemanticRuntime(
            structure_runtime=frozen_structure_runtime,
            lexicon=lesion_lexicon)
        lesion_results = exams167r9.evaluate(
            lesion_runtime.predict(suite['public']), suite['gold'])
        no_bind_runtime = semantic_runtime.SemanticRuntime(
            structure_runtime=frozen_structure_runtime, lexicon=lexicon,
            bind_semantics=False)
        no_bind_results = exams167r9.evaluate(
            no_bind_runtime.predict(suite['public']), suite['gold'])
        _write(out / 'ablation-results.json', dict(
            version=VERSION,
            lexicon_lesion=dict(
                description='semantic lexicon entries of types entity/'
                            'object/quantity retracted (structure kept)',
                lesioned_types=list(lesioned_types),
                lesioned_concepts=lesioned_concepts,
                remaining_entries=len(lesion_lexicon.entries),
                results=lesion_results),
            no_semantic_bind=dict(
                description='semantic bind composition disabled (bind '
                            'leaves raw concept instead of typed atom)',
                results=no_bind_results)))

        # Cold reload children (no gold passed).
        cold = {}
        for arm, hot_predictions, hot_results in (
                ('with_semantic', predictions_with, results_with),
                ('structure_only', predictions_structure_only,
                 results_structure_only)):
            child = _run_cold_child(
                out, arm, out / 'semantic-public.json',
                out / 'semantic-lexicon.json'
                if arm == 'with_semantic' else None)
            child_predictions = child['predictions']
            child_results = exams167r9.evaluate(
                child_predictions, suite['gold'])
            predictions_equal = bool(
                child_predictions == hot_predictions)
            metrics_equal = bool(child_results == hot_results)
            verified = bool(child['returncode'] == 0
                            and predictions_equal and metrics_equal)
            cold[arm] = dict(
                command=child['command'],
                returncode=child['returncode'],
                predictions_equal=predictions_equal,
                metrics_equal=metrics_equal,
                verified=verified,
                results=child_results)
        cold_reload_ok = bool(
            cold['with_semantic']['verified']
            and cold['structure_only']['verified'])
        _write(out / 'cold-reload-check.json', dict(
            version=VERSION, arms=cold, verified=cold_reload_ok))

        # Retention re-execution of all prior competences (read-only).
        retention = _retention_checks(
            stage_l_space, phrase_runtime_frozen,
            frozen_structure_runtime)
        hashes_after = {
            label: _sha(path)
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
            and artifacts_unchanged)
        _write(out / 'retention-recheck.json', retention)

        # Historical lineage/core/checkpoint/access/retention checks.
        lineage = {}
        for label, path, expected in ref164b.LINEAGE:
            if not path.is_file():
                raise FileNotFoundError(path)
            actual = _sha(path)
            lineage[label] = dict(
                path=str(path), sha256=actual, expected_sha256=expected,
                unchanged=actual == expected)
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

        # Stage-S mastery and protocol gates.
        s0_with = _acc(results_with['S0']['structure_control'])
        s0_so = _acc(results_structure_only['S0']['structure_control'])
        s0_lesion = _acc(lesion_results['S0']['structure_control'])
        s1_with = _acc(results_with['S1']['recall_exact'])
        s1_so = _acc(results_structure_only['S1']['recall_exact'])
        s1_unseen_with = _acc(
            results_with['S1']['unseen_abstention'])
        s1_unseen_so = _acc(
            results_structure_only['S1']['unseen_abstention'])
        s2_comp_with = _acc(results_with['S2']['composition_exact'])
        s2_comp_so = _acc(
            results_structure_only['S2']['composition_exact'])
        s2_comp_lesion = _acc(
            lesion_results['S2']['composition_exact'])
        s2_bind_with = _acc(results_with['S2']['bindings_exact'])
        s2_bind_so = _acc(
            results_structure_only['S2']['bindings_exact'])
        s2_bind_nobind = _acc(
            no_bind_results['S2']['bindings_exact'])
        s2_var_with = _acc(results_with['S2']['variants_exact'])
        s2_var_so = _acc(
            results_structure_only['S2']['variants_exact'])
        s3_true_with = _acc(results_with['S3']['true_accept_exact'])
        s3_false_with = _acc(
            results_with['S3']['false_rejection_exact'])
        s3_unres_with = _acc(
            results_with['S3']['unresolved_abstention'])
        s3_true_so = _acc(
            results_structure_only['S3']['true_accept_exact'])
        s3_false_so = _acc(
            results_structure_only['S3']['false_rejection_exact'])
        s3_unres_so = _acc(
            results_structure_only['S3']['unresolved_abstention'])
        s4_rec_unique_with = _acc(
            results_with['S4']['reconstruct_unique'])
        s4_rec_unique_so = _acc(
            results_structure_only['S4']['reconstruct_unique'])
        s4_rec_abs_with = _acc(
            results_with['S4']['reconstruct_abstention'])
        s4_rec_abs_so = _acc(
            results_structure_only['S4']['reconstruct_abstention'])
        s4_rep_unique_with = _acc(
            results_with['S4']['repair_unique'])
        s4_rep_unique_so = _acc(
            results_structure_only['S4']['repair_unique'])
        s4_rep_abs_with = _acc(
            results_with['S4']['repair_abstention'])
        s4_rep_abs_so = _acc(
            results_structure_only['S4']['repair_abstention'])
        lesion_s1 = _acc(lesion_results['S1']['recall_exact'])
        false_accept_rates = []
        for arm_results in (results_with, results_structure_only,
                            lesion_results, no_bind_results):
            false_accept_rates.extend([
                arm_results['S1']['false_accept_rate'],
                arm_results['S3']['false_accept_rate'],
                arm_results['S4_reconstruct_false_accept_rate'],
                arm_results['S4_repair_false_accept_rate']])
        floors = exams167r9.STAGE_S_FLOORS

        def gain(a, b):
            if a is None or b is None:
                return None
            return a - b

        stage_s_mastery = dict(
            S0_structure_control_with_floor=_ge(
                s0_with, floors['S0_structure_control_with']),
            S0_structure_control_structure_only_parity=_ge(
                s0_so, floors['S0_structure_control_with']),
            S1_recall_with_floor=_ge(
                s1_with, floors['S1_recall_with']),
            S1_recall_gain_vs_structure_only=bool(
                gain(s1_with, s1_so) is not None
                and gain(s1_with, s1_so)
                >= floors['S1_gain_vs_structure_only']),
            S1_unseen_abstention_with_floor=_ge(
                s1_unseen_with, floors['S1_unseen_abstention']),
            S1_unseen_abstention_structure_only_floor=_ge(
                s1_unseen_so, floors['S1_unseen_abstention']),
            S2_composition_with_floor=_ge(
                s2_comp_with, floors['S2_composition_with']),
            S2_composition_gain_vs_structure_only=bool(
                gain(s2_comp_with, s2_comp_so) is not None
                and gain(s2_comp_with, s2_comp_so)
                >= floors['S2_gain_vs_structure_only']),
            S2_bindings_with_floor=_ge(
                s2_bind_with, floors['S2_bindings_with']),
            S2_bindings_gain_vs_structure_only=bool(
                gain(s2_bind_with, s2_bind_so) is not None
                and gain(s2_bind_with, s2_bind_so)
                >= floors['S2_gain_vs_structure_only']),
            S2_variants_with_floor=_ge(
                s2_var_with, floors['S2_variants_with']),
            S2_variants_gain_vs_structure_only=bool(
                gain(s2_var_with, s2_var_so) is not None
                and gain(s2_var_with, s2_var_so)
                >= floors['S2_gain_vs_structure_only']),
            S3_true_with_floor=_ge(
                s3_true_with, floors['S3_true_with']),
            S3_true_gain_vs_structure_only=bool(
                gain(s3_true_with, s3_true_so) is not None
                and gain(s3_true_with, s3_true_so)
                >= floors['S3_gain_vs_structure_only']),
            S3_false_rejection_with_floor=_ge(
                s3_false_with, floors['S3_false_rejection_with']),
            S3_false_gain_vs_structure_only=bool(
                gain(s3_false_with, s3_false_so) is not None
                and gain(s3_false_with, s3_false_so)
                >= floors['S3_gain_vs_structure_only']),
            S3_unresolved_abstention_with_floor=_ge(
                s3_unres_with, floors['S3_unresolved_abstention']),
            S4_reconstruct_unique_with_floor=_ge(
                s4_rec_unique_with, floors['S4_reconstruct_unique_with']),
            S4_reconstruct_gain_vs_structure_only=bool(
                gain(s4_rec_unique_with, s4_rec_unique_so) is not None
                and gain(s4_rec_unique_with, s4_rec_unique_so)
                >= floors['S4_gain_vs_structure_only']),
            S4_reconstruct_abstention_with_floor=_ge(
                s4_rec_abs_with, floors['S4_reconstruct_abstention']),
            S4_reconstruct_abstention_structure_only_floor=_ge(
                s4_rec_abs_so, floors['S4_reconstruct_abstention']),
            S4_repair_unique_with_floor=_ge(
                s4_rep_unique_with, floors['S4_repair_unique_with']),
            S4_repair_gain_vs_structure_only=bool(
                gain(s4_rep_unique_with, s4_rep_unique_so) is not None
                and gain(s4_rep_unique_with, s4_rep_unique_so)
                >= floors['S4_gain_vs_structure_only']),
            S4_repair_abstention_with_floor=_ge(
                s4_rep_abs_with, floors['S4_repair_abstention']),
            S4_repair_abstention_structure_only_floor=_ge(
                s4_rep_abs_so, floors['S4_repair_abstention']),
            false_accept_limit=bool(
                all(rate <= exams167r9.MAX_FALSE_ACCEPT
                    for rate in false_accept_rates)))
        mastered = bool(all(stage_s_mastery.values()))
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
            stage_s_audit_verified=True,
            stage_l_competence_retained=bool(
                retention['stage_l']['passed']),
            stage_w_competence_retained=bool(
                retention['stage_w']['passed']),
            stage_p_competence_retained=bool(
                retention['stage_p']['passed']),
            stage_c_competence_retained=bool(
                retention['stage_c']['passed']),
            frozen_artifacts_unchanged=bool(artifacts_unchanged),
            lexicon_entries_bound=bool(
                statuses.get('bound') == len(teaching_main)
                and len(lexicon.entries) == len(teaching_main)),
            lexicon_conflict_fail_closed=bool(conflict_fail_closed),
            lexicon_retraction_roundtrip=bool(retraction_roundtrip_ok),
            S0_structure_control_with_floor=bool(
                stage_s_mastery['S0_structure_control_with_floor']),
            S0_structure_control_structure_only_parity=bool(
                stage_s_mastery[
                    'S0_structure_control_structure_only_parity']),
            S1_recall_with_floor=bool(
                stage_s_mastery['S1_recall_with_floor']),
            S1_recall_gain_vs_structure_only=bool(
                stage_s_mastery['S1_recall_gain_vs_structure_only']),
            S1_unseen_abstention_with_floor=bool(
                stage_s_mastery['S1_unseen_abstention_with_floor']),
            S1_unseen_abstention_structure_only_floor=bool(
                stage_s_mastery[
                    'S1_unseen_abstention_structure_only_floor']),
            S2_composition_with_floor=bool(
                stage_s_mastery['S2_composition_with_floor']),
            S2_composition_gain_vs_structure_only=bool(
                stage_s_mastery[
                    'S2_composition_gain_vs_structure_only']),
            S2_bindings_with_floor=bool(
                stage_s_mastery['S2_bindings_with_floor']),
            S2_bindings_gain_vs_structure_only=bool(
                stage_s_mastery['S2_bindings_gain_vs_structure_only']),
            S2_variants_with_floor=bool(
                stage_s_mastery['S2_variants_with_floor']),
            S2_variants_gain_vs_structure_only=bool(
                stage_s_mastery['S2_variants_gain_vs_structure_only']),
            S3_true_with_floor=bool(
                stage_s_mastery['S3_true_with_floor']),
            S3_true_gain_vs_structure_only=bool(
                stage_s_mastery['S3_true_gain_vs_structure_only']),
            S3_false_rejection_with_floor=bool(
                stage_s_mastery['S3_false_rejection_with_floor']),
            S3_false_gain_vs_structure_only=bool(
                stage_s_mastery['S3_false_gain_vs_structure_only']),
            S3_unresolved_abstention_with_floor=bool(
                stage_s_mastery[
                    'S3_unresolved_abstention_with_floor']),
            S4_reconstruct_unique_with_floor=bool(
                stage_s_mastery['S4_reconstruct_unique_with_floor']),
            S4_reconstruct_gain_vs_structure_only=bool(
                stage_s_mastery[
                    'S4_reconstruct_gain_vs_structure_only']),
            S4_reconstruct_abstention_with_floor=bool(
                stage_s_mastery[
                    'S4_reconstruct_abstention_with_floor']),
            S4_reconstruct_abstention_structure_only_floor=bool(
                stage_s_mastery[
                    'S4_reconstruct_abstention_structure_only_floor']),
            S4_repair_unique_with_floor=bool(
                stage_s_mastery['S4_repair_unique_with_floor']),
            S4_repair_gain_vs_structure_only=bool(
                stage_s_mastery['S4_repair_gain_vs_structure_only']),
            S4_repair_abstention_with_floor=bool(
                stage_s_mastery['S4_repair_abstention_with_floor']),
            S4_repair_abstention_structure_only_floor=bool(
                stage_s_mastery[
                    'S4_repair_abstention_structure_only_floor']),
            false_accept_limit=bool(
                stage_s_mastery['false_accept_limit']),
            ablation_lexicon_lesion_drops_S1_recall=bool(
                gain(s1_with, lesion_s1) is not None
                and gain(s1_with, lesion_s1) >= 0.50),
            ablation_lexicon_lesion_drops_S2_composition=bool(
                gain(s2_comp_with, s2_comp_lesion) is not None
                and gain(s2_comp_with, s2_comp_lesion) >= 0.50),
            ablation_lexicon_lesion_keeps_structure_control=_ge(
                s0_lesion, floors['S0_structure_control_with']),
            ablation_no_semantic_bind_drops_S2_bindings=bool(
                gain(s2_bind_with, s2_bind_nobind) is not None
                and gain(s2_bind_with, s2_bind_nobind) >= 0.50),
            cold_reload_verified=bool(cold_reload_ok),
            no_semantic_authority_veto=True,
            no_grammar_discovery_claimed=True,
            no_downstream_stages_in_version=True,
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
            status=('STAGE_S_SEMANTIC_LAYER_PASSED'
                    if all_gates else 'PARTIAL_OR_FAILED'),
            capability_result='PARTIAL' if mastered else 'FAIL',
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            training_updates=0,
            note=('167R9 Stage-S bounded semantic layer over frozen Stage-C '
                  'structures: grounded typed lexicon journal (conflict/'
                  'retraction/cold reload), semantic composition/binds/'
                  'claims, semantically constrained reconstruction/repair, '
                  'structure-only baseline + lexicon-lesion + no-bind '
                  'ablations; no grammar discovery claim, no semantic veto, '
                  'no training/external adapter/LLM; promotion NONE.'),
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
            acquisition=dict(
                statuses=statuses, entries=len(lexicon.entries),
                conflicts=len(lexicon.conflicts),
                conflict_probe=conflict_probe,
                conflict_fail_closed=bool(conflict_fail_closed),
                retraction_roundtrip_ok=bool(retraction_roundtrip_ok)),
            results_with_semantic=results_with,
            results_structure_only=results_structure_only,
            comparison=dict(
                S0_structure_control_with=s0_with,
                S0_structure_control_structure_only=s0_so,
                S1_recall_with=s1_with,
                S1_recall_structure_only=s1_so,
                S1_recall_gain=gain(s1_with, s1_so),
                S2_composition_with=s2_comp_with,
                S2_composition_structure_only=s2_comp_so,
                S2_composition_gain=gain(s2_comp_with, s2_comp_so),
                S2_bindings_with=s2_bind_with,
                S2_bindings_structure_only=s2_bind_so,
                S2_bindings_gain=gain(s2_bind_with, s2_bind_so),
                S2_variants_with=s2_var_with,
                S2_variants_structure_only=s2_var_so,
                S3_true_with=s3_true_with,
                S3_true_structure_only=s3_true_so,
                S3_false_rejection_with=s3_false_with,
                S3_false_rejection_structure_only=s3_false_so,
                S4_reconstruct_unique_with=s4_rec_unique_with,
                S4_reconstruct_unique_structure_only=s4_rec_unique_so,
                S4_repair_unique_with=s4_rep_unique_with,
                S4_repair_unique_structure_only=s4_rep_unique_so),
            ablations=dict(
                lexicon_lesion=dict(
                    lesioned_types=list(lesioned_types),
                    lesioned_concepts=lesioned_concepts,
                    remaining_entries=len(lesion_lexicon.entries),
                    S1_recall=lesion_s1,
                    S1_recall_drop=gain(s1_with, lesion_s1),
                    S2_composition=s2_comp_lesion,
                    S2_composition_drop=gain(s2_comp_with,
                                             s2_comp_lesion),
                    S0_structure_control=s0_lesion,
                    results=lesion_results),
                no_semantic_bind=dict(
                    S2_bindings=s2_bind_nobind,
                    S2_bindings_drop=gain(s2_bind_with,
                                          s2_bind_nobind),
                    results=no_bind_results)),
            stage_s_mastery=stage_s_mastery,
            cold_reload=dict(arms=cold,
                             verified=bool(cold_reload_ok)),
            retention=retention,
            lineage=lineage,
            gates=gates,
            seconds=round(time.monotonic() - started, 3))
        _write(out / 'summary.json', result)

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none. Stage-S bounded semantic layer '
            'over frozen Stage-C structures with separate grounded lexicon '
            'journal, semantic composition/binds/claims and semantically '
            'constrained reconstruction/repair; structure-only baseline + '
            'lexicon-lesion + no-semantic-bind ablations; no grammar '
            'discovery claim; no semantic authority veto; no neural encoder/'
            'training; no LLM.', '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{result['capability_result']}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Frozen L / W / P / C parents (read-only)', '',
            f"- chain statuses `{parents['parent']['chain_statuses']}`; "
            f"audit status `{parents['parent']['audit_status']}`",
            f"- retention re-execution: Stage L `{retention['stage_l']}`; "
            f"Stage W `{retention['stage_w']}`; Stage P "
            f"`{retention['stage_p']}`; Stage C `{retention['stage_c']}`; "
            f"artifacts unchanged `{artifacts_unchanged}`", '',
            '## Semantic lexicon teaching (public curriculum, identical arms)',
            '',
            f"- grounded concepts `{metadata['grounded_concepts']}`; "
            f"semantic types `{metadata['semantic_types']}`; ungrounded "
            f"concepts `{metadata['ungrounded_concepts']}`",
            f"- acquisition statuses `{statuses}`; entries "
            f"`{len(lexicon.entries)}`; conflict fail-closed "
            f"`{conflict_fail_closed}`; retraction roundtrip "
            f"`{retraction_roundtrip_ok}`", '',
            '## Stage S exams — WITH semantic layer', '',
            f"- S0 structure control `{results_with['S0']['structure_control']}`",
            f"- S1 recall `{results_with['S1']['recall_exact']}`; unseen "
            f"abstention `{results_with['S1']['unseen_abstention']}`; "
            f"false-accept `{results_with['S1']['false_accept_rate']}`",
            f"- S2 composition `{results_with['S2']['composition_exact']}`; "
            f"bindings `{results_with['S2']['bindings_exact']}`; variants "
            f"`{results_with['S2']['variants_exact']}`",
            f"- S3 true accept `{results_with['S3']['true_accept_exact']}`; "
            f"false rejection "
            f"`{results_with['S3']['false_rejection_exact']}`; unresolved "
            f"abstention `{results_with['S3']['unresolved_abstention']}`",
            f"- S4 reconstruct unique "
            f"`{results_with['S4']['reconstruct_unique']}`; abstention "
            f"`{results_with['S4']['reconstruct_abstention']}`; repair "
            f"unique `{results_with['S4']['repair_unique']}`; abstention "
            f"`{results_with['S4']['repair_abstention']}`", '',
            '## Stage S exams — structure-only baseline (no semantic layer)',
            '',
            f"- S0 structure control "
            f"`{results_structure_only['S0']['structure_control']}`",
            f"- S1 recall `{results_structure_only['S1']['recall_exact']}`; "
            f"unseen abstention "
            f"`{results_structure_only['S1']['unseen_abstention']}`",
            f"- S2 composition "
            f"`{results_structure_only['S2']['composition_exact']}`; "
            f"bindings `{results_structure_only['S2']['bindings_exact']}`; "
            f"variants `{results_structure_only['S2']['variants_exact']}`",
            f"- S3 true accept "
            f"`{results_structure_only['S3']['true_accept_exact']}`; false "
            f"rejection "
            f"`{results_structure_only['S3']['false_rejection_exact']}`; "
            f"unresolved "
            f"`{results_structure_only['S3']['unresolved_abstention']}`",
            f"- S4 reconstruct unique "
            f"`{results_structure_only['S4']['reconstruct_unique']}`; "
            f"repair unique "
            f"`{results_structure_only['S4']['repair_unique']}`; abstention "
            f"`{results_structure_only['S4']['repair_abstention']}`", '',
            '## Separate contribution / mandatory comparison', '',
            f"- S1 recall gain vs structure-only: "
            f"`{result['comparison']['S1_recall_gain']}`",
            f"- S2 composition gain: "
            f"`{result['comparison']['S2_composition_gain']}`; bindings gain "
            f"`{result['comparison']['S2_bindings_gain']}`",
            f"- S3 true/false with `{s3_true_with}`/`{s3_false_with}` vs "
            f"structure-only `{s3_true_so}`/`{s3_false_so}`",
            f"- S4 reconstruct unique: with `{s4_rec_unique_with}` vs "
            f"structure-only `{s4_rec_unique_so}`; repair unique: with "
            f"`{s4_rep_unique_with}` vs structure-only `{s4_rep_unique_so}`",
            '', '## Causal ablations', '',
            f"- lexicon lesion ({lesioned_types}, {len(lesioned_concepts)} "
            f"retracted): S1 recall `{lesion_s1}` (drop "
            f"`{result['ablations']['lexicon_lesion']['S1_recall_drop']}`); "
            f"S2 composition `{s2_comp_lesion}` (drop "
            f"`{result['ablations']['lexicon_lesion']['S2_composition_drop']}`);"
            f" S0 structure control `{s0_lesion}`",
            f"- no semantic bind: S2 bindings `{s2_bind_nobind}` (drop "
            f"`{result['ablations']['no_semantic_bind']['S2_bindings_drop']}`)",
            '', '## Cold reload children (no gold passed)', '',
            f"- with_semantic: rc `{cold['with_semantic']['returncode']}`, "
            f"predictions equal "
            f"`{cold['with_semantic']['predictions_equal']}`, metrics equal "
            f"`{cold['with_semantic']['metrics_equal']}`, verified "
            f"`{cold['with_semantic']['verified']}`",
            f"- structure_only: rc "
            f"`{cold['structure_only']['returncode']}`, predictions equal "
            f"`{cold['structure_only']['predictions_equal']}`, metrics "
            f"equal `{cold['structure_only']['metrics_equal']}`, verified "
            f"`{cold['structure_only']['verified']}`", '',
            '## Stage S mastery', '']
        lines += [f'- {key}: `{value}`'
                  for key, value in stage_s_mastery.items()]
        lines += ['', '## Checks', '']
        lines += [f'- {key}: `{value}`' for key, value in gates.items()]
        lines += ['', '## Limits', '',
                  '- Controlled bounded semantic pilot: 24 selected learned '
                  'word concepts are assigned opaque typed semantic atoms '
                  '(entity/object/quantity/action) via a public curriculum; '
                  'semantic composition maps frozen R8 structure trees to '
                  'typed semantic trees; no real-world dictionary semantics, '
                  'no grammar discovery claim, no semantic authority veto.',
                  '- Semantic layer output is a revisable reading/hypothesis; '
                  'claims/requirements are verified against composed '
                  'semantics with abstention; evaluator gold stays sealed; '
                  'structure-only baseline and lesion/no-bind ablations '
                  'measure separate contribution; structure-only passes the '
                  'S0 structural control at parity.',
                  '- Semantics remains separate from native/HRL authority; '
                  'no training/neural encoder/external adapter/LLM; no raw '
                  'question text; prior L/W/P/C competences re-executed '
                  'read-only for retention; promotion NONE; human semantic '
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
            all_gates=all_gates, mastered=mastered,
            comparison=result['comparison'],
            retention=retention['all_previous_competences_retained'],
            cold_reload=cold_reload_ok,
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
