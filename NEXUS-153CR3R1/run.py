"""NEXUS-153CR3R1 owner entry: improved real-language training pilot.

R1 syntax fix: missing closing parenthesis after training-manifest dict(...)
in 153CR3 (SyntaxError line 298 before import/run). Logic unchanged; fresh
output folder required.

R3 improvements over 153CR2: warm-start from frozen NEXUS-151 slot grammar
(read-only parent) and continue training on the approved real corpus for more
steps (default 2600), new salted deterministic train/dev/sealed split so the
new sealed eval was never observed in 153C/CR2, dev-only safety calibration
(max accepted correct subject to wrong <= correct), faster beam-1 SVAMP
observed regression. Same license/no-GSM8K-test/no-external-LLM/no-raw-text
guardrails; promotion NONE.


Uses approved real-language ASDiv/MAWPS placeholder-formatted corpus bundled
with the local SVAMP checkout (train.csv only; no SVAMP challenge items, no
GSM8K training). Renders concrete natural-language questions, converts prefix
equations to slot programs, filters unsupported constants/errors, excludes
exposed-50 GSM8K diagnostic overlaps, creates deterministic train/dev/new
sealed-eval hash splits, trains a new isolated char->slot seq2seq model, and
reports sealed real eval + SVAMP regression + exposed-50 regression honestly.
No official GSM8K test access; no external LLM; no benchmark fitting; promotion
NONE.
"""

import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import argparse
from fractions import Fraction
from hashlib import sha256
import importlib.util
import json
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
          str(ROOT / 'NEXUS-153CR2'), str(ROOT / 'NEXUS-147B-2'),
          str(ROOT / 'NEXUS-146')]
for _entry in reversed(_order):
    if _entry in sys.path:
        sys.path.remove(_entry)
for _entry in reversed(_order):
    sys.path.insert(0, _entry)
sys.path = [p for p in sys.path
            if not (p.replace('\\', '/').endswith('NEXUS-149B'))]

import math_runtime149b
import quantities151 as q151
import slot_runtime151 as slot_runtime
import charmodel149fr1 as charbase
import curve149cr3 as curve
import slotmodel151 as slotmodel
import curriculum153cr3 as curriculum
import realmodel153cr3 as realmodel

if Path(math_runtime149b.__file__).resolve().parent.name != 'NEXUS-149BR1':
    raise RuntimeError('fixed 149BR1 math_runtime149b was not loaded')
