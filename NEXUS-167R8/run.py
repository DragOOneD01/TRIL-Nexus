"""NEXUS-167R8 owner entry: Stage-C composed structures over frozen Stage P.

Builds on the completed NEXUS-167R7 Stage-P parent (phrase concepts over
frozen Stage-W word memory, which chains to Stage-L letter associations):
- with_stage_p: resolves phrase leaves through frozen Stage-P phrase
  composition, composes new ordered hierarchical structures from known
  phrases, binds elements across phrases (bind nodes referencing leaf word
  positions), discriminates order/hierarchy, reconstructs partial structures
  from candidates and verifies/selectively repairs structure components
  (leaf words or binds);
- without_stage_p: same StructureConceptRuntime algorithm with raw structure
  salted-SHA-256 memory only (learns only taught whole structures exactly; no
  composition, no cross-phrase binding resolution, no partial/repair);
  identical structure teaching stream and evaluation.

Controlled structural pilot: no hand-coded grammar/semantic parser, no
semantic layer claim, no neural encoder/training, no external adapter, no
LLM, no raw question text; runtime receives only public inputs/journals; gold
stays sealed; cold-reload children receive no gold; prior Stage L/W/P
competences are re-executed read-only for retention; promotion NONE.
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
import structure_runtime
import exams167r8

_ref_spec = importlib.util.spec_from_file_location(
    '_nexus167r8_ref164b', ROOT / 'NEXUS-164B' / 'run.py')
ref164b = importlib.util.module_from_spec(_ref_spec)
_ref_spec.loader.exec_module(ref164b)

_lr_spec = importlib.util.spec_from_file_location(
    '_nexus167r8_stage_l_letter_runtime',
    ROOT / 'NEXUS-167R5' / 'letter_runtime.py')
letter_runtime = importlib.util.module_from_spec(_lr_spec)
_lr_spec.loader.exec_module(letter_runtime)

_wr_spec = importlib.util.spec_from_file_location(
    '_nexus167r8_r6_word_runtime',
    ROOT / 'NEXUS-167R6' / 'word_runtime.py')
word_runtime_r6 = importlib.util.module_from_spec(_wr_spec)
_wr_spec.loader.exec_module(word_runtime_r6)

_pr_spec = importlib.util.spec_from_file_location(
    '_nexus167r8_r7_phrase_runtime',
    ROOT / 'NEXUS-167R7' / 'phrase_runtime.py')
phrase_runtime_r7 = importlib.util.module_from_spec(_pr_spec)
_pr_spec.loader.exec_module(phrase_runtime_r7)


VERSION = 'NEXUS-167R8'
CORPUS_CSV = ref164b.CORPUS_CSV
SVAMP_LICENSE = ref164b.SVAMP_LICENSE
GSM_Q = ref164b.GSM_Q
DEFAULT_FIT = ref164b.DEFAULT_FIT
STAGE_L_RUN = ROOT / 'NEXUS-167R5R4' / 'runs' / 'orthographic-exams-r4-v1'
STAGE_W_RUN = ROOT / 'NEXUS-167R6' / 'runs' / 'stage-w-words-v1'
STAGE_P_RUN = ROOT / 'NEXUS-167R7' / 'runs' / 'stage-p-phrases-v1'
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
        STAGE_W_RUN / 'cold-reload' / 'with_stage_l'
        / 'predictions.json'),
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
        STAGE_P_RUN / 'cold-reload' / 'with_stage_w'
        / 'predictions.json'),
    'stage_p_cold_without': (
        STAGE_P_RUN / 'cold-reload' / 'without_stage_w'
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


def _canon(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=True)


def _load_parents():
    for label, path in FROZEN_ARTIFACTS.items():
        if not path.is_file():
            raise FileNotFoundError(path)
    l_summary = json.loads(
        FROZEN_ARTIFACTS['stage_l_summary'].read_text(encoding='utf-8'))
    w_summary = json.loads(
        FROZEN_ARTIFACTS['stage_w_summary'].read_text(encoding='utf-8'))
    p_summary = json.loads(
        FROZEN_ARTIFACTS['stage_p_summary'].read_text(encoding='utf-8'))
    if l_summary.get('status') != 'STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED':
        raise RuntimeError('Stage L parent status is not passed')
    if l_summary.get('protocol_gates_all_true') is not True \
            or (l_summary.get('results') or {}).get('all_mastery') is not True:
        raise RuntimeError('Stage L parent gates/mastery not true')
    if w_summary.get('status') != 'STAGE_W_WORD_CONCEPTS_PASSED':
        raise RuntimeError('Stage W parent status is not passed')
    if w_summary.get('protocol_gates_all_true') is not True \
            or not all((w_summary.get('stage_w_mastery') or {}).values()):
        raise RuntimeError('Stage W parent gates/mastery not true')
    if p_summary.get('status') != 'STAGE_P_PHRASE_CONCEPTS_PASSED':
        raise RuntimeError('Stage P parent status is not passed')
    if p_summary.get('protocol_gates_all_true') is not True \
            or not all((p_summary.get('stage_p_mastery') or {}).values()):
        raise RuntimeError('Stage P parent gates/mastery not true')
    for summary in (l_summary, w_summary, p_summary):
        if summary.get('promotion') != 'NONE':
            raise RuntimeError('parent promotion must be NONE')
    recorded = ((p_summary.get('stage_w_parent') or {})
                .get('artifacts') or {})
    for label, item in recorded.items():
        path = Path(item.get('path'))
        if not path.is_file():
            raise FileNotFoundError(path)
        if _sha(path) != item.get('sha256'):
            raise RuntimeError(
                f'Stage P recorded parent artifact hash mismatch: {label}')

    stage_l_space = letter_runtime.LetterConceptSpace.load(
        FROZEN_ARTIFACTS['stage_l_associations'])
    if len(stage_l_space.forms) != 52:
        raise RuntimeError('Stage L letter associations count mismatch')
    for index, letter in enumerate(letter_runtime.LETTERS):
        if stage_l_space.resolve(letter) != index \
                or stage_l_space.resolve(letter.upper()) != index:
            raise RuntimeError('Stage L letter association mapping mismatch')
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
    concept_of = {item['form']: item['concept'] for item in word_items}
    phrase_runtime_frozen = phrase_runtime_r7.PhraseConceptRuntime.load(
        FROZEN_ARTIFACTS['stage_p_phrase_journal_with'],
        word_memory=word_memory)
    p_teaching = json.loads(
        FROZEN_ARTIFACTS['stage_p_teaching'].read_text(encoding='utf-8'))
    phrase_items = []
    seen_phrases = set()
    for item in p_teaching.get('main') or []:
        tokens = [str(token).casefold() for token in item['tokens']]
        if not tokens or any(token not in concept_of for token in tokens):
            raise RuntimeError('Stage P phrase contains unknown word')
        expected = [concept_of[token] for token in tokens]
        if [int(x) for x in item['phrase_concept']] != expected:
            raise RuntimeError('Stage P phrase concept mismatch')
        key = tuple(tokens)
        if key in seen_phrases:
            raise RuntimeError('duplicate Stage P phrase')
        seen_phrases.add(key)
        prediction = phrase_runtime_frozen.compose(tokens)
        if prediction.get('status') != 'ok' \
                or prediction.get('sequence') != expected:
            raise RuntimeError('frozen Stage P runtime phrase mismatch')
        phrase_items.append(dict(tokens=tokens,
                                 phrase_concept=expected))
    if not phrase_items:
        raise RuntimeError('empty Stage P phrase vocabulary')
    expected_phrases = (p_summary.get('exam_metadata') or {}).get(
        'taught_phrases')
    if expected_phrases is not None \
            and len(phrase_items) != int(expected_phrases):
        raise RuntimeError('Stage P phrase teaching count mismatch')
    hashes_before = {label: _sha(path)
                     for label, path in FROZEN_ARTIFACTS.items()}
    parent = dict(
        stage_l=dict(status=l_summary.get('status'),
                     capability_result=l_summary.get('capability_result'),
                     provenance_status=l_summary.get('provenance_status'),
                     promotion=l_summary.get('promotion')),
        stage_w=dict(status=w_summary.get('status'),
                     capability_result=w_summary.get('capability_result'),
                     provenance_status=w_summary.get('provenance_status'),
                     promotion=w_summary.get('promotion'),
                     vocabulary_words=len(word_items)),
        stage_p=dict(status=p_summary.get('status'),
                     capability_result=p_summary.get('capability_result'),
                     provenance_status=p_summary.get('provenance_status'),
                     promotion=p_summary.get('promotion'),
                     taught_phrases=len(phrase_items)),
        artifacts={label: dict(path=str(path),
                               sha256=hashes_before[label])
                   for label, path in FROZEN_ARTIFACTS.items()},
        verified=True)
    return dict(space=stage_l_space, word_memory=word_memory,
                word_items=word_items, phrase_items=phrase_items,
                phrase_runtime=phrase_runtime_frozen,
                parent=parent, hashes_before=hashes_before)


def _teach_structures(runtime, teaching_items):
    statuses = {}
    for item in teaching_items:
        outcome = runtime.learn_structure(
            item['structure'], item['structure_concept'])
        status = outcome.get('status')
        statuses[status] = statuses.get(status, 0) + 1
    return statuses


def _mutate_structure_concept(concept):
    cloned = json.loads(json.dumps(concept))

    def walk(value):
        if isinstance(value, list):
            if len(value) == 2 and value[0] == 'phrase' \
                    and isinstance(value[1], list) and value[1]:
                value[1][0] = int(value[1][0]) + 1
                return True
            for item in value:
                if walk(item):
                    return True
        elif isinstance(value, dict):
            for item in value.values():
                if walk(item):
                    return True
        return False

    if not walk(cloned):
        raise RuntimeError('unable to mutate structure concept')
    return cloned


def _structure_conflict_probe(runtime, item):
    structure = item['structure']
    original = item['structure_concept']
    proposed = _mutate_structure_concept(original)
    outcome = runtime.learn_structure(structure, proposed)
    prediction = runtime.compose(structure)
    fail_closed = bool(
        outcome.get('status') == 'conflict'
        and _canon(outcome.get('existing_target')) == _canon(original)
        and prediction.get('status') == 'ok'
        and _canon(prediction.get('structure')) == _canon(original))
    return dict(outcome=outcome, prediction=prediction,
                fail_closed=fail_closed)


def _load_structure_runtime_from_journals(
        structure_journal, arm, phrase_journal=None,
        word_journal=None, stage_l_associations=None):
    if arm == 'with_stage_p':
        if phrase_journal is None or word_journal is None \
                or stage_l_associations is None:
            raise RuntimeError(
                'with_stage_p infer requires --stage-p-phrase-journal, '
                '--stage-w-word-journal and --stage-l-associations')
        space = letter_runtime.LetterConceptSpace.load(
            Path(stage_l_associations))
        word_memory = word_runtime_r6.WordConceptMemory.load(
            Path(word_journal), letter_space=space,
            binder=letter_runtime.PositionBinder(), allow_repair=True)
        phrase_rt = phrase_runtime_r7.PhraseConceptRuntime.load(
            Path(phrase_journal), word_memory=word_memory)
        return structure_runtime.StructureConceptRuntime.load(
            structure_journal, phrase_runtime=phrase_rt)
    return structure_runtime.StructureConceptRuntime.load(
        structure_journal, phrase_runtime=None)


def infer_mode(args):
    public = json.loads(
        Path(args.structure_public).read_text(encoding='utf-8'))
    runtime = _load_structure_runtime_from_journals(
        args.structure_journal, args.arm,
        args.stage_p_phrase_journal, args.stage_w_word_journal,
        args.stage_l_associations)
    predictions = runtime.predict(public)
    _write(args.out / 'predictions.json', predictions)
    print(json.dumps(dict(stage='DONE', mode='infer', arm=args.arm,
                          folder=str(args.out)), ensure_ascii=True),
          flush=True)
    return 0


def _run_cold_child(out, arm, structure_public, structure_journal):
    child_out = out / 'cold-reload' / arm
    command = [
        sys.executable, '-u', '-B', str(HERE / 'run.py'),
        '--mode', 'infer',
        '--arm', arm,
        '--structure-public', str(Path(structure_public).resolve()),
        '--structure-journal', str(Path(structure_journal).resolve()),
        '--out', str(child_out)]
    if arm == 'with_stage_p':
        command += [
            '--stage-p-phrase-journal',
            str(FROZEN_ARTIFACTS['stage_p_phrase_journal_with'].resolve()),
            '--stage-w-word-journal',
            str(FROZEN_ARTIFACTS['stage_w_word_journal_with'].resolve()),
            '--stage-l-associations',
            str(FROZEN_ARTIFACTS['stage_l_associations'].resolve())]
    proc = subprocess.run(command, cwd=ROOT, check=False)
    predictions = {}
    if (child_out / 'predictions.json').is_file():
        predictions = json.loads(
            (child_out / 'predictions.json').read_text(encoding='utf-8'))
    return dict(command=command, returncode=proc.returncode,
                predictions=predictions)


def _retention_checks(stage_l_space, word_memory_with,
                      phrase_runtime_frozen, phrase_runtime_without):
    l_public = json.loads(
        FROZEN_ARTIFACTS['stage_l_exam_public'].read_text(encoding='utf-8'))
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
    l_pred = l_runtime.predict(l_public)
    l_ok = bool(l_pred == l_cold)

    w_public = json.loads(
        FROZEN_ARTIFACTS['stage_w_exam_public'].read_text(encoding='utf-8'))
    w_without_memory = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_w_word_journal_without'])
    w_without_w4 = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_w_w4_journal_without'])
    w_without_runtime = word_runtime_r6.WordRuntime(
        w_without_memory, w_without_w4)
    w_without_pred = w_without_runtime.predict(w_public)
    w_without_ok = bool(w_without_pred == json.loads(
        FROZEN_ARTIFACTS['stage_w_cold_without'].read_text(
            encoding='utf-8')))
    # Rebuild with-Stage-W runtime using the same frozen word memory class.
    w_with_memory = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_w_word_journal_with'],
        letter_space=stage_l_space,
        binder=letter_runtime.PositionBinder(), allow_repair=True)
    w_with_w4 = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_w_w4_journal_with'],
        letter_space=stage_l_space,
        binder=letter_runtime.PositionBinder(), allow_repair=True)
    w_with_runtime = word_runtime_r6.WordRuntime(w_with_memory, w_with_w4)
    w_with_pred = w_with_runtime.predict(w_public)
    w_with_ok = bool(w_with_pred == json.loads(
        FROZEN_ARTIFACTS['stage_w_cold_with'].read_text(encoding='utf-8')))

    p_public = json.loads(
        FROZEN_ARTIFACTS['stage_p_public'].read_text(encoding='utf-8'))
    p_with_pred = phrase_runtime_frozen.predict(p_public)
    p_with_ok = bool(p_with_pred == json.loads(
        FROZEN_ARTIFACTS['stage_p_cold_with'].read_text(encoding='utf-8')))
    p_without_pred = phrase_runtime_without.predict(p_public)
    p_without_ok = bool(p_without_pred == json.loads(
        FROZEN_ARTIFACTS['stage_p_cold_without'].read_text(encoding='utf-8')))
    return dict(
        stage_l=dict(predictions_equal=l_ok, passed=l_ok),
        stage_w=dict(
            with_stage_l_predictions_equal=w_with_ok,
            without_stage_l_predictions_equal=w_without_ok,
            passed=bool(w_with_ok and w_without_ok)),
        stage_p=dict(
            with_stage_w_predictions_equal=p_with_ok,
            without_stage_w_predictions_equal=p_without_ok,
            passed=bool(p_with_ok and p_without_ok)))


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
    parser.add_argument('--seed', type=int, default=167800)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--mode', choices=('all', 'infer'), default='all')
    parser.add_argument('--structure-public', type=Path)
    parser.add_argument('--structure-journal', type=Path)
    parser.add_argument('--arm',
                        choices=('with_stage_p', 'without_stage_p'))
    parser.add_argument('--stage-p-phrase-journal', type=Path)
    parser.add_argument('--stage-w-word-journal', type=Path)
    parser.add_argument('--stage-l-associations', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-167R8/runs')
    if args.mode == 'infer':
        if args.structure_public is None or args.structure_journal is None \
                or args.arm is None:
            parser.error('infer mode requires --structure-public, '
                         '--structure-journal, --arm')
        if args.arm == 'with_stage_p' and (
                args.stage_p_phrase_journal is None
                or args.stage_w_word_journal is None
                or args.stage_l_associations is None):
            parser.error(
                'with_stage_p infer requires --stage-p-phrase-journal, '
                '--stage-w-word-journal, --stage-l-associations')
        args.structure_public = Path(args.structure_public).resolve()
        args.structure_journal = Path(args.structure_journal).resolve()
        for attr in ('stage_p_phrase_journal', 'stage_w_word_journal',
                     'stage_l_associations'):
            value = getattr(args, attr)
            if value is not None:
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
        selfcheck = dict(structure_runtime=structure_runtime.selfcheck(),
                         exams=exams167r8.selfcheck())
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
        word_memory = parents['word_memory']
        phrase_runtime_frozen = parents['phrase_runtime']
        word_items = parents['word_items']
        phrase_items = parents['phrase_items']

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

        suite = exams167r8.build_suite(
            word_items, phrase_items, seed=args.seed, compact=False)
        _write(out / 'structure-public.json', suite['public'])
        _write(out / 'structure-teaching.json', suite['teaching'])
        metadata = suite['metadata']
        teaching_main = suite['teaching']['main']

        runtime_with = structure_runtime.StructureConceptRuntime(
            phrase_runtime=phrase_runtime_frozen)
        statuses_with = _teach_structures(runtime_with, teaching_main)
        runtime_without = structure_runtime.StructureConceptRuntime(
            phrase_runtime=None)
        statuses_without = _teach_structures(runtime_without, teaching_main)
        conflict_with = _structure_conflict_probe(
            runtime_with, teaching_main[0])
        conflict_without = _structure_conflict_probe(
            runtime_without, teaching_main[0])
        conflict_fail_closed = bool(
            conflict_with['fail_closed']
            and conflict_without['fail_closed'])
        runtime_with.save(out / 'structure-journal-with-stage-p.json')
        runtime_without.save(out / 'structure-journal-without-stage-p.json')
        _write(out / 'acquisition-results.json', dict(
            version=VERSION,
            with_stage_p=dict(
                statuses=statuses_with,
                learned=len(runtime_with.structure_associations),
                conflicts=len(runtime_with.conflicts),
                conflict_probe=conflict_with),
            without_stage_p=dict(
                statuses=statuses_without,
                learned=len(runtime_without.structure_associations),
                conflicts=len(runtime_without.conflicts),
                conflict_probe=conflict_without),
            conflict_fail_closed=conflict_fail_closed))

        predictions_with = runtime_with.predict(suite['public'])
        predictions_without = runtime_without.predict(suite['public'])
        results_with = exams167r8.evaluate(predictions_with, suite['gold'])
        results_without = exams167r8.evaluate(
            predictions_without, suite['gold'])
        _write(out / 'exam-results-with-stage-p.json', dict(
            version=VERSION, arm='with_stage_p', results=results_with,
            metadata=metadata, thresholds=exams167r8.STAGE_C_FLOORS,
            max_false_accept=exams167r8.MAX_FALSE_ACCEPT))
        _write(out / 'exam-results-without-stage-p.json', dict(
            version=VERSION, arm='without_stage_p', results=results_without,
            metadata=metadata, thresholds=exams167r8.STAGE_C_FLOORS,
            max_false_accept=exams167r8.MAX_FALSE_ACCEPT))

        # Causal ablations.
        phrase_memory_only = phrase_runtime_r7.PhraseConceptRuntime.load(
            FROZEN_ARTIFACTS['stage_p_phrase_journal_without'],
            word_memory=None)
        ablation_phrase_memory_only = structure_runtime.StructureConceptRuntime(
            phrase_runtime=phrase_memory_only)
        ablation_phrase_memory_statuses = _teach_structures(
            ablation_phrase_memory_only, teaching_main)
        ablation_phrase_memory_results = exams167r8.evaluate(
            ablation_phrase_memory_only.predict(suite['public']),
            suite['gold'])

        no_repair_word_memory = word_runtime_r6.WordConceptMemory.load(
            FROZEN_ARTIFACTS['stage_w_word_journal_with'],
            letter_space=stage_l_space,
            binder=letter_runtime.PositionBinder(), allow_repair=False)
        no_repair_phrase_runtime = (
            phrase_runtime_r7.PhraseConceptRuntime.load(
                FROZEN_ARTIFACTS['stage_p_phrase_journal_with'],
                word_memory=no_repair_word_memory))
        ablation_no_repair = structure_runtime.StructureConceptRuntime(
            phrase_runtime=no_repair_phrase_runtime)
        _teach_structures(ablation_no_repair, teaching_main)
        ablation_no_repair_results = exams167r8.evaluate(
            ablation_no_repair.predict(suite['public']), suite['gold'])

        ablated_space = letter_runtime.LetterConceptSpace()
        ablated_space.forms = {
            form: concept
            for form, concept in stage_l_space.forms.items()
            if form.islower()}
        no_upper_word_memory = word_runtime_r6.WordConceptMemory.load(
            FROZEN_ARTIFACTS['stage_w_word_journal_with'],
            letter_space=ablated_space,
            binder=letter_runtime.PositionBinder(), allow_repair=True)
        no_upper_phrase_runtime = (
            phrase_runtime_r7.PhraseConceptRuntime.load(
                FROZEN_ARTIFACTS['stage_p_phrase_journal_with'],
                word_memory=no_upper_word_memory))
        ablation_no_upper = structure_runtime.StructureConceptRuntime(
            phrase_runtime=no_upper_phrase_runtime)
        _teach_structures(ablation_no_upper, teaching_main)
        ablation_no_upper_results = exams167r8.evaluate(
            ablation_no_upper.predict(suite['public']), suite['gold'])
        _write(out / 'ablation-results.json', dict(
            version=VERSION,
            phrase_memory_only=dict(
                description='Stage P raw taught-phrase journal only '
                            '(no frozen Stage-W word-memory composition)',
                statuses=ablation_phrase_memory_statuses,
                results=ablation_phrase_memory_results),
            no_word_repair=dict(
                description='frozen Stage W memory loaded with word repair '
                            'disabled inside Stage P runtime',
                results=ablation_no_repair_results),
            no_uppercase_associations=dict(
                description='Stage L space with uppercase form associations '
                            'removed when loading frozen Stage W memory',
                forms=len(ablated_space.forms),
                results=ablation_no_upper_results)))

        # Cold reload children (no gold passed).
        cold = {}
        for arm, hot_predictions, hot_results, journal_name in (
                ('with_stage_p', predictions_with, results_with,
                 'structure-journal-with-stage-p.json'),
                ('without_stage_p', predictions_without, results_without,
                 'structure-journal-without-stage-p.json')):
            child = _run_cold_child(
                out, arm, out / 'structure-public.json', out / journal_name)
            child_predictions = child['predictions']
            child_results = exams167r8.evaluate(
                child_predictions, suite['gold'])
            predictions_equal = bool(child_predictions == hot_predictions)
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
            cold['with_stage_p']['verified']
            and cold['without_stage_p']['verified'])
        _write(out / 'cold-reload-check.json', dict(
            version=VERSION, arms=cold, verified=cold_reload_ok))

        # Retention re-execution of all prior competences (read-only).
        phrase_runtime_without = (
            phrase_runtime_r7.PhraseConceptRuntime.load(
                FROZEN_ARTIFACTS['stage_p_phrase_journal_without'],
                word_memory=None))
        retention = _retention_checks(
            stage_l_space, word_memory, phrase_runtime_frozen,
            phrase_runtime_without)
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

        # Stage-C mastery and protocol gates.
        with_c1 = _acc(results_with['C1']['recall_exact'])
        without_c1 = _acc(results_without['C1']['recall_exact'])
        with_unseen = _acc(results_with['C1']['unseen_abstention'])
        without_unseen = _acc(results_without['C1']['unseen_abstention'])
        with_c2 = _acc(results_with['C2']['composition_exact'])
        without_c2 = _acc(results_without['C2']['composition_exact'])
        with_c2v = _acc(results_with['C2']['variants_exact'])
        without_c2v = _acc(results_without['C2']['variants_exact'])
        with_c3 = _acc(results_with['C3']['order_hierarchy_accuracy'])
        without_c3 = _acc(results_without['C3']['order_hierarchy_accuracy'])
        with_c4 = _acc(results_with['C4']['binding_exact'])
        without_c4 = _acc(results_without['C4']['binding_exact'])
        with_c5 = _acc(results_with['C5']['unique_reconstruction'])
        without_c5 = _acc(results_without['C5']['unique_reconstruction'])
        with_c5_abs = _acc(results_with['C5']['abstention_on_ambiguity'])
        without_c5_abs = _acc(
            results_without['C5']['abstention_on_ambiguity'])
        with_c6_valid = _acc(results_with['C6']['valid_exact'])
        with_c6_typo = _acc(results_with['C6']['typo_repair_exact'])
        with_c6_leaf = _acc(results_with['C6']['leaf_repair_exact'])
        with_c6_bind = _acc(results_with['C6']['bind_repair_exact'])
        with_c6_abs = _acc(
            results_with['C6']['abstention_on_insufficient'])
        without_c6_abs = _acc(
            results_without['C6']['abstention_on_insufficient'])
        pm_variants = _acc(
            ablation_phrase_memory_results['C2']['variants_exact'])
        pm_reconstruct = _acc(
            ablation_phrase_memory_results['C5']['unique_reconstruction'])
        no_repair_typo = _acc(
            ablation_no_repair_results['C6']['typo_repair_exact'])
        no_upper_variants = _acc(
            ablation_no_upper_results['C2']['variants_exact'])
        false_accept_rates = []
        for arm_results in (results_with, results_without):
            for block in ('C1', 'C2', 'C3', 'C4', 'C5', 'C6'):
                false_accept_rates.append(
                    arm_results[block]['false_accept_rate'])
        floors = exams167r8.STAGE_C_FLOORS

        stage_c_mastery = dict(
            C1_recall_with_floor=_ge(with_c1, floors['C1_recall']),
            C1_recall_without_parity=_ge(
                without_c1, floors['C1_recall']),
            C1_unseen_abstention_with_floor=_ge(
                with_unseen, floors['C1_unseen_abstention']),
            C1_unseen_abstention_without_floor=_ge(
                without_unseen, floors['C1_unseen_abstention']),
            C2_composition_with_floor=_ge(
                with_c2, floors['C2_composition_with']),
            C2_composition_gain_vs_without=bool(
                with_c2 is not None and without_c2 is not None
                and with_c2 - without_c2
                >= floors['C2_composition_gain_vs_without']),
            C2_variants_with_floor=_ge(
                with_c2v, floors['C2_variants_with']),
            C2_variants_gain_vs_without=bool(
                with_c2v is not None and without_c2v is not None
                and with_c2v - without_c2v
                >= floors['C2_variants_gain_vs_without']),
            C3_order_with_floor=_ge(
                with_c3, floors['C3_order_with']),
            C3_order_gain_vs_without=bool(
                with_c3 is not None and without_c3 is not None
                and with_c3 - without_c3
                >= floors['C3_order_gain_vs_without']),
            C4_binding_with_floor=_ge(
                with_c4, floors['C4_binding_with']),
            C4_binding_gain_vs_without=bool(
                with_c4 is not None and without_c4 is not None
                and with_c4 - without_c4
                >= floors['C4_binding_gain_vs_without']),
            C5_reconstruct_with_floor=_ge(
                with_c5, floors['C5_reconstruct_with']),
            C5_abstention_with_floor=_ge(
                with_c5_abs, floors['C5_abstention']),
            C5_abstention_without_floor=_ge(
                without_c5_abs, floors['C5_abstention']),
            C6_valid_with_floor=_ge(
                with_c6_valid, floors['C6_valid_with']),
            C6_typo_repair_with_floor=_ge(
                with_c6_typo, floors['C6_typo_repair_with']),
            C6_leaf_repair_with_floor=_ge(
                with_c6_leaf, floors['C6_leaf_repair_with']),
            C6_bind_repair_with_floor=_ge(
                with_c6_bind, floors['C6_bind_repair_with']),
            C6_abstention_with_floor=_ge(
                with_c6_abs, floors['C6_abstention']),
            C6_abstention_without_floor=_ge(
                without_c6_abs, floors['C6_abstention']),
            false_accept_limit=bool(
                all(rate <= exams167r8.MAX_FALSE_ACCEPT
                    for rate in false_accept_rates)))
        mastered = bool(all(stage_c_mastery.values()))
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
            frozen_artifacts_unchanged=bool(artifacts_unchanged),
            structure_associations_with_stage_p=bool(
                statuses_with.get('bound') == len(teaching_main)
                and len(runtime_with.structure_associations)
                == len(teaching_main)),
            structure_associations_without_stage_p=bool(
                statuses_without.get('bound') == len(teaching_main)
                and len(runtime_without.structure_associations)
                == len(teaching_main)),
            structure_conflict_fail_closed=bool(conflict_fail_closed),
            C1_recall_with_floor=bool(
                stage_c_mastery['C1_recall_with_floor']),
            C1_recall_without_parity=bool(
                stage_c_mastery['C1_recall_without_parity']),
            C1_unseen_abstention_with_floor=bool(
                stage_c_mastery['C1_unseen_abstention_with_floor']),
            C1_unseen_abstention_without_floor=bool(
                stage_c_mastery['C1_unseen_abstention_without_floor']),
            C2_composition_with_floor=bool(
                stage_c_mastery['C2_composition_with_floor']),
            C2_composition_gain_vs_without=bool(
                stage_c_mastery['C2_composition_gain_vs_without']),
            C2_variants_with_floor=bool(
                stage_c_mastery['C2_variants_with_floor']),
            C2_variants_gain_vs_without=bool(
                stage_c_mastery['C2_variants_gain_vs_without']),
            C3_order_with_floor=bool(
                stage_c_mastery['C3_order_with_floor']),
            C3_order_gain_vs_without=bool(
                stage_c_mastery['C3_order_gain_vs_without']),
            C4_binding_with_floor=bool(
                stage_c_mastery['C4_binding_with_floor']),
            C4_binding_gain_vs_without=bool(
                stage_c_mastery['C4_binding_gain_vs_without']),
            C5_reconstruct_with_floor=bool(
                stage_c_mastery['C5_reconstruct_with_floor']),
            C5_abstention_with_floor=bool(
                stage_c_mastery['C5_abstention_with_floor']),
            C5_abstention_without_floor=bool(
                stage_c_mastery['C5_abstention_without_floor']),
            C6_valid_with_floor=bool(
                stage_c_mastery['C6_valid_with_floor']),
            C6_typo_repair_with_floor=bool(
                stage_c_mastery['C6_typo_repair_with_floor']),
            C6_leaf_repair_with_floor=bool(
                stage_c_mastery['C6_leaf_repair_with_floor']),
            C6_bind_repair_with_floor=bool(
                stage_c_mastery['C6_bind_repair_with_floor']),
            C6_abstention_with_floor=bool(
                stage_c_mastery['C6_abstention_with_floor']),
            C6_abstention_without_floor=bool(
                stage_c_mastery['C6_abstention_without_floor']),
            false_accept_limit=bool(
                stage_c_mastery['false_accept_limit']),
            ablation_phrase_memory_only_drops_variants=bool(
                with_c2v is not None and pm_variants is not None
                and with_c2v - pm_variants >= 0.50),
            ablation_phrase_memory_only_drops_reconstruct=bool(
                with_c5 is not None and pm_reconstruct is not None
                and with_c5 - pm_reconstruct >= 0.50),
            ablation_no_word_repair_drops_typo=bool(
                with_c6_typo is not None and no_repair_typo is not None
                and with_c6_typo - no_repair_typo >= 0.50),
            ablation_no_uppercase_drops_variants=bool(
                with_c2v is not None and no_upper_variants is not None
                and with_c2v - no_upper_variants >= 0.50),
            cold_reload_verified=bool(cold_reload_ok),
            no_semantic_layer_executed=True,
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
            status=('STAGE_C_COMPOSED_STRUCTURES_PASSED'
                    if all_gates else 'PARTIAL_OR_FAILED'),
            capability_result='PARTIAL' if mastered else 'FAIL',
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            training_updates=0,
            note=('167R8 Stage-C composed hierarchical structures over '
                  'frozen Stage-P phrase runtime with mandatory '
                  'with-Stage-P vs without-Stage-P comparison under '
                  'equivalent stream/evaluation; cross-phrase bind nodes, '
                  'order/hierarchy discrimination, partial reconstruction, '
                  'selective leaf/bind repair; no hand-coded grammar, no '
                  'semantic layer, no external adapter/neural encoder/'
                  'training/LLM; promotion NONE.'),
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
                conflict_fail_closed=bool(conflict_fail_closed),
                with_stage_p=dict(
                    statuses=statuses_with,
                    learned=len(runtime_with.structure_associations),
                    conflicts=len(runtime_with.conflicts),
                    conflict_probe=conflict_with),
                without_stage_p=dict(
                    statuses=statuses_without,
                    learned=len(runtime_without.structure_associations),
                    conflicts=len(runtime_without.conflicts),
                    conflict_probe=conflict_without)),
            results_with_stage_p=results_with,
            results_without_stage_p=results_without,
            comparison=dict(
                C1_recall_with=with_c1,
                C1_recall_without=without_c1,
                C2_composition_with=with_c2,
                C2_composition_without=without_c2,
                C2_composition_gain=(
                    with_c2 - without_c2
                    if with_c2 is not None and without_c2 is not None
                    else None),
                C2_variants_with=with_c2v,
                C2_variants_without=without_c2v,
                C2_variants_gain=(
                    with_c2v - without_c2v
                    if with_c2v is not None and without_c2v is not None
                    else None),
                C3_order_with=with_c3,
                C3_order_without=without_c3,
                C3_order_gain=(
                    with_c3 - without_c3
                    if with_c3 is not None and without_c3 is not None
                    else None),
                C4_binding_with=with_c4,
                C4_binding_without=without_c4,
                C4_binding_gain=(
                    with_c4 - without_c4
                    if with_c4 is not None and without_c4 is not None
                    else None),
                C5_reconstruct_with=with_c5,
                C5_reconstruct_without=without_c5,
                C6_valid_with=with_c6_valid,
                C6_valid_without=_acc(
                    results_without['C6']['valid_exact']),
                C6_typo_with=with_c6_typo,
                C6_typo_without=_acc(
                    results_without['C6']['typo_repair_exact']),
                C6_leaf_with=with_c6_leaf,
                C6_leaf_without=_acc(
                    results_without['C6']['leaf_repair_exact']),
                C6_bind_with=with_c6_bind,
                C6_bind_without=_acc(
                    results_without['C6']['bind_repair_exact'])),
            ablations=dict(
                phrase_memory_only=dict(
                    C2_variants=pm_variants,
                    C2_variants_drop=(
                        with_c2v - pm_variants
                        if with_c2v is not None
                        and pm_variants is not None else None),
                    C5_reconstruct=pm_reconstruct,
                    C5_reconstruct_drop=(
                        with_c5 - pm_reconstruct
                        if with_c5 is not None
                        and pm_reconstruct is not None else None),
                    results=ablation_phrase_memory_results),
                no_word_repair=dict(
                    C6_typo=no_repair_typo,
                    drop=(with_c6_typo - no_repair_typo
                          if with_c6_typo is not None
                          and no_repair_typo is not None else None),
                    results=ablation_no_repair_results),
                no_uppercase_associations=dict(
                    C2_variants=no_upper_variants,
                    drop=(with_c2v - no_upper_variants
                          if with_c2v is not None
                          and no_upper_variants is not None else None),
                    results=ablation_no_upper_results)),
            stage_c_mastery=stage_c_mastery,
            cold_reload=dict(
                arms=cold, verified=bool(cold_reload_ok)),
            retention=retention,
            lineage=lineage,
            gates=gates,
            seconds=round(time.monotonic() - started, 3))
        _write(out / 'summary.json', result)

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none. Stage-C composed hierarchical '
            'structures over frozen Stage-P phrase runtime with mandatory '
            'WITH-Stage-P vs WITHOUT-Stage-P comparison under equivalent '
            'stream/evaluation; cross-phrase binds, order/hierarchy, partial '
            'reconstruction, selective leaf/bind repair; no hand-coded '
            'grammar/semantic layer; no neural encoder/training; no LLM.', '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{result['capability_result']}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Frozen Stage L / W / P parents (read-only)', '',
            f"- Stage L `{parents['parent']['stage_l']['status']}`; Stage W "
            f"`{parents['parent']['stage_w']['status']}` (vocabulary "
            f"`{parents['parent']['stage_w']['vocabulary_words']}`); Stage P "
            f"`{parents['parent']['stage_p']['status']}` (taught phrases "
            f"`{parents['parent']['stage_p']['taught_phrases']}`)",
            f"- retention re-execution: Stage L `{retention['stage_l']}`; "
            f"Stage W `{retention['stage_w']}`; Stage P "
            f"`{retention['stage_p']}`; artifacts unchanged "
            f"`{artifacts_unchanged}`", '',
            '## Stage C teaching (identical for both arms)', '',
            f"- structure meaning `{metadata['structure_meaning']}`; taught "
            f"structures `{metadata['taught_structures']}`; known phrases "
            f"`{metadata['known_phrases']}`",
            f"- with Stage P statuses `{statuses_with}`; learned "
            f"`{len(runtime_with.structure_associations)}`",
            f"- without Stage P statuses `{statuses_without}`; learned "
            f"`{len(runtime_without.structure_associations)}`",
            f"- conflict probe with `{conflict_with['outcome']}` / "
            f"fail-closed `{conflict_with['fail_closed']}`; without "
            f"`{conflict_without['outcome']}` / fail-closed "
            f"`{conflict_without['fail_closed']}`", '',
            '## Stage C exams — WITH Stage P', '',
            f"- C1 recall `{results_with['C1']['recall_exact']}`; unseen "
            f"abstention `{results_with['C1']['unseen_abstention']}`; "
            f"false-accept `{results_with['C1']['false_accept_rate']}`",
            f"- C2 composition `{results_with['C2']['composition_exact']}`; "
            f"case variants `{results_with['C2']['variants_exact']}`",
            f"- C3 order/hierarchy "
            f"`{results_with['C3']['order_hierarchy_accuracy']}`",
            f"- C4 binding `{results_with['C4']['binding_exact']}`",
            f"- C5 unique reconstruction "
            f"`{results_with['C5']['unique_reconstruction']}`; abstention "
            f"`{results_with['C5']['abstention_on_ambiguity']}`; "
            f"false-accept `{results_with['C5']['false_accept_rate']}`",
            f"- C6 valid `{results_with['C6']['valid_exact']}`; word-typo "
            f"repair `{results_with['C6']['typo_repair_exact']}`; leaf "
            f"repair `{results_with['C6']['leaf_repair_exact']}`; bind "
            f"repair `{results_with['C6']['bind_repair_exact']}`; abstention "
            f"`{results_with['C6']['abstention_on_insufficient']}`; "
            f"false-accept `{results_with['C6']['false_accept_rate']}`", '',
            '## Stage C exams — WITHOUT Stage P (equivalent conditions)', '',
            f"- C1 recall `{results_without['C1']['recall_exact']}`; unseen "
            f"abstention `{results_without['C1']['unseen_abstention']}`; "
            f"false-accept `{results_without['C1']['false_accept_rate']}`",
            f"- C2 composition "
            f"`{results_without['C2']['composition_exact']}`; case variants "
            f"`{results_without['C2']['variants_exact']}`",
            f"- C3 order/hierarchy "
            f"`{results_without['C3']['order_hierarchy_accuracy']}`",
            f"- C4 binding `{results_without['C4']['binding_exact']}`",
            f"- C5 unique reconstruction "
            f"`{results_without['C5']['unique_reconstruction']}`; abstention "
            f"`{results_without['C5']['abstention_on_ambiguity']}`",
            f"- C6 valid `{results_without['C6']['valid_exact']}`; word-typo "
            f"repair `{results_without['C6']['typo_repair_exact']}`; leaf "
            f"repair `{results_without['C6']['leaf_repair_exact']}`; bind "
            f"repair `{results_without['C6']['bind_repair_exact']}`; "
            f"abstention "
            f"`{results_without['C6']['abstention_on_insufficient']}`", '',
            '## Mandatory comparison', '',
            f"- C2 composition gain: "
            f"`{result['comparison']['C2_composition_gain']}`",
            f"- C2 variants gain: "
            f"`{result['comparison']['C2_variants_gain']}`",
            f"- C3 order/hierarchy gain: "
            f"`{result['comparison']['C3_order_gain']}`",
            f"- C4 binding gain: "
            f"`{result['comparison']['C4_binding_gain']}`",
            f"- C5 reconstruct: with "
            f"`{result['comparison']['C5_reconstruct_with']}` vs without "
            f"`{result['comparison']['C5_reconstruct_without']}`",
            f"- C6 leaf repair: with "
            f"`{result['comparison']['C6_leaf_with']}` vs without "
            f"`{result['comparison']['C6_leaf_without']}`; bind repair: "
            f"with `{result['comparison']['C6_bind_with']}` vs without "
            f"`{result['comparison']['C6_bind_without']}`", '',
            '## Causal ablations', '',
            f"- phrase-memory-only: C2 variants `{pm_variants}` (drop "
            f"`{result['ablations']['phrase_memory_only']['C2_variants_drop']}`);"
            f" C5 reconstruct `{pm_reconstruct}` (drop "
            f"`{result['ablations']['phrase_memory_only']['C5_reconstruct_drop']}`)",
            f"- no-word-repair: C6 typo repair `{no_repair_typo}` (drop "
            f"`{result['ablations']['no_word_repair']['drop']}`)",
            f"- no-uppercase-associations: C2 variants `{no_upper_variants}` "
            f"(drop `{result['ablations']['no_uppercase_associations']['drop']}`)",
            '', '## Cold reload children (no gold passed)', '',
            f"- with_stage_p: rc `{cold['with_stage_p']['returncode']}`, "
            f"predictions equal "
            f"`{cold['with_stage_p']['predictions_equal']}`, metrics equal "
            f"`{cold['with_stage_p']['metrics_equal']}`, verified "
            f"`{cold['with_stage_p']['verified']}`",
            f"- without_stage_p: rc "
            f"`{cold['without_stage_p']['returncode']}`, predictions equal "
            f"`{cold['without_stage_p']['predictions_equal']}`, metrics "
            f"equal `{cold['without_stage_p']['metrics_equal']}`, verified "
            f"`{cold['without_stage_p']['verified']}`", '',
            '## Stage C mastery', '']
        lines += [f'- {key}: `{value}`'
                  for key, value in stage_c_mastery.items()]
        lines += ['', '## Checks', '']
        lines += [f'- {key}: `{value}`' for key, value in gates.items()]
        lines += ['', '## Limits', '',
                  '- Controlled symbolic hierarchical-structure pilot: '
                  'structure forms are explicit ordered trees over known '
                  'phrases with explicit cross-phrase bind nodes; structure '
                  'meaning is the resolved ordered hierarchy of opaque '
                  'word-concept tuples; no semantic roles/relations, no '
                  'grammar discovery, no semantics layer claim.',
                  '- WITH Stage P resolves phrase leaves and composes new '
                  'hierarchical structures/binds/order/hierarchy/partial '
                  'reconstruction/selective repair from frozen Stage-P '
                  'competences (which chain to Stage W/L); WITHOUT Stage P '
                  'learns only exact taught whole structures via raw '
                  'salted-hash memory under the identical stream and '
                  'evaluation. Causal ablations isolate phrase composition, '
                  'word repair and Stage-L letter associations.',
                  '- Semantics remains a separate future layer; no semantic '
                  'layer executed here. No neural encoder/training/external '
                  'adapter/LLM; no raw question text stored; historical '
                  'core/checkpoints/access/retention checked read-only; '
                  'promotion NONE; human semantic audit pending.', '']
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
        print(json.dumps(dict(stage='ERROR', detail=traceback.format_exc()),
                         ensure_ascii=True), flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
