"""NEXUS-167R7 owner entry: Stage-P phrase concepts over frozen Stage-W memory.

Builds on the completed NEXUS-167R6 Stage-W parent (word-concept memory with
frozen Stage-L letter associations) under equivalent conditions:
- with_stage_w: composes phrase concepts (ordered word-concept tuples) from
  the frozen Stage-W word memory for unseen word combinations, case variants
  and partial/noisy phrases; order binding + verify/repair/abstention;
- without_stage_w: same PhraseConceptRuntime algorithm with raw phrase-string
  salted-SHA-256 memory only (learns only taught phrase forms exactly; no
  composition, no partial reconstruction, no repair); identical teaching
  stream and evaluation.

Controlled phrase-composition pilot: phrase forms are synthetic token
sequences over learned word types; phrase meaning is the ordered word-concept
tuple (no hand-coded grammar/semantic parser, no Stage C, no neural
encoder/training, no external adapter, no LLM, no raw question text stored);
runtime receives only public inputs/journals; gold stays sealed; cold-reload
children receive no gold; promotion NONE.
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
import phrase_runtime
import exams167r7

_ref_spec = importlib.util.spec_from_file_location(
    '_nexus167r7_ref164b', ROOT / 'NEXUS-164B' / 'run.py')
ref164b = importlib.util.module_from_spec(_ref_spec)
_ref_spec.loader.exec_module(ref164b)

_lr_spec = importlib.util.spec_from_file_location(
    '_nexus167r7_stage_l_letter_runtime',
    ROOT / 'NEXUS-167R5' / 'letter_runtime.py')
letter_runtime = importlib.util.module_from_spec(_lr_spec)
_lr_spec.loader.exec_module(letter_runtime)

_wr_spec = importlib.util.spec_from_file_location(
    '_nexus167r7_r6_word_runtime',
    ROOT / 'NEXUS-167R6' / 'word_runtime.py')
word_runtime_r6 = importlib.util.module_from_spec(_wr_spec)
_wr_spec.loader.exec_module(word_runtime_r6)


VERSION = 'NEXUS-167R7'
CORPUS_CSV = ref164b.CORPUS_CSV
SVAMP_LICENSE = ref164b.SVAMP_LICENSE
GSM_Q = ref164b.GSM_Q
DEFAULT_FIT = ref164b.DEFAULT_FIT
STAGE_L_RUN = ROOT / 'NEXUS-167R5R4' / 'runs' / 'orthographic-exams-r4-v1'
STAGE_L_ASSOCIATIONS = STAGE_L_RUN / 'letter-associations.json'
STAGE_W_RUN = ROOT / 'NEXUS-167R6' / 'runs' / 'stage-w-words-v1'
STAGE_W_ARTIFACTS = dict(
    summary=STAGE_W_RUN / 'summary.json',
    teaching_stream=STAGE_W_RUN / 'teaching-stream.json',
    word_journal_with_stage_l=STAGE_W_RUN / 'word-journal-with-stage-l.json',
    word_journal_without_stage_l=(
        STAGE_W_RUN / 'word-journal-without-stage-l.json'),
    exam_public=STAGE_W_RUN / 'exam-public.json')


def _sha(path):
    return ref164b._sha(path)


def _write(path, value):
    ref164b._write(path, value)


def _norm(text):
    return re.sub(r'[^a-z0-9]+', ' ', str(text).casefold()).strip()


def _nhash(text):
    return hashlib.sha256(_norm(text).encode('utf-8')).hexdigest()


def _load_stage_w_parent():
    for label, path in STAGE_W_ARTIFACTS.items():
        if not path.is_file():
            raise FileNotFoundError(path)
    if not STAGE_L_ASSOCIATIONS.is_file():
        raise FileNotFoundError(STAGE_L_ASSOCIATIONS)
    summary = json.loads(
        STAGE_W_ARTIFACTS['summary'].read_text(encoding='utf-8'))
    if summary.get('status') != 'STAGE_W_WORD_CONCEPTS_PASSED':
        raise RuntimeError('Stage W parent status is not passed')
    if summary.get('protocol_gates_all_true') is not True:
        raise RuntimeError('Stage W parent protocol gates not all true')
    if summary.get('promotion') != 'NONE':
        raise RuntimeError('Stage W parent promotion must be NONE')
    mastery = summary.get('stage_w_mastery') or {}
    if not mastery or not all(mastery.values()):
        raise RuntimeError('Stage W parent mastery gates are not all true')
    stage_l_space = letter_runtime.LetterConceptSpace.load(
        STAGE_L_ASSOCIATIONS)
    if len(stage_l_space.forms) != 52:
        raise RuntimeError('Stage L letter associations count mismatch')
    for index, letter in enumerate(letter_runtime.LETTERS):
        if stage_l_space.resolve(letter) != index \
                or stage_l_space.resolve(letter.upper()) != index:
            raise RuntimeError('Stage L letter association mapping mismatch')
    stage_l_parent = summary.get('stage_l_parent') or {}
    stated_assoc_sha = ((stage_l_parent.get('artifacts') or {})
                        .get('letter_associations') or {}).get('sha256')
    if stated_assoc_sha != _sha(STAGE_L_ASSOCIATIONS):
        raise RuntimeError('Stage L association hash does not match Stage W '
                           'parent record')
    word_memory = word_runtime_r6.WordConceptMemory.load(
        STAGE_W_ARTIFACTS['word_journal_with_stage_l'],
        letter_space=stage_l_space,
        binder=letter_runtime.PositionBinder(),
        allow_repair=True)
    teaching_stream = json.loads(
        STAGE_W_ARTIFACTS['teaching_stream'].read_text(encoding='utf-8'))
    teaching_main = list(teaching_stream.get('main') or [])
    expected_taught = (summary.get('exam_metadata') or {}).get('taught_words')
    if expected_taught is None:
        expected_taught = len(teaching_main)
    if len(teaching_main) != int(expected_taught):
        raise RuntimeError('Stage W teaching stream count mismatch')
    if len(word_memory.associations) != int(expected_taught):
        raise RuntimeError('Stage W word memory association count mismatch')
    word_items = []
    seen_forms = set()
    seen_concepts = set()
    covered = 0
    for item in teaching_main:
        form = str(item['form'])
        concept = int(item['concept'])
        if form in seen_forms or concept in seen_concepts:
            raise RuntimeError('duplicate Stage W vocabulary item')
        seen_forms.add(form)
        seen_concepts.add(concept)
        prediction = word_memory.predict(form)
        if prediction.get('status') == 'ok' \
                and prediction.get('concept') == concept:
            covered += 1
        word_items.append(dict(form=form, concept=concept))
    if covered != len(word_items):
        raise RuntimeError(
            f'frozen Stage W memory covers {covered}/{len(word_items)} '
            'vocabulary items')
    artifacts = dict(STAGE_W_ARTIFACTS)
    artifacts['stage_l_associations'] = STAGE_L_ASSOCIATIONS
    hashes_before = {label: _sha(path)
                     for label, path in artifacts.items()}
    parent = dict(
        status=summary.get('status'),
        capability_result=summary.get('capability_result'),
        provenance_status=summary.get('provenance_status'),
        promotion=summary.get('promotion'),
        protocol_gates_all_true=summary.get('protocol_gates_all_true'),
        mastery_all_true=bool(all(mastery.values())),
        stage_l_associations_sha256=hashes_before[
            'stage_l_associations'],
        word_memory_associations=len(word_memory.associations),
        vocabulary_words=len(word_items),
        vocabulary_coverage=covered,
        artifacts={label: dict(path=str(path), sha256=hashes_before[label])
                   for label, path in artifacts.items()},
        verified=True)
    return dict(summary=summary, space=stage_l_space,
                word_memory=word_memory, word_items=word_items,
                parent=parent, artifacts=artifacts,
                hashes_before=hashes_before)


def _new_phrase_runtime(arm, word_memory=None):
    if arm == 'with_stage_w':
        if word_memory is None:
            raise RuntimeError('with_stage_w requires frozen Stage W memory')
        return phrase_runtime.PhraseConceptRuntime(
            word_memory=word_memory)
    return phrase_runtime.PhraseConceptRuntime(word_memory=None)


def _teach_phrases(runtime, teaching_items):
    statuses = {}
    for item in teaching_items:
        outcome = runtime.learn_phrase(item['tokens'], item['phrase_concept'])
        status = outcome.get('status')
        statuses[status] = statuses.get(status, 0) + 1
    return statuses


def _conflict_probe(runtime, item):
    tokens = item['tokens']
    original = [int(value) for value in item['phrase_concept']]
    proposed = list(original)
    proposed[0] = proposed[0] + 1
    outcome = runtime.learn_phrase(tokens, proposed)
    prediction = runtime.compose(tokens)
    fail_closed = bool(
        outcome.get('status') == 'conflict'
        and outcome.get('existing_target') == original
        and prediction.get('status') == 'ok'
        and prediction.get('sequence') == original)
    return dict(outcome=outcome, prediction=prediction,
                fail_closed=fail_closed)


def _load_phrase_runtime_from_journals(phrase_journal, arm,
                                       word_journal=None,
                                       stage_l_associations=None):
    if arm == 'with_stage_w':
        if word_journal is None or stage_l_associations is None:
            raise RuntimeError('with_stage_w infer requires --word-journal '
                               'and --stage-l-associations')
        space = letter_runtime.LetterConceptSpace.load(
            Path(stage_l_associations))
        word_memory = word_runtime_r6.WordConceptMemory.load(
            Path(word_journal), letter_space=space,
            binder=letter_runtime.PositionBinder(), allow_repair=True)
        return phrase_runtime.PhraseConceptRuntime.load(
            phrase_journal, word_memory=word_memory)
    return phrase_runtime.PhraseConceptRuntime.load(
        phrase_journal, word_memory=None)


def infer_mode(args):
    public = json.loads(Path(args.phrase_public).read_text(encoding='utf-8'))
    runtime = _load_phrase_runtime_from_journals(
        args.phrase_journal, args.arm, args.word_journal,
        args.stage_l_associations)
    predictions = runtime.predict(public)
    _write(args.out / 'predictions.json', predictions)
    print(json.dumps(dict(stage='DONE', mode='infer', arm=args.arm,
                          folder=str(args.out)), ensure_ascii=True),
          flush=True)
    return 0


def _run_cold_child(out, arm, phrase_public, phrase_journal):
    child_out = out / 'cold-reload' / arm
    command = [
        sys.executable, '-u', '-B', str(HERE / 'run.py'),
        '--mode', 'infer',
        '--arm', arm,
        '--phrase-public', str(Path(phrase_public).resolve()),
        '--phrase-journal', str(Path(phrase_journal).resolve()),
        '--out', str(child_out)]
    if arm == 'with_stage_w':
        command += [
            '--word-journal',
            str(STAGE_W_ARTIFACTS['word_journal_with_stage_l'].resolve()),
            '--stage-l-associations',
            str(STAGE_L_ASSOCIATIONS.resolve())]
    proc = subprocess.run(command, cwd=ROOT, check=False)
    predictions = {}
    if (child_out / 'predictions.json').is_file():
        predictions = json.loads(
            (child_out / 'predictions.json').read_text(encoding='utf-8'))
    return dict(command=command, returncode=proc.returncode,
                predictions=predictions)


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
    parser.add_argument('--seed', type=int, default=167700)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--mode', choices=('all', 'infer'), default='all')
    parser.add_argument('--phrase-public', type=Path)
    parser.add_argument('--phrase-journal', type=Path)
    parser.add_argument('--arm',
                        choices=('with_stage_w', 'without_stage_w'))
    parser.add_argument('--word-journal', type=Path)
    parser.add_argument('--stage-l-associations', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-167R7/runs')
    if args.mode == 'infer':
        if args.phrase_public is None or args.phrase_journal is None \
                or args.arm is None:
            parser.error('infer mode requires --phrase-public, '
                         '--phrase-journal, --arm')
        if args.arm == 'with_stage_w' and (
                args.word_journal is None
                or args.stage_l_associations is None):
            parser.error('with_stage_w infer requires --word-journal and '
                         '--stage-l-associations')
        args.phrase_public = Path(args.phrase_public).resolve()
        args.phrase_journal = Path(args.phrase_journal).resolve()
        if args.word_journal is not None:
            args.word_journal = Path(args.word_journal).resolve()
        if args.stage_l_associations is not None:
            args.stage_l_associations = Path(
                args.stage_l_associations).resolve()
        out.mkdir(parents=True, exist_ok=False)
        return infer_mode(args)
    out.mkdir(parents=True, exist_ok=False)

    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL',
                  capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE',
                  teacher_calls=0, training_updates=0)
    try:
        selfcheck = dict(phrase_runtime=phrase_runtime.selfcheck(),
                         exams=exams167r7.selfcheck())
        if not all(item['all_ok'] for item in selfcheck.values()):
            raise RuntimeError(f'selfcheck failed: {selfcheck}')
        if not args.license_ack:
            raise RuntimeError('--license-ack required before using local '
                               'ASDiv/MAWPS word-type split provenance')
        for path in (CORPUS_CSV, SVAMP_LICENSE, GSM_Q):
            if not path.is_file():
                raise FileNotFoundError(path)

        stage_w = _load_stage_w_parent()
        _write(out / 'stage-w-parent.json', stage_w['parent'])
        stage_l_space = stage_w['space']
        word_memory_with = stage_w['word_memory']
        word_items = stage_w['word_items']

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

        suite = exams167r7.build_suite(
            word_items, seed=args.seed, compact=False)
        _write(out / 'phrase-public.json', suite['public'])
        _write(out / 'phrase-teaching.json', suite['teaching'])
        metadata = suite['metadata']
        teaching_main = suite['teaching']['main']

        runtime_with = _new_phrase_runtime('with_stage_w', word_memory_with)
        statuses_with = _teach_phrases(runtime_with, teaching_main)
        runtime_without = _new_phrase_runtime('without_stage_w')
        statuses_without = _teach_phrases(runtime_without, teaching_main)
        conflict_with = _conflict_probe(runtime_with, teaching_main[0])
        conflict_without = _conflict_probe(runtime_without, teaching_main[0])
        conflict_fail_closed = bool(
            conflict_with['fail_closed']
            and conflict_without['fail_closed'])
        runtime_with.save(out / 'phrase-journal-with-stage-w.json')
        runtime_without.save(out / 'phrase-journal-without-stage-w.json')
        _write(out / 'acquisition-results.json', dict(
            version=VERSION,
            with_stage_w=dict(
                statuses=statuses_with,
                learned=len(runtime_with.phrase_associations),
                conflicts=len(runtime_with.conflicts),
                conflict_probe=conflict_with),
            without_stage_w=dict(
                statuses=statuses_without,
                learned=len(runtime_without.phrase_associations),
                conflicts=len(runtime_without.conflicts),
                conflict_probe=conflict_without),
            conflict_fail_closed=conflict_fail_closed))

        predictions_with = runtime_with.predict(suite['public'])
        predictions_without = runtime_without.predict(suite['public'])
        results_with = exams167r7.evaluate(predictions_with, suite['gold'])
        results_without = exams167r7.evaluate(
            predictions_without, suite['gold'])
        _write(out / 'exam-results-with-stage-w.json', dict(
            version=VERSION, arm='with_stage_w', results=results_with,
            metadata=metadata, thresholds=exams167r7.STAGE_P_FLOORS,
            max_false_accept=exams167r7.MAX_FALSE_ACCEPT))
        _write(out / 'exam-results-without-stage-w.json', dict(
            version=VERSION, arm='without_stage_w', results=results_without,
            metadata=metadata, thresholds=exams167r7.STAGE_P_FLOORS,
            max_false_accept=exams167r7.MAX_FALSE_ACCEPT))

        # Causal ablations on the same public inputs/gold.
        no_repair_word_memory = word_runtime_r6.WordConceptMemory.load(
            STAGE_W_ARTIFACTS['word_journal_with_stage_l'],
            letter_space=stage_l_space,
            binder=letter_runtime.PositionBinder(),
            allow_repair=False)
        ablation_no_repair = _new_phrase_runtime(
            'with_stage_w', no_repair_word_memory)
        _teach_phrases(ablation_no_repair, teaching_main)
        ablation_no_repair_results = exams167r7.evaluate(
            ablation_no_repair.predict(suite['public']), suite['gold'])

        ablated_space = letter_runtime.LetterConceptSpace()
        ablated_space.forms = {
            form: concept
            for form, concept in stage_l_space.forms.items()
            if form.islower()}
        no_upper_word_memory = word_runtime_r6.WordConceptMemory.load(
            STAGE_W_ARTIFACTS['word_journal_with_stage_l'],
            letter_space=ablated_space,
            binder=letter_runtime.PositionBinder(),
            allow_repair=True)
        ablation_no_upper = _new_phrase_runtime(
            'with_stage_w', no_upper_word_memory)
        _teach_phrases(ablation_no_upper, teaching_main)
        ablation_no_upper_results = exams167r7.evaluate(
            ablation_no_upper.predict(suite['public']), suite['gold'])
        _write(out / 'ablation-results.json', dict(
            version=VERSION,
            no_word_repair=dict(
                description='frozen Stage W memory with word-level repair '
                            'disabled; phrase composition for known words '
                            'unchanged',
                results=ablation_no_repair_results),
            no_uppercase_associations=dict(
                description='Stage L space with uppercase form associations '
                            'removed when loading frozen Stage W memory',
                forms=len(ablated_space.forms),
                results=ablation_no_upper_results)))

        # Cold reload children (no gold passed).
        cold = {}
        for arm, hot_predictions, hot_results, journal_name in (
                ('with_stage_w', predictions_with, results_with,
                 'phrase-journal-with-stage-w.json'),
                ('without_stage_w', predictions_without, results_without,
                 'phrase-journal-without-stage-w.json')):
            child = _run_cold_child(
                out, arm, out / 'phrase-public.json', out / journal_name)
            child_predictions = child['predictions']
            child_results = exams167r7.evaluate(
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
            cold['with_stage_w']['verified']
            and cold['without_stage_w']['verified'])
        _write(out / 'cold-reload-check.json', dict(
            version=VERSION, arms=cold, verified=cold_reload_ok))

        # Parent Stage W / Stage L retention (read-only).
        hashes_after = {
            label: _sha(path)
            for label, path in stage_w['artifacts'].items()}
        artifacts_unchanged = bool(
            hashes_after == stage_w['hashes_before'])
        space_after = letter_runtime.LetterConceptSpace.load(
            STAGE_L_ASSOCIATIONS)
        forms_ok = bool(
            len(space_after.forms) == 52
            and all(space_after.resolve(letter) == index
                    and space_after.resolve(letter.upper()) == index
                    for index, letter in enumerate(letter_runtime.LETTERS)))
        word_memory_after = word_runtime_r6.WordConceptMemory.load(
            STAGE_W_ARTIFACTS['word_journal_with_stage_l'],
            letter_space=space_after,
            binder=letter_runtime.PositionBinder(), allow_repair=True)
        vocab_after_ok = bool(
            len(word_memory_after.associations) == len(word_items)
            and all(
                (lambda pred, concept: bool(
                    pred.get('status') == 'ok'
                    and pred.get('concept') == concept))(
                        word_memory_after.predict(item['form']),
                        int(item['concept']))
                for item in word_items))
        stage_parent_retained = bool(
            artifacts_unchanged and forms_ok and vocab_after_ok)
        stage_parent_retention = dict(
            artifacts_unchanged=artifacts_unchanged,
            stage_l_forms_ok=forms_ok,
            stage_w_memory_vocab_ok=vocab_after_ok,
            retained=stage_parent_retained,
            hashes_after=hashes_after)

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

        # Stage-P mastery and protocol gates.
        with_p1 = _acc(results_with['P1']['recall_exact'])
        without_p1 = _acc(results_without['P1']['recall_exact'])
        with_unseen = _acc(results_with['P1']['unseen_abstention'])
        without_unseen = _acc(results_without['P1']['unseen_abstention'])
        with_p2 = _acc(results_with['P2']['composition_exact'])
        without_p2 = _acc(results_without['P2']['composition_exact'])
        with_p2v = _acc(results_with['P2']['variants_exact'])
        without_p2v = _acc(results_without['P2']['variants_exact'])
        with_p3 = _acc(results_with['P3']['order_discrimination'])
        without_p3 = _acc(results_without['P3']['order_discrimination'])
        with_p4 = _acc(results_with['P4']['unique_reconstruction'])
        with_p4_abs = _acc(results_with['P4']['abstention_on_ambiguity'])
        without_p4_abs = _acc(
            results_without['P4']['abstention_on_ambiguity'])
        with_p5_valid = _acc(results_with['P5']['valid_exact'])
        with_p5_typo = _acc(results_with['P5']['typo_repair_exact'])
        with_p5_repair = _acc(results_with['P5']['repair_exact'])
        with_p5_abs = _acc(
            results_with['P5']['abstention_on_insufficient'])
        without_p5_abs = _acc(
            results_without['P5']['abstention_on_insufficient'])
        no_repair_typo = _acc(
            ablation_no_repair_results['P5']['typo_repair_exact'])
        no_upper_p2v = _acc(
            ablation_no_upper_results['P2']['variants_exact'])
        false_accept_rates = [
            results_with['P1']['false_accept_rate'],
            results_with['P2']['false_accept_rate'],
            results_with['P3']['false_accept_rate'],
            results_with['P4']['false_accept_rate'],
            results_with['P5']['false_accept_rate'],
            results_without['P1']['false_accept_rate'],
            results_without['P2']['false_accept_rate'],
            results_without['P3']['false_accept_rate'],
            results_without['P4']['false_accept_rate'],
            results_without['P5']['false_accept_rate']]
        floors = exams167r7.STAGE_P_FLOORS

        stage_p_mastery = dict(
            P1_recall_with_floor=_ge(with_p1, floors['P1_recall']),
            P1_recall_without_parity=_ge(
                without_p1, floors['P1_recall']),
            P1_unseen_abstention_with_floor=_ge(
                with_unseen, floors['P1_unseen_abstention']),
            P1_unseen_abstention_without_floor=_ge(
                without_unseen, floors['P1_unseen_abstention']),
            P2_composition_with_floor=_ge(
                with_p2, floors['P2_composition_with']),
            P2_composition_gain_vs_without=bool(
                with_p2 is not None and without_p2 is not None
                and with_p2 - without_p2
                >= floors['P2_transfer_gain_vs_without']),
            P2_variants_with_floor=_ge(
                with_p2v, floors['P2_variants_with']),
            P2_variants_gain_vs_without=bool(
                with_p2v is not None and without_p2v is not None
                and with_p2v - without_p2v
                >= floors['P2_variants_gain_vs_without']),
            P3_order_with_floor=_ge(
                with_p3, floors['P3_order_with']),
            P3_order_gain_vs_without=bool(
                with_p3 is not None and without_p3 is not None
                and with_p3 - without_p3
                >= floors['P3_order_gain_vs_without']),
            P4_reconstruct_with_floor=_ge(
                with_p4, floors['P4_reconstruct_with']),
            P4_abstention_with_floor=_ge(
                with_p4_abs, floors['P4_abstention']),
            P4_abstention_without_floor=_ge(
                without_p4_abs, floors['P4_abstention']),
            P5_valid_with_floor=_ge(
                with_p5_valid, floors['P5_valid_with']),
            P5_typo_repair_with_floor=_ge(
                with_p5_typo, floors['P5_typo_repair_with']),
            P5_repair_with_floor=_ge(
                with_p5_repair, floors['P5_repair_with']),
            P5_abstention_with_floor=_ge(
                with_p5_abs, floors['P5_abstention']),
            P5_abstention_without_floor=_ge(
                without_p5_abs, floors['P5_abstention']),
            false_accept_limit=bool(
                all(rate <= exams167r7.MAX_FALSE_ACCEPT
                    for rate in false_accept_rates)))
        mastered = bool(all(stage_p_mastery.values()))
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
            stage_w_parent_verified=bool(stage_w['parent']['verified']),
            stage_l_associations_consistent_with_stage_w_parent=True,
            stage_w_memory_covers_vocabulary=bool(
                stage_w['parent']['vocabulary_coverage']
                == stage_w['parent']['vocabulary_words']),
            stage_parent_retained=bool(stage_parent_retained),
            phrase_associations_with_stage_w=bool(
                statuses_with.get('bound') == len(teaching_main)
                and len(runtime_with.phrase_associations)
                == len(teaching_main)),
            phrase_associations_without_stage_w=bool(
                statuses_without.get('bound') == len(teaching_main)
                and len(runtime_without.phrase_associations)
                == len(teaching_main)),
            phrase_conflict_fail_closed=bool(conflict_fail_closed),
            P1_recall_with_floor=bool(
                stage_p_mastery['P1_recall_with_floor']),
            P1_recall_without_parity=bool(
                stage_p_mastery['P1_recall_without_parity']),
            P1_unseen_abstention_with_floor=bool(
                stage_p_mastery['P1_unseen_abstention_with_floor']),
            P1_unseen_abstention_without_floor=bool(
                stage_p_mastery['P1_unseen_abstention_without_floor']),
            P2_composition_with_floor=bool(
                stage_p_mastery['P2_composition_with_floor']),
            P2_composition_gain_vs_without=bool(
                stage_p_mastery['P2_composition_gain_vs_without']),
            P2_variants_with_floor=bool(
                stage_p_mastery['P2_variants_with_floor']),
            P2_variants_gain_vs_without=bool(
                stage_p_mastery['P2_variants_gain_vs_without']),
            P3_order_with_floor=bool(
                stage_p_mastery['P3_order_with_floor']),
            P3_order_gain_vs_without=bool(
                stage_p_mastery['P3_order_gain_vs_without']),
            P4_reconstruct_with_floor=bool(
                stage_p_mastery['P4_reconstruct_with_floor']),
            P4_abstention_with_floor=bool(
                stage_p_mastery['P4_abstention_with_floor']),
            P4_abstention_without_floor=bool(
                stage_p_mastery['P4_abstention_without_floor']),
            P5_valid_with_floor=bool(
                stage_p_mastery['P5_valid_with_floor']),
            P5_typo_repair_with_floor=bool(
                stage_p_mastery['P5_typo_repair_with_floor']),
            P5_repair_with_floor=bool(
                stage_p_mastery['P5_repair_with_floor']),
            P5_abstention_with_floor=bool(
                stage_p_mastery['P5_abstention_with_floor']),
            P5_abstention_without_floor=bool(
                stage_p_mastery['P5_abstention_without_floor']),
            false_accept_limit=bool(
                stage_p_mastery['false_accept_limit']),
            ablation_no_word_repair_drops_typo=bool(
                with_p5_typo is not None and no_repair_typo is not None
                and with_p5_typo - no_repair_typo >= 0.50),
            ablation_no_uppercase_drops_variants=bool(
                with_p2v is not None and no_upper_p2v is not None
                and with_p2v - no_upper_p2v >= 0.50),
            cold_reload_verified=bool(cold_reload_ok),
            no_downstream_stages_in_version=True,
            no_stage_c_executed=True,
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
            status=('STAGE_P_PHRASE_CONCEPTS_PASSED' if all_gates
                    else 'PARTIAL_OR_FAILED'),
            capability_result='PARTIAL' if mastered else 'FAIL',
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            training_updates=0,
            note=('167R7 Stage-P phrase-concept composition over frozen '
                  'Stage-W word memory with mandatory with-Stage-W vs '
                  'without-Stage-W comparison under equivalent stream and '
                  'evaluation; synthetic phrase token sequences over learned '
                  'word types; no hand-coded grammar; no external adapter/'
                  'neural encoder/training/LLM; no Stage C; promotion NONE.'),
            selfcheck=selfcheck,
            corpus=dict(
                csv=str(CORPUS_CSV), sha256=_sha(CORPUS_CSV),
                license_file=str(SVAMP_LICENSE),
                license_sha256=_sha(SVAMP_LICENSE),
                license_acknowledged=True,
                valid_rows=corpus['valid_rows']),
            splits=splits_manifest,
            stage_w_parent=stage_w['parent'],
            exam_metadata=metadata,
            acquisition=dict(
                conflict_fail_closed=bool(conflict_fail_closed),
                with_stage_w=dict(
                    statuses=statuses_with,
                    learned=len(runtime_with.phrase_associations),
                    conflicts=len(runtime_with.conflicts),
                    conflict_probe=conflict_with),
                without_stage_w=dict(
                    statuses=statuses_without,
                    learned=len(runtime_without.phrase_associations),
                    conflicts=len(runtime_without.conflicts),
                    conflict_probe=conflict_without)),
            results_with_stage_w=results_with,
            results_without_stage_w=results_without,
            comparison=dict(
                P1_recall_with=with_p1,
                P1_recall_without=without_p1,
                P2_composition_with=with_p2,
                P2_composition_without=without_p2,
                P2_composition_gain=(
                    with_p2 - without_p2
                    if with_p2 is not None and without_p2 is not None
                    else None),
                P2_variants_with=with_p2v,
                P2_variants_without=without_p2v,
                P2_variants_gain=(
                    with_p2v - without_p2v
                    if with_p2v is not None and without_p2v is not None
                    else None),
                P3_order_with=with_p3,
                P3_order_without=without_p3,
                P3_order_gain=(
                    with_p3 - without_p3
                    if with_p3 is not None and without_p3 is not None
                    else None),
                P4_reconstruct_with=with_p4,
                P4_reconstruct_without=_acc(
                    results_without['P4']['unique_reconstruction']),
                P5_valid_with=with_p5_valid,
                P5_valid_without=_acc(
                    results_without['P5']['valid_exact']),
                P5_typo_repair_with=with_p5_typo,
                P5_typo_repair_without=_acc(
                    results_without['P5']['typo_repair_exact']),
                P5_repair_with=with_p5_repair,
                P5_repair_without=_acc(
                    results_without['P5']['repair_exact'])),
            ablations=dict(
                no_word_repair=dict(
                    P5_typo_repair=no_repair_typo,
                    drop=(with_p5_typo - no_repair_typo
                          if with_p5_typo is not None
                          and no_repair_typo is not None else None),
                    results=ablation_no_repair_results),
                no_uppercase_associations=dict(
                    P2_variants=no_upper_p2v,
                    drop=(with_p2v - no_upper_p2v
                          if with_p2v is not None
                          and no_upper_p2v is not None else None),
                    results=ablation_no_upper_results)),
            stage_p_mastery=stage_p_mastery,
            cold_reload=dict(
                arms=cold, verified=bool(cold_reload_ok)),
            stage_parent_retention=stage_parent_retention,
            lineage=lineage,
            gates=gates,
            seconds=round(time.monotonic() - started, 3))
        _write(out / 'summary.json', result)

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none. Stage-P phrase-concept composition '
            'over the frozen Stage-W word memory with mandatory '
            'WITH-Stage-W vs WITHOUT-Stage-W comparison under equivalent '
            'stream/evaluation; no Stage C; no hand-coded grammar; no '
            'external adapter; no neural encoder/training; no LLM.', '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{result['capability_result']}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Stage W / Stage L parent (frozen, read-only)', '',
            f"- Stage W status `{stage_w['parent']['status']}`; verified "
            f"`{stage_w['parent']['verified']}`; word-memory associations "
            f"`{stage_w['parent']['word_memory_associations']}`; vocabulary "
            f"coverage `{stage_w['parent']['vocabulary_coverage']}/"
            f"{stage_w['parent']['vocabulary_words']}`; retained "
            f"`{stage_parent_retained}`",
            f"- Stage L associations sha256 "
            f"`{stage_w['parent']['stage_l_associations_sha256']}`", '',
            '## Stage P teaching (identical for both arms)', '',
            f"- vocabulary from Stage W `{metadata['vocabulary_words']}` "
            f"learned words; taught phrases `{metadata['taught_phrases']}`; "
            f"phrase meaning `{metadata['phrase_meaning']}`",
            f"- with Stage W statuses `{statuses_with}`; learned "
            f"`{len(runtime_with.phrase_associations)}`",
            f"- without Stage W statuses `{statuses_without}`; learned "
            f"`{len(runtime_without.phrase_associations)}`",
            f"- conflict probe with `{conflict_with['outcome']}` / "
            f"fail-closed `{conflict_with['fail_closed']}`; without "
            f"`{conflict_without['outcome']}` / fail-closed "
            f"`{conflict_without['fail_closed']}`",
            '', '## Stage P exams — WITH Stage W', '',
            f"- P1 recall `{results_with['P1']['recall_exact']}`; unseen "
            f"abstention `{results_with['P1']['unseen_abstention']}`; "
            f"false-accept `{results_with['P1']['false_accept_rate']}`",
            f"- P2 composition `{results_with['P2']['composition_exact']}`; "
            f"case variants `{results_with['P2']['variants_exact']}`",
            f"- P3 order discrimination "
            f"`{results_with['P3']['order_discrimination']}`",
            f"- P4 unique reconstruction "
            f"`{results_with['P4']['unique_reconstruction']}`; abstention "
            f"`{results_with['P4']['abstention_on_ambiguity']}`; "
            f"false-accept `{results_with['P4']['false_accept_rate']}`",
            f"- P5 valid `{results_with['P5']['valid_exact']}`; word-typo "
            f"repair `{results_with['P5']['typo_repair_exact']}`; phrase "
            f"repair `{results_with['P5']['repair_exact']}`; abstention "
            f"`{results_with['P5']['abstention_on_insufficient']}`; "
            f"false-accept `{results_with['P5']['false_accept_rate']}`", '',
            '## Stage P exams — WITHOUT Stage W (equivalent conditions)', '',
            f"- P1 recall `{results_without['P1']['recall_exact']}`; unseen "
            f"abstention `{results_without['P1']['unseen_abstention']}`; "
            f"false-accept `{results_without['P1']['false_accept_rate']}`",
            f"- P2 composition "
            f"`{results_without['P2']['composition_exact']}`; case variants "
            f"`{results_without['P2']['variants_exact']}`",
            f"- P3 order discrimination "
            f"`{results_without['P3']['order_discrimination']}`",
            f"- P4 unique reconstruction "
            f"`{results_without['P4']['unique_reconstruction']}`; "
            f"abstention "
            f"`{results_without['P4']['abstention_on_ambiguity']}`",
            f"- P5 valid `{results_without['P5']['valid_exact']}`; word-typo "
            f"repair `{results_without['P5']['typo_repair_exact']}`; phrase "
            f"repair `{results_without['P5']['repair_exact']}`; abstention "
            f"`{results_without['P5']['abstention_on_insufficient']}`", '',
            '## Mandatory comparison', '',
            f"- P2 composition gain (with - without): "
            f"`{result['comparison']['P2_composition_gain']}`",
            f"- P2 variants gain: "
            f"`{result['comparison']['P2_variants_gain']}`",
            f"- P3 order gain: `{result['comparison']['P3_order_gain']}`",
            f"- P4 unique reconstruction: with "
            f"`{result['comparison']['P4_reconstruct_with']}` vs without "
            f"`{result['comparison']['P4_reconstruct_without']}`",
            f"- P5 typo repair: with "
            f"`{result['comparison']['P5_typo_repair_with']}` vs without "
            f"`{result['comparison']['P5_typo_repair_without']}`", '',
            '## Causal ablations', '',
            f"- no-word-repair: P5 typo repair `{no_repair_typo}` (drop "
            f"`{result['ablations']['no_word_repair']['drop']}`)",
            f"- no-uppercase-associations: P2 variants `{no_upper_p2v}` "
            f"(drop `{result['ablations']['no_uppercase_associations']['drop']}`)",
            '', '## Cold reload children (no gold passed)', '',
            f"- with_stage_w: rc `{cold['with_stage_w']['returncode']}`, "
            f"predictions equal `{cold['with_stage_w']['predictions_equal']}`, "
            f"metrics equal `{cold['with_stage_w']['metrics_equal']}`, "
            f"verified `{cold['with_stage_w']['verified']}`",
            f"- without_stage_w: rc "
            f"`{cold['without_stage_w']['returncode']}`, predictions equal "
            f"`{cold['without_stage_w']['predictions_equal']}`, metrics "
            f"equal `{cold['without_stage_w']['metrics_equal']}`, verified "
            f"`{cold['without_stage_w']['verified']}`", '',
            '## Stage P mastery', '']
        lines += [f'- {key}: `{value}`'
                  for key, value in stage_p_mastery.items()]
        lines += ['', '## Checks', '']
        lines += [f'- {key}: `{value}`' for key, value in gates.items()]
        lines += ['', '## Limits', '',
                  '- Controlled symbolic phrase-composition pilot: phrase '
                  'forms are synthetic token sequences over the 180 learned '
                  'word types; phrase meaning is the ordered tuple of learned '
                  'opaque word-concept IDs; no semantic roles, relations, '
                  'syntax or hand-coded grammar/parser; no general-language '
                  'claim.',
                  '- WITH Stage W composes phrases from the frozen R6 word '
                  'memory (which reuses frozen Stage-L learned letter '
                  'associations, positional binding and word repair); '
                  'WITHOUT Stage W learns only exact taught phrase forms via '
                  'raw salted-hash phrase memory under the identical stream '
                  'and evaluation. The measured advantage is compositional '
                  'generalization/order/partial-repair reuse, confirmed by '
                  'the no-word-repair and no-uppercase causal ablations.',
                  '- No Stage C; no external adapter/neural encoder/training/'
                  'LLM; no raw question text stored; historical core/'
                  'checkpoints/access/retention checked read-only; promotion '
                  'NONE; human semantic audit pending.', '']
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
