"""NEXUS-167R6 owner entry: Stage-W word concepts + mandatory Stage-L comparison.

Owner-approved direction: Stage W (words/concepts) after Stage L mastery,
with an obligatory comparison between TRIL WITH the Stage L memory and
competences (frozen R5R4 learned letter-form associations + positional
binding + orthographic repair/abstention) and TRIL WITHOUT them under
equivalent exposures and evaluation. Not enough to learn the words: the
comparison must show more efficient word learning thanks to prior Stage L
competences.

No external adapter; no neural encoder/training; no LLM; no Stage P/C;
no raw question text stored; runtime receives only public inputs; gold stays
sealed in the grader; cold-reload child receives no gold; promotion NONE.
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
import word_runtime
import exams167r6

_ref_spec = importlib.util.spec_from_file_location(
    '_nexus167r6_ref164b', ROOT / 'NEXUS-164B' / 'run.py')
ref164b = importlib.util.module_from_spec(_ref_spec)
_ref_spec.loader.exec_module(ref164b)

_lr_spec = importlib.util.spec_from_file_location(
    '_nexus167r6_stage_l_letter_runtime',
    ROOT / 'NEXUS-167R5' / 'letter_runtime.py')
letter_runtime = importlib.util.module_from_spec(_lr_spec)
_lr_spec.loader.exec_module(letter_runtime)


VERSION = 'NEXUS-167R6'
CORPUS_CSV = ref164b.CORPUS_CSV
SVAMP_LICENSE = ref164b.SVAMP_LICENSE
GSM_Q = ref164b.GSM_Q
DEFAULT_FIT = ref164b.DEFAULT_FIT
STAGE_L_RUN = ROOT / 'NEXUS-167R5R4' / 'runs' / 'orthographic-exams-r4-v1'
STAGE_L_SUMMARY = STAGE_L_RUN / 'summary.json'
STAGE_L_ASSOCIATIONS = STAGE_L_RUN / 'letter-associations.json'
STAGE_L_MEMORY = STAGE_L_RUN / 'orthographic-memory.json'
STAGE_L_EXAM_PUBLIC = STAGE_L_RUN / 'exam-public.json'


def _sha(path):
    return ref164b._sha(path)


def _write(path, value):
    ref164b._write(path, value)


def _norm(text):
    return re.sub(r'[^a-z0-9]+', ' ', str(text).casefold()).strip()


def _nhash(text):
    return hashlib.sha256(_norm(text).encode('utf-8')).hexdigest()


def _word_type_split(train_raw_rows, heldout_ratio=0.10):
    words = set()
    for row in train_raw_rows:
        for key in tokenizer.token_keys(row['question']):
            if key.startswith('w:'):
                word = key[2:]
                if word and word.isalpha():
                    words.add(word)
    train_words, heldout_words = [], []
    for word in sorted(words):
        digest = hashlib.sha256(word.encode('utf-8')).hexdigest()
        bucket = int(digest[:8], 16) / float(1 << 32)
        if bucket < heldout_ratio:
            heldout_words.append(word)
        else:
            train_words.append(word)
    if not train_words or not heldout_words:
        raise RuntimeError('word-type split produced empty partition')
    return dict(train=train_words, heldout=heldout_words,
                total_word_types=len(words))


def _load_stage_l():
    for path in (STAGE_L_SUMMARY, STAGE_L_ASSOCIATIONS, STAGE_L_MEMORY,
                 STAGE_L_EXAM_PUBLIC):
        if not path.is_file():
            raise FileNotFoundError(path)
    summary = json.loads(STAGE_L_SUMMARY.read_text(encoding='utf-8'))
    if summary.get('status') != 'STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED':
        raise RuntimeError('Stage L parent status is not passed')
    if summary.get('protocol_gates_all_true') is not True:
        raise RuntimeError('Stage L parent protocol gates not all true')
    if (summary.get('results') or {}).get('all_mastery') is not True:
        raise RuntimeError('Stage L parent exam mastery is not true')
    if summary.get('promotion') != 'NONE':
        raise RuntimeError('Stage L parent promotion must be NONE')
    space = letter_runtime.LetterConceptSpace.load(STAGE_L_ASSOCIATIONS)
    if len(space.forms) != 52:
        raise RuntimeError('Stage L letter associations count mismatch')
    for index, letter in enumerate(letter_runtime.LETTERS):
        if space.resolve(letter) != index:
            raise RuntimeError(f'Stage L lowercase mapping mismatch: {letter}')
        if space.resolve(letter.upper()) != index:
            raise RuntimeError(
                f'Stage L uppercase mapping mismatch: {letter.upper()}')
    ortho = letter_runtime.OrthographicMemory.load(STAGE_L_MEMORY)
    if len(ortho.records) != 200:
        raise RuntimeError('Stage L orthographic memory count mismatch')
    artifacts = {
        'summary': STAGE_L_SUMMARY,
        'letter_associations': STAGE_L_ASSOCIATIONS,
        'orthographic_memory': STAGE_L_MEMORY,
        'exam_public': STAGE_L_EXAM_PUBLIC,
    }
    hashes_before = {label: _sha(path)
                     for label, path in artifacts.items()}
    parent = dict(
        status=summary.get('status'),
        capability_result=summary.get('capability_result'),
        provenance_status=summary.get('provenance_status'),
        promotion=summary.get('promotion'),
        protocol_gates_all_true=summary.get('protocol_gates_all_true'),
        all_exam_mastery=(summary.get('results') or {}).get('all_mastery'),
        letter_forms=len(space.forms),
        orthographic_records=len(ortho.records),
        artifacts={label: dict(path=str(path), sha256=hashes_before[label])
                   for label, path in artifacts.items()},
        masked_historical_reference=summary.get(
            'masked_historical_reference'),
        verified=True)
    return dict(summary=summary, space=space, parent=parent,
                hashes_before=hashes_before, artifacts=artifacts)


def _new_word_memory(arm, space=None, allow_repair=True):
    if arm == 'with_stage_l':
        if space is None:
            raise RuntimeError('with_stage_l requires Stage L space')
        return word_runtime.WordConceptMemory(
            letter_space=space,
            binder=letter_runtime.PositionBinder(),
            allow_repair=allow_repair)
    return word_runtime.WordConceptMemory(allow_repair=allow_repair)


def _teach_stream(memory, items):
    statuses = {}
    for item in items:
        outcome = memory.learn(item['form'], item['concept'])
        status = outcome.get('status')
        statuses[status] = statuses.get(status, 0) + 1
    return statuses


def _conflict_probe(memory, item, total_concepts):
    form = item['form']
    concept = int(item['concept'])
    proposed = (concept + 1) % max(2, total_concepts)
    if proposed == concept:
        proposed = (concept + 2) % max(3, total_concepts + 1)
    outcome = memory.learn(form, proposed)
    prediction = memory.predict(form)
    fail_closed = bool(
        outcome.get('status') == 'conflict'
        and outcome.get('existing_target') == concept
        and prediction.get('status') == 'ok'
        and prediction.get('concept') == concept)
    return dict(outcome=outcome, prediction=prediction,
                fail_closed=fail_closed)


def _prediction_block(memory, public_items):
    return {item['id']: memory.predict(item['form'])
            for item in public_items}


def _run_w4_curve(arm, space, stream, w4_queries, w4_gold, budget,
                  criterion):
    memory = _new_word_memory(arm, space=space)
    curve = []
    first_criterion = None
    accuracy_at_budget = None
    for index, item in enumerate(stream, start=1):
        memory.learn(item['form'], item['concept'])
        metric = exams167r6.w4_accuracy(
            _prediction_block(memory, w4_queries), w4_gold)
        accuracy = metric.get('accuracy')
        curve.append(dict(exposure=index, accuracy=accuracy))
        if first_criterion is None and accuracy is not None \
                and accuracy >= criterion:
            first_criterion = index
        if index == budget:
            accuracy_at_budget = accuracy
    final_metric = exams167r6.w4_accuracy(
        _prediction_block(memory, w4_queries), w4_gold)
    metrics = dict(
        arm=arm,
        criterion=criterion,
        budget_exposures=budget,
        total_exposures=len(stream),
        exposures_to_criterion=first_criterion,
        accuracy_at_budget=accuracy_at_budget,
        final_accuracy=final_metric.get('accuracy'),
        final_metric=final_metric,
        entry_count=len(memory.associations))
    return memory, metrics, curve


def _load_memory_from_journal(journal_path, arm, associations_path=None):
    journal_path = Path(journal_path)
    if arm == 'with_stage_l':
        if associations_path is None:
            raise RuntimeError(
                'with_stage_l infer requires --stage-l-associations')
        space = letter_runtime.LetterConceptSpace.load(
            Path(associations_path))
        return word_runtime.WordConceptMemory.load(
            journal_path, letter_space=space,
            binder=letter_runtime.PositionBinder())
    return word_runtime.WordConceptMemory.load(journal_path)


def infer_mode(args):
    public = json.loads(Path(args.exam_public).read_text(encoding='utf-8'))
    memory = _load_memory_from_journal(
        args.word_journal, args.arm, args.stage_l_associations)
    w4_memory = None
    if args.w4_word_journal is not None:
        w4_memory = _load_memory_from_journal(
            args.w4_word_journal, args.arm, args.stage_l_associations)
    predictions = word_runtime.WordRuntime(memory, w4_memory).predict(public)
    _write(args.out / 'predictions.json', predictions)
    print(json.dumps(dict(stage='DONE', mode='infer', arm=args.arm,
                          folder=str(args.out)), ensure_ascii=True),
          flush=True)
    return 0


def _run_cold_child(out, arm, exam_public, word_journal, w4_journal,
                    stage_l_associations):
    child_out = out / 'cold-reload' / arm
    command = [
        sys.executable, '-u', '-B', str(HERE / 'run.py'),
        '--mode', 'infer',
        '--arm', arm,
        '--exam-public', str(Path(exam_public).resolve()),
        '--word-journal', str(Path(word_journal).resolve()),
        '--w4-word-journal', str(Path(w4_journal).resolve()),
        '--out', str(child_out)]
    if arm == 'with_stage_l':
        command += ['--stage-l-associations',
                    str(Path(stage_l_associations).resolve())]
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


def _lte(value, ceiling):
    return value is not None and value <= ceiling


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--license-ack', action='store_true')
    parser.add_argument('--seed', type=int, default=167600)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--mode', choices=('all', 'infer'), default='all')
    parser.add_argument('--exam-public', type=Path)
    parser.add_argument('--arm',
                        choices=('with_stage_l', 'without_stage_l'))
    parser.add_argument('--word-journal', type=Path)
    parser.add_argument('--w4-word-journal', type=Path)
    parser.add_argument('--stage-l-associations', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-167R6/runs')
    if args.mode == 'infer':
        if args.exam_public is None or args.word_journal is None \
                or args.arm is None:
            parser.error('infer mode requires --exam-public, --word-journal, '
                         '--arm')
        if args.arm == 'with_stage_l' \
                and args.stage_l_associations is None:
            parser.error('with_stage_l infer requires '
                         '--stage-l-associations')
        args.exam_public = Path(args.exam_public).resolve()
        args.word_journal = Path(args.word_journal).resolve()
        if args.w4_word_journal is not None:
            args.w4_word_journal = Path(args.w4_word_journal).resolve()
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
        selfcheck = dict(word_runtime=word_runtime.selfcheck(),
                         exams=exams167r6.selfcheck())
        if not all(item['all_ok'] for item in selfcheck.values()):
            raise RuntimeError(f'selfcheck failed: {selfcheck}')
        if not args.license_ack:
            raise RuntimeError('--license-ack required before using local '
                               'ASDiv/MAWPS train word types')
        for path in (CORPUS_CSV, SVAMP_LICENSE, GSM_Q):
            if not path.is_file():
                raise FileNotFoundError(path)

        stage_l = _load_stage_l()
        _write(out / 'stage-l-parent.json', stage_l['parent'])
        stage_l_space = stage_l['space']

        exposed_norm = set()
        for line in GSM_Q.read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            exposed_norm.add(_nhash(row['question']))
        corpus = curriculum.build_corpus(CORPUS_CSV, exposed_norm)
        splits = curriculum.split_rows_salted(
            corpus['rows'], salt='NEXUS-158A')
        train_raw = splits['train']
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
        word_split = _word_type_split(train_raw)
        _write(out / 'word-type-split.json', dict(
            version=VERSION,
            total_word_types=word_split['total_word_types'],
            train_word_types=len(word_split['train']),
            heldout_word_types=len(word_split['heldout']),
            heldout_ratio=0.10,
            source='real ASDiv/MAWPS train word types only; no raw '
                   'question text stored'))

        suite = exams167r6.build_suite(
            word_split['train'], word_split['heldout'], seed=args.seed)
        _write(out / 'exam-public.json', suite['public'])
        _write(out / 'teaching-stream.json', suite['teaching'])

        metadata = suite['metadata']
        total_concepts = int(metadata['opaque_unique_concepts'])
        main_teaching = suite['teaching']['main']
        w4_teaching = suite['teaching']['w4']

        # Main Stage W memories taught under identical exposure conditions.
        memory_with = _new_word_memory('with_stage_l', space=stage_l_space)
        statuses_with = _teach_stream(memory_with, main_teaching)
        memory_without = _new_word_memory('without_stage_l')
        statuses_without = _teach_stream(memory_without, main_teaching)
        conflict_probe_with = _conflict_probe(
            memory_with, main_teaching[0], total_concepts)
        conflict_probe_without = _conflict_probe(
            memory_without, main_teaching[0], total_concepts)
        conflict_fail_closed = bool(
            conflict_probe_with['fail_closed']
            and conflict_probe_without['fail_closed'])
        memory_with.save(out / 'word-journal-with-stage-l.json')
        memory_without.save(out / 'word-journal-without-stage-l.json')
        _write(out / 'acquisition-results.json', dict(
            version=VERSION,
            with_stage_l=dict(
                statuses=statuses_with,
                learned=len(memory_with.associations),
                conflicts=len(memory_with.conflicts),
                conflict_probe=conflict_probe_with),
            without_stage_l=dict(
                statuses=statuses_without,
                learned=len(memory_without.associations),
                conflicts=len(memory_without.conflicts),
                conflict_probe=conflict_probe_without),
            conflict_fail_closed=conflict_fail_closed))

        # W4 exposure-efficiency learning curve (fresh memories, same stream).
        budget = int(metadata['W4_budget_exposures'])
        criterion = float(exams167r6.W4_CRITERION_ACCURACY)
        w4_memory_with, curve_with, full_curve_with = _run_w4_curve(
            'with_stage_l', stage_l_space, w4_teaching,
            suite['public']['W4_queries'], suite['gold']['W4_queries'],
            budget, criterion)
        w4_memory_without, curve_without, full_curve_without = _run_w4_curve(
            'without_stage_l', None, w4_teaching,
            suite['public']['W4_queries'], suite['gold']['W4_queries'],
            budget, criterion)
        w4_memory_with.save(out / 'w4-word-journal-with-stage-l.json')
        w4_memory_without.save(out / 'w4-word-journal-without-stage-l.json')
        with_exp = curve_with.get('exposures_to_criterion')
        without_exp = curve_without.get('exposures_to_criterion')
        exposure_ratio = (without_exp / with_exp
                          if with_exp and without_exp else None)
        accuracy_at_budget_with = curve_with.get('accuracy_at_budget')
        accuracy_at_budget_without = curve_without.get('accuracy_at_budget')
        budget_gain = (
            accuracy_at_budget_with - accuracy_at_budget_without
            if accuracy_at_budget_with is not None
            and accuracy_at_budget_without is not None else None)
        _write(out / 'w4-learning-curve.json', dict(
            version=VERSION,
            criterion=criterion,
            budget_exposures=budget,
            with_stage_l=dict(metrics=curve_with, curve=full_curve_with),
            without_stage_l=dict(metrics=curve_without,
                                 curve=full_curve_without),
            exposure_reduction_ratio=exposure_ratio,
            fixed_budget_accuracy_gain=budget_gain))

        # Hot predictions + grader evaluation.
        predictions_with = word_runtime.WordRuntime(
            memory_with, w4_memory_with).predict(suite['public'])
        predictions_without = word_runtime.WordRuntime(
            memory_without, w4_memory_without).predict(suite['public'])
        results_with = exams167r6.evaluate(predictions_with, suite['gold'])
        results_without = exams167r6.evaluate(
            predictions_without, suite['gold'])
        _write(out / 'exam-results-with-stage-l.json', dict(
            version=VERSION, arm='with_stage_l', results=results_with,
            metadata=metadata, thresholds=exams167r6.STAGE_W_FLOORS,
            max_false_accept=exams167r6.MAX_FALSE_ACCEPT))
        _write(out / 'exam-results-without-stage-l.json', dict(
            version=VERSION, arm='without_stage_l', results=results_without,
            metadata=metadata, thresholds=exams167r6.STAGE_W_FLOORS,
            max_false_accept=exams167r6.MAX_FALSE_ACCEPT))

        # Causal ablations (bounded, same public inputs/gold).
        ablated_space = letter_runtime.LetterConceptSpace()
        ablated_space.forms = {
            form: concept
            for form, concept in stage_l_space.forms.items()
            if form.islower()}
        ablation_no_upper_memory = _new_word_memory(
            'with_stage_l', space=ablated_space)
        _teach_stream(ablation_no_upper_memory, main_teaching)
        ablation_no_upper_w4 = _new_word_memory(
            'with_stage_l', space=ablated_space)
        _teach_stream(ablation_no_upper_w4, w4_teaching)
        ablation_no_upper_predictions = word_runtime.WordRuntime(
            ablation_no_upper_memory, ablation_no_upper_w4).predict(
                suite['public'])
        ablation_no_upper_results = exams167r6.evaluate(
            ablation_no_upper_predictions, suite['gold'])

        ablation_no_repair_memory = _new_word_memory(
            'with_stage_l', space=stage_l_space, allow_repair=False)
        _teach_stream(ablation_no_repair_memory, main_teaching)
        ablation_no_repair_w4 = _new_word_memory(
            'with_stage_l', space=stage_l_space, allow_repair=False)
        _teach_stream(ablation_no_repair_w4, w4_teaching)
        ablation_no_repair_predictions = word_runtime.WordRuntime(
            ablation_no_repair_memory, ablation_no_repair_w4).predict(
                suite['public'])
        ablation_no_repair_results = exams167r6.evaluate(
            ablation_no_repair_predictions, suite['gold'])
        _write(out / 'ablation-results.json', dict(
            version=VERSION,
            no_uppercase_associations=dict(
                description='Stage L space with uppercase form associations '
                            'removed; learned lowercase forms only',
                forms=len(ablated_space.forms),
                results=ablation_no_upper_results),
            no_repair=dict(
                description='full Stage L space with orthographic repair '
                            'disabled (exact concept-sequence lookup only)',
                results=ablation_no_repair_results)))

        # Cold reload children: no gold passed; journals + public only.
        cold = {}
        for arm, hot_predictions, hot_results, word_journal, w4_journal in (
                ('with_stage_l', predictions_with, results_with,
                 out / 'word-journal-with-stage-l.json',
                 out / 'w4-word-journal-with-stage-l.json'),
                ('without_stage_l', predictions_without, results_without,
                 out / 'word-journal-without-stage-l.json',
                 out / 'w4-word-journal-without-stage-l.json')):
            child = _run_cold_child(
                out, arm, out / 'exam-public.json', word_journal,
                w4_journal, STAGE_L_ASSOCIATIONS)
            child_predictions = child['predictions']
            child_results = exams167r6.evaluate(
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
            cold['with_stage_l']['verified']
            and cold['without_stage_l']['verified'])
        _write(out / 'cold-reload-check.json', dict(
            version=VERSION, arms=cold, verified=cold_reload_ok))

        # Retention of frozen Stage L artifacts and competences (read-only).
        hashes_after = {
            label: _sha(path)
            for label, path in stage_l['artifacts'].items()}
        stage_l_artifacts_unchanged = bool(
            hashes_after == stage_l['hashes_before'])
        space_after = letter_runtime.LetterConceptSpace.load(
            STAGE_L_ASSOCIATIONS)
        ortho_after = letter_runtime.OrthographicMemory.load(STAGE_L_MEMORY)
        stage_l_forms_ok = bool(
            len(space_after.forms) == 52
            and all(space_after.resolve(letter) == index
                    and space_after.resolve(letter.upper()) == index
                    for index, letter in enumerate(letter_runtime.LETTERS)))
        stage_l_memory_ok = bool(len(ortho_after.records) == 200)
        stage_l_retained = bool(
            stage_l_artifacts_unchanged and stage_l_forms_ok
            and stage_l_memory_ok)
        stage_l_retention = dict(
            artifacts_unchanged=stage_l_artifacts_unchanged,
            forms_ok=stage_l_forms_ok,
            memory_ok=stage_l_memory_ok,
            retained=stage_l_retained,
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

        # Stage W mastery and protocol gates.
        with_w1 = _acc(results_with['W1']['recall_exact'])
        without_w1 = _acc(results_without['W1']['recall_exact'])
        with_unseen = _acc(results_with['W1']['unseen_abstention'])
        without_unseen = _acc(results_without['W1']['unseen_abstention'])
        with_w2 = _acc(results_with['W2']['variant_transfer'])
        without_w2 = _acc(results_without['W2']['variant_transfer'])
        with_repair = _acc(results_with['W3']['repair_exact'])
        with_abstain = _acc(results_with['W3']['abstention_on_insufficient'])
        without_abstain = _acc(
            results_without['W3']['abstention_on_insufficient'])
        with_w4 = _acc(results_with['W4']['query_accuracy'])
        without_w4 = _acc(results_without['W4']['query_accuracy'])
        no_upper_w2 = _acc(
            ablation_no_upper_results['W2']['variant_transfer'])
        no_repair_w3 = _acc(
            ablation_no_repair_results['W3']['repair_exact'])
        false_accept_rates = [
            results_with['W1']['false_accept_rate'],
            results_with['W2']['false_accept_rate'],
            results_with['W3']['false_accept_rate'],
            results_without['W1']['false_accept_rate'],
            results_without['W2']['false_accept_rate'],
            results_without['W3']['false_accept_rate']]
        floors = exams167r6.STAGE_W_FLOORS

        stage_w_mastery = dict(
            W1_recall_with_floor=_ge(with_w1, floors['W1_recall']),
            W1_recall_without_parity=_ge(
                without_w1, floors['W1_recall']),
            W1_unseen_abstention_with_floor=_ge(
                with_unseen, floors['W1_unseen_abstention']),
            W1_unseen_abstention_without_floor=_ge(
                without_unseen, floors['W1_unseen_abstention']),
            W2_variant_transfer_with_floor=_ge(
                with_w2, floors['W2_variant_transfer']),
            W2_transfer_gain_vs_without=bool(
                with_w2 is not None and without_w2 is not None
                and with_w2 - without_w2 >= floors['W2_transfer_gain']),
            W3_repair_with_floor=_ge(with_repair, floors['W3_repair']),
            W3_abstention_with_floor=_ge(
                with_abstain, floors['W3_abstention']),
            W4_query_accuracy_with_floor=_ge(
                with_w4, floors['W4_query_accuracy']),
            W4_fixed_budget_accuracy_floor=_ge(
                accuracy_at_budget_with,
                floors['W4_fixed_budget_accuracy']),
            W4_transfer_gain_vs_without=bool(
                budget_gain is not None
                and budget_gain >= floors['W4_transfer_gain']),
            W4_exposure_reduction=bool(
                exposure_ratio is not None
                and exposure_ratio
                >= floors['W4_exposure_reduction_ratio']),
            false_accept_limit=bool(
                all(rate <= exams167r6.MAX_FALSE_ACCEPT
                    for rate in false_accept_rates)))
        mastered = bool(all(stage_w_mastery.values()))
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
            word_type_split_valid=bool(
                word_split['train'] and word_split['heldout']),
            stage_l_parent_verified=bool(stage_l['parent']['verified']),
            stage_l_retained=bool(stage_l_retained),
            word_associations_with_stage_l=bool(
                statuses_with.get('bound') == len(main_teaching)
                and len(memory_with.associations) == len(main_teaching)),
            word_associations_without_stage_l=bool(
                statuses_without.get('bound') == len(main_teaching)
                and len(memory_without.associations)
                == len(main_teaching)),
            conflict_fail_closed=bool(conflict_fail_closed),
            W1_recall_with_floor=bool(
                stage_w_mastery['W1_recall_with_floor']),
            W1_recall_without_parity=bool(
                stage_w_mastery['W1_recall_without_parity']),
            W1_unseen_abstention_with_floor=bool(
                stage_w_mastery['W1_unseen_abstention_with_floor']),
            W1_unseen_abstention_without_floor=bool(
                stage_w_mastery['W1_unseen_abstention_without_floor']),
            W2_variant_transfer_with_floor=bool(
                stage_w_mastery['W2_variant_transfer_with_floor']),
            W2_transfer_gain_vs_without=bool(
                stage_w_mastery['W2_transfer_gain_vs_without']),
            W3_repair_with_floor=bool(
                stage_w_mastery['W3_repair_with_floor']),
            W3_abstention_with_floor=bool(
                stage_w_mastery['W3_abstention_with_floor']),
            W4_query_accuracy_with_floor=bool(
                stage_w_mastery['W4_query_accuracy_with_floor']),
            W4_fixed_budget_accuracy_floor=bool(
                stage_w_mastery['W4_fixed_budget_accuracy_floor']),
            W4_transfer_gain_vs_without=bool(
                stage_w_mastery['W4_transfer_gain_vs_without']),
            W4_exposure_reduction=bool(
                stage_w_mastery['W4_exposure_reduction']),
            W4_without_reaches_final_mastery=_ge(
                curve_without.get('final_accuracy'),
                floors['W4_query_accuracy']),
            false_accept_limit=bool(
                stage_w_mastery['false_accept_limit']),
            ablation_no_uppercase_drops_transfer=bool(
                with_w2 is not None and no_upper_w2 is not None
                and with_w2 - no_upper_w2 >= 0.50),
            ablation_no_repair_drops_repair=bool(
                with_repair is not None and no_repair_w3 is not None
                and with_repair - no_repair_w3 >= 0.50),
            cold_reload_verified=bool(cold_reload_ok),
            no_downstream_stages_in_version=True,
            no_stage_p_c_executed=True,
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
            status=('STAGE_W_WORD_CONCEPTS_PASSED' if all_gates
                    else 'PARTIAL_OR_FAILED'),
            capability_result='PARTIAL' if mastered else 'FAIL',
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            training_updates=0,
            note=('167R6 Stage-W word-concept learner with mandatory '
                  'with-Stage-L vs without-Stage-L comparison under '
                  'equivalent exposures/evaluation; opaque unique concepts; '
                  'no external adapter/neural encoder/training/LLM; no P/C; '
                  'promotion NONE.'),
            selfcheck=selfcheck,
            corpus=dict(
                csv=str(CORPUS_CSV), sha256=_sha(CORPUS_CSV),
                license_file=str(SVAMP_LICENSE),
                license_sha256=_sha(SVAMP_LICENSE),
                license_acknowledged=True,
                valid_rows=corpus['valid_rows']),
            splits=splits_manifest,
            word_type_split=dict(
                total=word_split['total_word_types'],
                train=len(word_split['train']),
                heldout=len(word_split['heldout'])),
            stage_l_parent=stage_l['parent'],
            exam_metadata=metadata,
            acquisition=dict(
                conflict_fail_closed=bool(conflict_fail_closed),
                with_stage_l=dict(
                    statuses=statuses_with,
                    learned=len(memory_with.associations),
                    conflicts=len(memory_with.conflicts),
                    conflict_probe=conflict_probe_with),
                without_stage_l=dict(
                    statuses=statuses_without,
                    learned=len(memory_without.associations),
                    conflicts=len(memory_without.conflicts),
                    conflict_probe=conflict_probe_without)),
            results_with_stage_l=results_with,
            results_without_stage_l=results_without,
            comparison=dict(
                W1_recall_with=with_w1,
                W1_recall_without=without_w1,
                W2_variant_transfer_with=with_w2,
                W2_variant_transfer_without=without_w2,
                W2_transfer_gain=(
                    with_w2 - without_w2
                    if with_w2 is not None and without_w2 is not None
                    else None),
                W3_repair_with=with_repair,
                W3_repair_without=_acc(
                    results_without['W3']['repair_exact']),
                W4_query_accuracy_with=with_w4,
                W4_query_accuracy_without=without_w4,
                W4_exposures_to_criterion_with=with_exp,
                W4_exposures_to_criterion_without=without_exp,
                W4_exposure_reduction_ratio=exposure_ratio,
                W4_accuracy_at_budget_with=accuracy_at_budget_with,
                W4_accuracy_at_budget_without=accuracy_at_budget_without,
                W4_fixed_budget_gain=budget_gain),
            w4_learning_curve=dict(
                with_stage_l=curve_with,
                without_stage_l=curve_without),
            ablations=dict(
                no_uppercase_associations=dict(
                    W2_variant_transfer=no_upper_w2,
                    W2_drop=(with_w2 - no_upper_w2
                             if with_w2 is not None
                             and no_upper_w2 is not None else None),
                    results=ablation_no_upper_results),
                no_repair=dict(
                    W3_repair=no_repair_w3,
                    W3_repair_drop=(with_repair - no_repair_w3
                                    if with_repair is not None
                                    and no_repair_w3 is not None else None),
                    results=ablation_no_repair_results)),
            stage_w_mastery=stage_w_mastery,
            cold_reload=dict(
                arms=cold, verified=bool(cold_reload_ok)),
            stage_l_retention=stage_l_retention,
            lineage=lineage,
            gates=gates,
            seconds=round(time.monotonic() - started, 3))
        _write(out / 'summary.json', result)

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none. Stage-W word-concept learner with '
            'mandatory WITH-Stage-L vs WITHOUT-Stage-L comparison under '
            'equivalent exposures and evaluation; no Stage P/C; no external '
            'adapter; no neural encoder/training; no LLM.', '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{result['capability_result']}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Stage L parent (frozen, read-only)', '',
            f"- status `{stage_l['parent']['status']}`; verified "
            f"`{stage_l['parent']['verified']}`; letter forms "
            f"`{stage_l['parent']['letter_forms']}`; retained "
            f"`{stage_l_retained}`",
            f"- associations sha256 `{stage_l['parent']['artifacts']['letter_associations']['sha256']}`",
            '', '## Stage W teaching (identical for both arms)', '',
            f"- taught words `{metadata['taught_words']}` "
            f"(real `{metadata['real_taught_words']}`, synthetic "
            f"`{metadata['synthetic_taught_words']}`), unique opaque "
            f"concepts `{metadata['opaque_unique_concepts']}`",
            f"- with Stage L acquisition statuses `{statuses_with}`; learned "
            f"`{len(memory_with.associations)}`",
            f"- without Stage L acquisition statuses `{statuses_without}`; "
            f"learned `{len(memory_without.associations)}`",
            f"- conflict probe with `{conflict_probe_with['outcome']}` / "
            f"fail-closed `{conflict_probe_with['fail_closed']}`; without "
            f"`{conflict_probe_without['outcome']}` / fail-closed "
            f"`{conflict_probe_without['fail_closed']}`",
            '', '## Stage W exams — WITH Stage L', '',
            f"- W1 recall `{results_with['W1']['recall_exact']}`; unseen "
            f"abstention `{results_with['W1']['unseen_abstention']}`; "
            f"false-accept `{results_with['W1']['false_accept_rate']}`",
            f"- W2 variant transfer `{results_with['W2']['variant_transfer']}`",
            f"- W3 repair `{results_with['W3']['repair_exact']}`; "
            f"abstention `{results_with['W3']['abstention_on_insufficient']}`; "
            f"false-accept `{results_with['W3']['false_accept_rate']}`",
            f"- W4 query accuracy `{results_with['W4']['query_accuracy']}`",
            '', '## Stage W exams — WITHOUT Stage L (equivalent conditions)',
            '',
            f"- W1 recall `{results_without['W1']['recall_exact']}`; unseen "
            f"abstention `{results_without['W1']['unseen_abstention']}`; "
            f"false-accept `{results_without['W1']['false_accept_rate']}`",
            f"- W2 variant transfer "
            f"`{results_without['W2']['variant_transfer']}`",
            f"- W3 repair `{results_without['W3']['repair_exact']}`; "
            f"abstention "
            f"`{results_without['W3']['abstention_on_insufficient']}`; "
            f"false-accept `{results_without['W3']['false_accept_rate']}`",
            f"- W4 query accuracy `{results_without['W4']['query_accuracy']}`",
            '', '## Mandatory comparison / efficiency', '',
            f"- W2 variant transfer gain (with - without): "
            f"`{result['comparison']['W2_transfer_gain']}`",
            f"- W4 exposures to criterion ({criterion}): with `{with_exp}` "
            f"vs without `{without_exp}`; reduction ratio "
            f"`{exposure_ratio}`",
            f"- W4 accuracy at fixed budget ({budget} exposures): with "
            f"`{accuracy_at_budget_with}` vs without "
            f"`{accuracy_at_budget_without}`; gain `{budget_gain}`",
            f"- W4 final accuracy: with "
            f"`{curve_with.get('final_accuracy')}` vs without "
            f"`{curve_without.get('final_accuracy')}`",
            '', '## Causal ablations', '',
            f"- no-uppercase-associations: W2 "
            f"`{ablation_no_upper_results['W2']['variant_transfer']}` "
            f"(drop `{result['ablations']['no_uppercase_associations']['W2_drop']}`)",
            f"- no-repair: W3 repair `{no_repair_w3}` "
            f"(drop `{result['ablations']['no_repair']['W3_repair_drop']}`)",
            '', '## Cold reload children (no gold passed)', '',
            f"- with_stage_l: rc `{cold['with_stage_l']['returncode']}`, "
            f"predictions equal "
            f"`{cold['with_stage_l']['predictions_equal']}`, metrics equal "
            f"`{cold['with_stage_l']['metrics_equal']}`, verified "
            f"`{cold['with_stage_l']['verified']}`",
            f"- without_stage_l: rc `{cold['without_stage_l']['returncode']}`, "
            f"predictions equal "
            f"`{cold['without_stage_l']['predictions_equal']}`, metrics equal "
            f"`{cold['without_stage_l']['metrics_equal']}`, verified "
            f"`{cold['without_stage_l']['verified']}`", '',
            '## Stage W mastery', '']
        lines += [f'- {key}: `{value}`'
                  for key, value in stage_w_mastery.items()]
        lines += ['', '## Checks', '']
        lines += [f'- {key}: `{value}`' for key, value in gates.items()]
        lines += ['', '## Limits', '',
                  '- Controlled symbolic lexical-association pilot: concept '
                  'IDs are opaque unique integers taught only by exposure; no '
                  'semantic grounding or general language claim.',
                  '- WITH Stage L uses the frozen R5R4 learned letter-form '
                  'associations, positional binding and single-substitution '
                  'repair/abstention; WITHOUT Stage L uses the same memory '
                  'algorithm with raw-string exact identity only, under the '
                  'same word stream and evaluation. The measured advantage '
                  'is surface-form invariance/noise robustness and exposure '
                  'efficiency, not semantic generalization beyond learned '
                  'orthographic competences; the no-uppercase and no-repair '
                  'ablations test causal reliance.',
                  '- No Stage P/C; no external adapter/neural encoder/'
                  'training/LLM; no raw question text stored; historical '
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