if Path(q151.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 quantities151 was not loaded')
if Path(slot_runtime.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 slot_runtime151 was not loaded')
if Path(charbase.__file__).resolve().parent.name != 'NEXUS-149FR1':
    raise RuntimeError('149FR1 charmodel149fr1 was not loaded')
if Path(curve.__file__).resolve().parent.name != 'NEXUS-149CR3':
    raise RuntimeError('149CR3 curve module was not loaded')
if Path(slotmodel.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 slotmodel151 was not loaded')
if Path(curriculum.__file__).resolve().parent.name != 'NEXUS-153CR3R1':
    raise RuntimeError('153CR3R1 curriculum153cr3 was not loaded')
if Path(realmodel.__file__).resolve().parent.name != 'NEXUS-153CR3R1':
    raise RuntimeError('153CR3R1 realmodel153cr3 was not loaded')

import torch

VERSION = 'NEXUS-153CR3R1'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
PARENT_SLOT_CKPT = ROOT / 'NEXUS-151/runs/slot-v1/models/slot151.pt'
PARENT_SLOT_SHA = (
    'fee0a108420607f6d0f8fb1e499cb66fd8bdfd15bb2054bb8b2105f43e4d3eeb')
CORPUS_CSV = (
    ROOT / 'external/real-datasets/SVAMP/data/mawps-asdiv-a_svamp/train.csv')
SVAMP_JSON = ROOT / 'external/real-datasets/SVAMP/SVAMP.json'
SVAMP_LICENSE = ROOT / 'external/real-datasets/SVAMP/LICENSE'
GSM_Q = ROOT / 'NEXUS-148B/runs/gsm8k-v1/questions.jsonl'
GSM_GOLD = ROOT / 'NEXUS-148B/runs/gsm8k-v1/evaluator-gold.json'
LINEAGE = (
    ('149fr1', ROOT / 'NEXUS-149FR1/runs/lexical-v1/models/char149fr1.pt',
     '922173fda5a6fc2b80066fb50059cc5a9ef524b065d6158a88e984519ee27054'),
    ('150', ROOT / 'NEXUS-150/runs/planning-v1/models/char150.pt',
     'b474cca2c9b4c56de2876564d89508a39a2bbb246e7a25c1c425219ab8c9c820'),
    ('151', ROOT / 'NEXUS-151/runs/slot-v1/models/slot151.pt',
     'fee0a108420607f6d0f8fb1e499cb66fd8bdfd15bb2054bb8b2105f43e4d3eeb'),
)


def _sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def _sha_bytes(value):
    return sha256(bytes(value)).hexdigest()


def _write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


def _norm(text):
    import re
    return re.sub(r'[^a-z0-9]+', ' ', str(text).casefold()).strip()


def _nhash(text):
    return sha256(_norm(text).encode('utf-8')).hexdigest()


def _load_runner():
    spec = importlib.util.spec_from_file_location(
        '_nexus146_runner_153c', ROOT / 'NEXUS-146' / 'run.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _numeric_equal(answer, expected):
    if answer is None or expected is None:
        return False
    try:
        return Fraction(str(expected).strip().replace(',', '')) == Fraction(
            str(answer).strip())
    except Exception:
        return str(answer).strip() == str(expected).strip()


def _parse_gold(raw):
    import re
    match = re.search(r'####\s*(-?[\d,]+)', str(raw))
    if not match:
        return None
    try:
        return int(match.group(1).replace(',', ''))
    except ValueError:
        return None


def _evaluate(rows, model, char_vocab, char_index, slot_vocab, slot_index,
              device, covered, threshold, t=1533, beam_width=3):
    results = slotmodel.evaluate_rows_slot(
        model, char_vocab, char_index, slot_vocab, slot_index,
        rows, device, covered, threshold, beam_width=beam_width)
    out_rows = []
    correct = wrong = active = 0
    status_counts = {}
    per_skill = {}
    for row, result in zip(rows, results):
        answer = result.get('answer')
        exact = _numeric_equal(answer, row.get('expected_answer'))
        status = result.get('status')
        status_counts[status] = status_counts.get(status, 0) + 1
        if status == 'verified_answer':
            if exact:
                correct += 1
            else:
                wrong += 1
        else:
            active += 1
        skill = row.get('skill') or 'unknown'
        bucket = per_skill.setdefault(
            skill, dict(total=0, correct=0, wrong=0, abstained=0))
        bucket['total'] += 1
        if status == 'verified_answer' and exact:
            bucket['correct'] += 1
        elif status == 'verified_answer' and not exact:
            bucket['wrong'] += 1
        else:
            bucket['abstained'] += 1
        out_rows.append(dict(
            id=row.get('id'), question_sha256=row.get('question_sha256'),
            skill=skill, status=status, detail=result.get('detail'),
            predicted_tokens=result.get('predicted_tokens'),
            answer=answer, evaluator_gold=row.get('expected_answer'),
            exact_match=exact, confidence=result.get('confidence'),
            verification=result.get('verification'),
            planner_retries=len((result.get('planner') or {}).get(
                'attempts', []))))
    total = len(rows)
    return dict(
        rows=out_rows,
        metrics=dict(
            total=total, correct=correct, wrong=wrong,
            active_abstentions=active, passive_abstentions=0,
            exact_accuracy=(correct / total if total else None),
            answered=correct + wrong,
            status_counts=status_counts, per_skill=per_skill))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--steps', type=int, default=2600)
    parser.add_argument('--license-ack', action='store_true',
                        help='owner acknowledges license/provenance terms of '
                             'ASDiv/MAWPS source corpus bundled in SVAMP repo')
    parser.add_argument('--svamp-beam-width', type=int, default=1)
    parser.add_argument('--skip-svamp', action='store_true')
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-153CR3R1/runs')
    args.fit_dir = args.fit_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL', capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE')
    try:
        curriculum_check = curriculum.selfcheck()
        if not curriculum_check['all_ok']:
            raise RuntimeError(f'curriculum selfcheck failed: {curriculum_check}')
        if not args.license_ack:
            raise RuntimeError('--license-ack required before training on '
                               'bundled ASDiv/MAWPS real corpus')
        for path in (CORPUS_CSV, SVAMP_LICENSE, GSM_Q, GSM_GOLD):
            if not path.is_file():
                raise FileNotFoundError(path)
        corpus_sha = _sha(CORPUS_CSV)
        license_sha = _sha(SVAMP_LICENSE)

        # Exposed-50 diagnostic hashes: exclude from training/splits; only
        # later regression evaluation. Official GSM8K test never accessed.
        exposed_rows = []
        exposed_norm = set()
        for line in GSM_Q.read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            exposed_rows.append(row)
            exposed_norm.add(_nhash(row['question']))
        gold_rows = {row['id']: _parse_gold(row.get('gold_raw'))
                     for row in json.loads(
                         GSM_GOLD.read_text(encoding='utf-8'))['cases']}

        corpus = curriculum.build_corpus(CORPUS_CSV, exposed_norm)
        if not corpus['rows']:
            raise RuntimeError('real corpus produced zero valid rows')
        splits = curriculum.split_rows_salted(
            corpus['rows'], salt='NEXUS-153CR3')
        train_rows, dev_rows, sealed_rows = (
            splits['train'], splits['dev'], splits['sealed_eval'])
        # Safety: all split questions disjoint from exposed-50 normalized.
        split_norm = set()
        for rows in splits.values():
            for row in rows:
                split_norm.add(row['normalized_hash'])
        exposed_overlap = sorted(split_norm & exposed_norm)
        splits_manifest = curriculum.split_manifest(
            splits, extra=dict(
                corpus_csv=str(CORPUS_CSV), corpus_sha256=corpus_sha,
                license_file=str(SVAMP_LICENSE), license_sha256=license_sha,
                license_acknowledged=True,
                source_note=('ASDiv/MAWPS placeholder corpus bundled in '
                             'SVAMP checkout; no SVAMP challenge rows used '
                             'for training; no official GSM8K test access'),
                build_errors=corpus['errors'],
                duplicates_dropped=corpus['duplicates'],
                exposed50_overlap_dropped=corpus['forbidden_hits'],
                exposed50_overlap_in_splits=len(exposed_overlap),
                sealed_eval_hashes_sha256=_sha_bytes(
                    json.dumps(sorted(r['question_sha256']
                                      for r in sealed_rows)).encode()),
                exposed50_forbidden_applied=True))
        _write(out / 'curriculum-manifest.json', splits_manifest)

        covered = q151.covered_signatures(train_rows + dev_rows)
        device = torch.device(
            'cuda' if args.device == 'cuda' and torch.cuda.is_available()
            else 'cpu')
        trained = realmodel.train_continuation(
            PARENT_SLOT_CKPT, train_rows, dev_rows, device,
            out / 'models' / 'real153cr3.pt', steps=args.steps,
            seed=153451, eval_every=200)
        checkpoint_path = Path(trained['checkpoint'])
        checkpoint_sha = _sha(checkpoint_path)
        (checkpoint_path.with_suffix('.sha256')).write_text(
            checkpoint_sha + '\n', encoding='ascii')
        curve_info = curve.write_curve(
            out, trained['logs'], trained['early_stop'], VERSION)
        _write(out / 'training-manifest.json', dict(
            version=VERSION,
            checkpoint=str(checkpoint_path),
            checkpoint_sha256=checkpoint_sha,
            parent_checkpoint=trained['parent_checkpoint'],
            parent_sha256=trained['parent_sha256'],
            parameters=trained['parameters'],
            char_vocab_size=len(trained['char_vocab']),
            slot_vocab_size=len(trained['slot_vocab']),
            train_count=len(train_rows), dev_count=len(dev_rows),
            sealed_eval_count=len(sealed_rows),
            steps_configured=args.steps,
            early_stop=trained['early_stop'],
            covered_signatures=sorted(
                q151.slot_signature_name(sig) for sig in covered),
            loss='cross_entropy_slot_program_tokens',
            corpus_sha256=corpus_sha,
            license_sha256=license_sha,
            source_csv=str(CORPUS_CSV),
            split_salt='NEXUS-153CR3',
            calibration_policy=(
                'dev_max_correct_subject_to_wrong_le_correct')))

        # Calibrate confidence threshold on dev only (safety-limited policy).
        dev_eval = slotmodel.evaluate_rows_slot(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['slot_vocab'], trained['slot_index'],
            dev_rows, device, covered, 0.0, beam_width=1)
        for row, dev_row in zip(dev_eval, dev_rows):
            row['answer_correct'] = _numeric_equal(
                row.get('answer'), dev_row.get('expected_answer'))
        calibration = realmodel.calibrate_threshold_safe(dev_eval)
        threshold = float(calibration['threshold'])
        _write(out / 'confidence-calibration.json', calibration)

        # Sealed real eval split (new unobserved real-language split).
        sealed_eval = _evaluate(
            sealed_rows, trained['model'], trained['char_vocab'],
            trained['char_index'], trained['slot_vocab'],
            trained['slot_index'], device, covered, threshold, t=1533)
        _write(out / 'sealed-real-eval-results.json', dict(
            version=VERSION,
            note=('new sealed real-language split from approved corpus; '
                  'evaluated once after training freeze; no raw question '
                  'text stored'),
            metrics=sealed_eval['metrics'], rows=sealed_eval['rows']))

        # Exposed 50 GSM8K diagnostic regression (unchanged questions; not
        # used for training/selection; official test untouched).
        gsm_eval_rows = [dict(
            id=row['id'], question=row['question'],
            question_sha256=row['id'], skill='gsm8k_exposed_diagnostic',
            expected_answer=gold_rows.get(row['id'])) for row in exposed_rows]
        gsm_eval = _evaluate(
            gsm_eval_rows, trained['model'], trained['char_vocab'],
            trained['char_index'], trained['slot_vocab'],
            trained['slot_index'], device, covered, threshold, t=1534)
        _write(out / 'exposed50-regression-results.json', dict(
            version=VERSION,
            note=('exposed 50-row 148B diagnostic regression only; questions '
                  'excluded from training; not selection; official test '
                  'untouched'),
            metrics=gsm_eval['metrics'], rows=gsm_eval['rows']))

        # SVAMP observed baseline regression (already observed in 153B; not
        # unseen and not selection gate).
        svamp_eval = None
        if not args.skip_svamp:
            if not SVAMP_JSON.is_file():
                raise FileNotFoundError(SVAMP_JSON)
            svamp_items = json.loads(SVAMP_JSON.read_text(encoding='utf-8'))
            svamp_rows = []
            for item in svamp_items:
                body = str(item.get('Body', ''))
                qtext = str(item.get('Question', ''))
                full = (body + ' ' + qtext).strip()
                svamp_rows.append(dict(
                    id=str(item.get('ID')), question=full,
                    question_sha256=sha256(
                        full.encode('utf-8')).hexdigest(),
                    skill=str(item.get('Type', 'unknown')),
                    expected_answer=item.get('Answer')))
            svamp_eval = _evaluate(
                svamp_rows, trained['model'], trained['char_vocab'],
                trained['char_index'], trained['slot_vocab'],
                trained['slot_index'], device, covered, threshold, t=1535,
                beam_width=args.svamp_beam_width)
            _write(out / 'svamp-regression-results.json', dict(
                version=VERSION,
                note=('SVAMP observed baseline regression; not unseen eval '
                      'and not used for selection; no raw question text'),
                metrics=svamp_eval['metrics'], rows=svamp_eval['rows']))

        # Historical integrity / native retention gates.
        lineage = {}
        for label, path, expected in LINEAGE:
            if not path.is_file():
                raise FileNotFoundError(path)
            actual = _sha(path)
            lineage[label] = dict(
                path=str(path), sha256=actual, expected_sha256=expected,
                unchanged=actual == expected)
        if not all(item['unchanged'] for item in lineage.values()):
            raise RuntimeError('lineage checkpoint integrity failed')
        runner = _load_runner()
        from study091r4 import setup
        release, core, base, lexical_fn, family, head = setup(args.device)
        access_emit = lambda event, payload: None
        tests = release.run_architecture(core, base, lexical_fn, family,
                                         access_emit, head)
        native_access = bool(len(tests) == 11
                             and all(t.get('passed') for t in tests))
        retained = release.old.retention(core, out)
        retention_match = ({k: list(v) for k, v in retained.items()} ==
                           dict(inventory=[48, 48], relation=[32, 32],
                                conversation=[28, 28], math=[5, 5],
                                transformations=[43, 43]))
        checkpoints = runner._checkpoints_integrity(args.fit_dir)
        checkpoint_integrity = all(x['unchanged'] for x in checkpoints.values())
        core_unchanged = bool(core.unchanged())

        sealed_metrics = sealed_eval['metrics']
        gates = dict(
            curriculum_selfcheck=bool(curriculum_check['all_ok']),
            parent_slot_checkpoint_integrity=bool(
                Path(PARENT_SLOT_CKPT).is_file()
                and _sha(PARENT_SLOT_CKPT) == PARENT_SLOT_SHA),
            salted_new_sealed_split=bool(
                splits_manifest.get('sealed_eval_hashes_sha256') is not None),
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
            training_executed=bool(len(trained['logs']) > 0),
            training_curve_written=bool(
                Path(curve_info['csv']).is_file()
                and Path(curve_info['svg']).is_file()),
            checkpoint_sha_written=bool(checkpoint_sha),
            confidence_calibration_reported=bool(
                calibration['threshold'] >= 0.0
                and calibration.get('dev_accepted_correct', 0) >= 1
                and calibration.get('dev_accepted_wrong', 1)
                <= calibration.get('dev_accepted_correct', 0)),
            confidence_threshold_active=bool(threshold > 0.0),
            sealed_real_eval_reported=True,
            sealed_real_eval_correct_ge_1=bool(
                sealed_metrics['correct'] >= 1),
            sealed_real_eval_wrong_le_correct=bool(
                sealed_metrics['wrong'] <= sealed_metrics['correct']),
            exposed50_regression_reported=True,
            svamp_regression_reported=bool(svamp_eval is not None),
            official_gsm8k_test_not_accessed=True,
            exposed50_not_used_for_training=bool(
                splits_manifest['exposed50_overlap_in_splits'] == 0),
            no_gsm8k_training_data_used=True,
            no_external_llm=True,
            no_training_on_svamp_challenge=True,
            lineage_checkpoints_unchanged=bool(
                all(item['unchanged'] for item in lineage.values())),
            historical_core_unchanged=bool(core_unchanged),
            checkpoint_integrity=bool(checkpoint_integrity),
            native_access_regressions=bool(native_access),
            native_retention=bool(retention_match),
            no_promotion=True,
        )
        all_gates = all(gates.values())
        capability = 'PASS' if all_gates else (
            'PARTIAL' if sealed_metrics['correct'] > 0 else 'FAIL')
        result.update(
            status=('REAL_LANGUAGE_TRAINING_PILOT'
                    if all_gates else 'PARTIAL_OR_FAILED'),
            capability_result=capability,
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            note=('R3 real-language training: warm-start from frozen 151 slot '
                  'grammar, new salted sealed split, safety dev calibration; '
                  'approved ASDiv/MAWPS source; no GSM8K test; no external '
                  'LLM; promotion NONE.'),
            corpus=dict(
                csv=str(CORPUS_CSV), sha256=corpus_sha,
                license_file=str(SVAMP_LICENSE), license_sha256=license_sha,
                license_acknowledged=True,
                loaded_rows=corpus['loaded_rows'],
                valid_rows=corpus['valid_rows'],
                errors=corpus['errors'],
                duplicates=corpus['duplicates'],
                exposed50_overlap_dropped=corpus['forbidden_hits'],
                source_note=('ASDiv/MAWPS source corpus bundled in SVAMP '
                             'repo; owner must verify upstream license terms '
                             '(ASDiv CC BY-NC etc); no raw question text in '
                             'run artifacts')),
            splits=splits_manifest,
            training=dict(
                parameters=trained['parameters'],
                parent_checkpoint=trained['parent_checkpoint'],
                parent_sha256=trained['parent_sha256'],
                split_salt='NEXUS-153CR3',
                calibration_policy=(
                    'dev_max_correct_subject_to_wrong_le_correct'),
                char_vocab_size=len(trained['char_vocab']),
                slot_vocab_size=len(trained['slot_vocab']),
                logs=trained['logs'],
                early_stop=trained['early_stop'],
                checkpoint=trained['checkpoint'],
                checkpoint_sha256=checkpoint_sha,
                covered_signatures=sorted(
                    q151.slot_signature_name(sig) for sig in covered)),
            confidence_calibration=calibration,
            sealed_real_eval=sealed_eval['metrics'],
            exposed50_regression=gsm_eval['metrics'],
            svamp_regression=(svamp_eval['metrics'] if svamp_eval else None),
            lineage=lineage,
            gates=gates,
            training_curve=curve_info,
            seconds=round(time.monotonic() - started, 3))

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            'R3 real-language training: warm-start from frozen NEXUS-151 slot '
            'grammar, new salted sealed real split, dev safety calibration, '
            'exposed-50 + SVAMP regressions; no GSM8K test; no external LLM; '
            'promotion NONE.', '',
            f"capability_result — `{result['capability_result']}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Corpus / license scope', '',
            f"- Source: `{CORPUS_CSV}` sha256 `{corpus_sha}` (ASDiv/MAWPS placeholder corpus bundled in SVAMP repo)",
            f"- License/README file: `{SVAMP_LICENSE}` sha256 `{license_sha}`; owner `--license-ack = {args.license_ack}`",
            '- No SVAMP challenge items used for training; no raw third-party question text copied to run artifacts.',
            f"- Corpus stats: `{result['corpus']}`",
            f"- Splits: `{splits_manifest['train']['count']} train / {splits_manifest['dev']['count']} dev / {splits_manifest['sealed_eval']['count']} sealed eval` (new salted split, unobserved in 153C/CR2)",
            f"- Exposed-50 overlap in splits: `{len(exposed_overlap)}`; official GSM8K test NOT accessed.",
            '- Parent warm-start: frozen NEXUS-151 slot model read-only; dev-only safety confidence calibration (wrong <= correct, fallback abstain-all); SVAMP regression beam width `' + str(args.svamp_beam_width) + '`.', '',
            '## Results', '',
            f"- **Sealed real split** (new unobserved): `{sealed_metrics}`",
            f"- **Exposed 50 GSM8K diagnostic regression** (not trained on): `{gsm_eval['metrics']}`",
            f"- **SVAMP observed regression** (153B baseline 5/1000; not unseen/selection): `{svamp_eval['metrics'] if svamp_eval else 'not run'}`",
            f"- Confidence calibration: `{calibration}`", '',
            '## Training', '',
            f"- Parameters: `{trained['parameters']}`; char vocab `{len(trained['char_vocab'])}`; slot vocab `{len(trained['slot_vocab'])}`",
            f"- Early stop: `{trained['early_stop']}`",
            f"- Checkpoint: `{trained['checkpoint']}` sha256 `{checkpoint_sha}`",
            f"- Training curve: `training-curve.csv`, `training-curve.svg` ({curve_info['points']} evals)", '',
            '## Gates', '']
        for key, value in gates.items():
            lines.append(f'- {key}: `{value}`')
        lines += ['', '## Limits', '',
                  '- Source archive bundles ASDiv/MAWPS-derived data; owner must verify upstream license terms (ASDiv noncommercial etc) before any redistribution/use; no third-party text copied into our artifacts.',
                  '- New sealed split is held out from the approved corpus distribution, not an external benchmark; SVAMP is an observed regression (not unseen) and exposed-50 diagnostic is regression only; official GSM8K test remains sealed.',
                  '- No external LLM, hidden solver, benchmark fitting; `promotion = NONE`; human semantic audit pending.', '']
        (out / 'REPORT.md').write_text('\n'.join(lines), encoding='utf-8',
                                       newline='\n')
        _write(out / 'summary.json', result)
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
                    archive.write(path, 'source/' + VERSION + '/' + path.name)
        print(json.dumps(dict(
            stage='DONE', status=result['status'],
            capability_result=result['capability_result'],
            provenance_status=result['provenance_status'],
            sealed_correct=sealed_metrics['correct'],
            sealed_wrong=sealed_metrics['wrong'],
            sealed_total=sealed_metrics['total'],
            exposed50_correct=gsm_eval['metrics']['correct'],
            exposed50_wrong=gsm_eval['metrics']['wrong'],
            svamp_correct=(svamp_eval['metrics']['correct']
                           if svamp_eval else None),
            svamp_wrong=(svamp_eval['metrics']['wrong']
                         if svamp_eval else None),
            folder=str(out)), ensure_ascii=True), flush=True)
        return 0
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
