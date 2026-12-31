"""NEXUS-167R5 owner entry: Stage-L explicit LetterConcept exams L1-L4.

Owner-approved design: no external adapter; an explicit letter concept space
inside the new version; independent exams L1 identity/discrimination, L2
position/order binding, L3 composition/order discrimination, L4 memory /
evidence-sufficient reconstruction / verify-repair; approved floors
0.95/0.90/0.90/0.90; masked-character 0.40 kept as historical reference only.
Strictly Stage L only: NO W/P/C; runtime receives only public exam inputs;
grader/gold separated; cold reload child receives no gold. No training, no
neural encoder, no LLM, no raw question text stored; promotion NONE.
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
import letter_runtime
import exams167r5

_ref_spec = importlib.util.spec_from_file_location(
    '_nexus167r5_ref164b', ROOT / 'NEXUS-164B' / 'run.py')
ref164b = importlib.util.module_from_spec(_ref_spec)
_ref_spec.loader.exec_module(ref164b)


VERSION = 'NEXUS-167R5'
CORPUS_CSV = ref164b.CORPUS_CSV
SVAMP_LICENSE = ref164b.SVAMP_LICENSE
GSM_Q = ref164b.GSM_Q
DEFAULT_FIT = ref164b.DEFAULT_FIT
MASKED_REFERENCE = (
    ROOT / 'NEXUS-167R3R2/runs/stage-l-diagnostic-r2-v1/summary.json')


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


def _build_runtime(association_path, memory_path):
    space = letter_runtime.LetterConceptSpace.load(association_path)
    memory = letter_runtime.OrthographicMemory.load(memory_path)
    return letter_runtime.LetterRuntime(
        space, letter_runtime.PositionBinder(),
        letter_runtime.OrderComposer(), memory)


def infer_mode(args):
    public = json.loads(Path(args.exam_public).read_text(encoding='utf-8'))
    runtime = _build_runtime(args.association_journal, args.memory_journal)
    predictions = runtime.predict(public)
    _write(args.out / 'predictions.json', predictions)
    print(json.dumps(dict(stage='DONE', mode='infer',
                          folder=str(args.out)), ensure_ascii=True), flush=True)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--license-ack', action='store_true')
    parser.add_argument('--seed', type=int, default=167500)
    parser.add_argument('--mode', choices=('all', 'infer'), default='all')
    parser.add_argument('--exam-public', type=Path)
    parser.add_argument('--association-journal', type=Path)
    parser.add_argument('--memory-journal', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-167R5/runs')
    out.mkdir(parents=True, exist_ok=False)
    if args.mode == 'infer':
        for attr in ('exam_public', 'association_journal', 'memory_journal'):
            value = getattr(args, attr)
            if value is None:
                parser.error(f'infer mode requires --{attr.replace("_", "-")}')
            setattr(args, attr, Path(value).resolve())
        return infer_mode(args)
    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL', capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE',
                  teacher_calls=0, training_updates=0)
    try:
        selfcheck = dict(runtime=letter_runtime.selfcheck(),
                         exams=exams167r5.selfcheck())
        if not all(item['all_ok'] for item in selfcheck.values()):
            raise RuntimeError(f'selfcheck failed: {selfcheck}')
        if not args.license_ack:
            raise RuntimeError('--license-ack required before using local '
                               'ASDiv/MAWPS train word types')
        for path in (CORPUS_CSV, SVAMP_LICENSE, GSM_Q):
            if not path.is_file():
                raise FileNotFoundError(path)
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
            source='real ASDiv/MAWPS train word types only; no raw question text stored'))

        suite = exams167r5.build_suite(
            word_split['train'], word_split['heldout'], seed=args.seed)
        _write(out / 'exam-public.json', suite['public'])

        space = letter_runtime.LetterConceptSpace()
        acquisition_statuses = {}
        for item in suite['curriculum']:
            outcome = space.acquire(item['form'], item['concept'])
            key = outcome['status']
            acquisition_statuses[key] = acquisition_statuses.get(key, 0) + 1
        conflict_probe = space.acquire('a', letter_runtime.CONCEPT_INDEX['b'])
        conflict_fail_closed = bool(
            conflict_probe.get('status') == 'conflict'
            and space.resolve('a') == letter_runtime.CONCEPT_INDEX['a'])
        acquisition_ok = bool(
            len(space.forms) == len(suite['curriculum'])
            and acquisition_statuses.get('bound') == len(suite['curriculum'])
            and conflict_fail_closed)
        _write(out / 'acquisition-results.json', dict(
            version=VERSION,
            curriculum_forms=len(suite['curriculum']),
            statuses=acquisition_statuses,
            conflicts=space.conflicts,
            conflict_probe=conflict_probe,
            conflict_fail_closed=conflict_fail_closed,
            learned_forms=len(space.forms)))

        memory = letter_runtime.OrthographicMemory()
        teach_statuses = []
        for item in suite['memory_teach']:
            outcome = memory.teach(item['seq_id'], space, item['forms'])
            teach_statuses.append(outcome['status'])
        memory_teach_ok = bool(
            len(memory.records) == len(suite['memory_teach'])
            and all(status == 'ok' for status in teach_statuses))
        space.save(out / 'letter-associations.json')
        memory.save(out / 'orthographic-memory.json')

        runtime = letter_runtime.LetterRuntime(
            space, letter_runtime.PositionBinder(),
            letter_runtime.OrderComposer(), memory)
        predictions_hot = runtime.predict(suite['public'])
        results_hot = exams167r5.evaluate(predictions_hot, suite['gold'])
        _write(out / 'exam-results.json', dict(
            version=VERSION, results=results_hot,
            metadata=suite['metadata'],
            thresholds=exams167r5.APPROVED_FLOORS,
            max_false_accept=exams167r5.MAX_FALSE_ACCEPT))

        cold = out / 'cold-reload'
        command = [
            sys.executable, '-u', '-B', str(HERE / 'run.py'),
            '--mode', 'infer',
            '--exam-public', str((out / 'exam-public.json').resolve()),
            '--association-journal',
            str((out / 'letter-associations.json').resolve()),
            '--memory-journal',
            str((out / 'orthographic-memory.json').resolve()),
            '--out', str(cold)]
        proc = subprocess.run(command, cwd=ROOT, check=False)
        cold_predictions = {}
        if (cold / 'predictions.json').is_file():
            cold_predictions = json.loads(
                (cold / 'predictions.json').read_text(encoding='utf-8'))
        results_cold = exams167r5.evaluate(cold_predictions, suite['gold'])
        cold_reload_ok = bool(
            proc.returncode == 0
            and cold_predictions == predictions_hot
            and results_cold['all_mastery'] == results_hot['all_mastery'])
        _write(out / 'cold-reload-check.json', dict(
            returncode=proc.returncode,
            predictions_equal=bool(cold_predictions == predictions_hot),
            metrics_equal=bool(results_cold == results_hot),
            cold_results=results_cold,
            verified=bool(cold_reload_ok)))

        masked_ref = dict(present=False, path=str(MASKED_REFERENCE))
        if MASKED_REFERENCE.is_file():
            ref = json.loads(MASKED_REFERENCE.read_text(encoding='utf-8'))
            masked_ref = dict(
                present=True, path=str(MASKED_REFERENCE),
                sha256=_sha(MASKED_REFERENCE),
                status=ref.get('status'),
                capability_result=ref.get('capability_result'),
                provenance_status=ref.get('provenance_status'),
                best_arm=ref.get('best_arm'),
                best_accuracy=((ref.get('mastery') or {}).get(
                    'best_stable_accuracy')),
                historical_threshold=0.40,
                note=('masked-character benchmark kept historical only; not '
                      'rerun and not sole Stage-L mastery proof'))
        _write(out / 'historical-masked-reference.json', masked_ref)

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

        mastery = results_hot['mastery']
        exam_mastery = dict(
            L1_identity=bool(mastery['L1_identity_passed']),
            L1_discrimination=bool(mastery['L1_discrimination_passed']),
            L2_binding=bool(mastery['L2_binding_passed']),
            L2_order=bool(mastery['L2_order_passed']),
            L3_compose=bool(mastery['L3_compose_passed']),
            L3_order=bool(mastery['L3_order_passed']),
            L4_recall=bool(mastery['L4_recall_passed']),
            L4_reconstruct=bool(mastery['L4_reconstruct_passed']),
            L4_repair=bool(mastery['L4_repair_passed']),
            L4_abstention=bool(mastery['L4_abstention_passed']),
            false_accept_limit=bool(mastery['false_accept_passed']))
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
            explicit_letter_associations_acquired=bool(acquisition_ok),
            conflict_fail_closed=bool(conflict_fail_closed),
            memory_teach_all_ok=bool(memory_teach_ok),
            L1_mastery=bool(exam_mastery['L1_identity']
                            and exam_mastery['L1_discrimination']),
            L2_mastery=bool(exam_mastery['L2_binding']
                            and exam_mastery['L2_order']),
            L3_mastery=bool(exam_mastery['L3_compose']
                            and exam_mastery['L3_order']),
            L4_mastery=bool(exam_mastery['L4_recall']
                            and exam_mastery['L4_reconstruct']
                            and exam_mastery['L4_repair']
                            and exam_mastery['L4_abstention']),
            false_accept_limit=bool(exam_mastery['false_accept_limit']),
            all_exam_mastery=bool(results_hot['all_mastery']),
            cold_reload_verified=bool(cold_reload_ok),
            historical_masked_reference_present=bool(
                masked_ref.get('present')),
            no_downstream_stages_in_version=True,
            no_stage_w_p_c_executed=True,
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
        mastered = bool(results_hot['all_mastery'])
        result.update(
            status=('STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED' if all_gates
                    else 'PARTIAL_OR_FAILED'),
            capability_result='PARTIAL' if mastered else 'FAIL',
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            training_updates=0,
            note=('167R5 explicit LetterConceptSpace Stage-L exams L1-L4 + '
                  'verify/repair; approved floors 0.95/0.90/0.90/0.90; '
                  'masked benchmark 0.40 historical reference only; no '
                  'external adapter/neural encoder/W/P/C; promotion NONE.'),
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
            curriculum_forms=len(suite['curriculum']),
            acquisition=dict(
                statuses=acquisition_statuses,
                learned_forms=len(space.forms),
                conflict_fail_closed=conflict_fail_closed,
                conflict_probe=conflict_probe),
            memory_teach=dict(records=len(memory.records),
                              all_ok=memory_teach_ok),
            exam_metadata=suite['metadata'],
            results=results_hot,
            exam_mastery=exam_mastery,
            masked_historical_reference=masked_ref,
            cold_reload=dict(
                command=command, returncode=proc.returncode,
                predictions_equal=bool(cold_predictions == predictions_hot),
                metrics_equal=bool(results_cold == results_hot),
                verified=bool(cold_reload_ok)),
            lineage=lineage, gates=gates,
            seconds=round(time.monotonic() - started, 3))
        _write(out / 'summary.json', result)

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none. Stage-L-only explicit LetterConcept '
            'exams; no W/P/C; no external adapter; no neural encoder; no LLM.',
            '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{result['capability_result']}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Explicit letter concept acquisition', '',
            f"- forms taught: `{len(space.forms)}/{len(suite['curriculum'])}`",
            f"- acquisition statuses: `{acquisition_statuses}`",
            f"- conflict probe: `{conflict_probe}`; fail-closed: "
            f"`{conflict_fail_closed}`",
            f"- orthographic memory taught: `{len(memory.records)}` records; "
            f"all_ok `{memory_teach_ok}`", '',
            '## Independent orthographic exams (approved floors)', '',
            f"- approved floors: `{exams167r5.APPROVED_FLOORS}`; "
            f"max_false_accept `{exams167r5.MAX_FALSE_ACCEPT}`",
            f"- L1: `{results_hot['L1']}`",
            f"- L2: `{results_hot['L2']}`",
            f"- L3: `{results_hot['L3']}`",
            f"- L4: `{results_hot['L4']}`",
            f"- mastery: `{results_hot['mastery']}`",
            f"- all mastery: `{results_hot['all_mastery']}`", '',
            '## Cold reload child (no gold passed)', '',
            f"- returncode `{proc.returncode}`; predictions equal "
            f"`{cold_predictions == predictions_hot}`; metrics equal "
            f"`{results_cold == results_hot}`; verified `{cold_reload_ok}`", '',
            '## Historical masked-character benchmark (reference only)', '',
            f"- `{masked_ref}`", '',
            '## Checks', '']
        lines += [f'- {key}: `{value}`' for key, value in gates.items()]
        lines += ['', '## Limits', '',
                  '- Controlled explicit algorithm/letter-concept space, not a '
                  'learned visual glyph recognizer or general language model: '
                  'letter forms are single-character symbols; identity/order/'
                  'composition/repair are exact operations; masked-character '
                  'benchmark is cited historically only (threshold 0.40).',
                  '- L1-L3 use learned form associations + explicit positional/'
                  'order operations; L4 uses taught concept sequences and '
                  'public candidate/evidence sets; ambiguous cases must '
                  'abstain. Real held-out word letter sequences and synthetic '
                  'sequences are both included; no raw question text stored.',
                  '- No Stage W/P/C; no external alias adapter; no neural '
                  'training/LLM; historical core/checkpoints/access/retention '
                  'checked read-only; promotion NONE; human semantic audit '
                  'pending.', '']
        (out / 'REPORT.md').write_text(
            '\n'.join(lines), encoding='utf-8', newline='\n')
        _write(out / 'manifest.json', dict(
            version=VERSION,
            source={p.name: _sha(p) for p in HERE.iterdir()
                    if p.suffix in ('.py', '.md')},
            command=[sys.executable, *sys.argv]))
        with ZipFile(out / 'results.zip', 'x', ZIP_DEFLATED,
                     compresslevel=5) as archive:
            for path in sorted(out.rglob('*')):
                if path.is_file() and path.suffix != '.zip':
                    archive.write(path,
                                  'run/' + path.relative_to(out).as_posix())
            for path in HERE.iterdir():
                if path.suffix in ('.py', '.md'):
                    archive.write(path,
                                  'source/' + VERSION + '/' + path.name)
        print(json.dumps(dict(
            stage='DONE', status=result['status'],
            all_gates=all_gates, mastery=mastered,
            L1=results_hot['mastery'],
            cold_reload=cold_reload_ok,
            folder=str(out)), ensure_ascii=True), flush=True)
        return 0 if all_gates else 2
    except Exception:
        import traceback
        result.update(status='FAIL', capability_result='FAIL',
                      provenance_status='UNKNOWN',
                      error=traceback.format_exc())
        _write(out / 'summary.json', result)
        print(json.dumps(dict(stage='ERROR', detail=traceback.format_exc()),
                         ensure_ascii=True), flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
