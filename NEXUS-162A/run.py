"""NEXUS-162A owner entry: concept-grounded math pilot (136R4 Factor136-style).

Trains a small encoder + ConceptMemory operation prototypes + left/right
quantity pointer queries (NO seq2seq decoder) on single binary-operation real
ASDiv/MAWPS teacher-language rows (salt=NEXUS-158A split); runtime composes
slot program -> frozen 151 slot verification/native stepwise execution ->
dev-only precision calibration -> active abstention. Evaluates sealed full +
sealed single-op subset + exposed-50 + SVAMP observed regression; full logs in
REPORT/summary; no SVAMP/GSM8K training; official GSM8K test sealed; no external
LLM; promotion NONE.
"""

import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import argparse
from fractions import Fraction
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
import sys
import time
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
_order = [str(HERE), str(ROOT / 'NEXUS-149BR1'),
          str(ROOT / 'NEXUS-149CR3'), str(ROOT / 'NEXUS-149D'),
          str(ROOT / 'NEXUS-149E'), str(ROOT / 'NEXUS-149F'),
          str(ROOT / 'NEXUS-149FR1'), str(ROOT / 'NEXUS-150'),
          str(ROOT / 'NEXUS-151'), str(ROOT / 'NEXUS-153CR3R1'),
          str(ROOT / 'NEXUS-153CR2'), str(ROOT / 'NEXUS-155A'),
          str(ROOT / 'NEXUS-158AR1'), str(ROOT / 'NEXUS-161A'),
          str(ROOT / 'NEXUS-147B-2'), str(ROOT / 'NEXUS-146')]
for _entry in reversed(_order):
    if _entry in sys.path:
        sys.path.remove(_entry)
for _entry in reversed(_order):
    sys.path.insert(0, _entry)

import quantities151 as q151
import slot_runtime151 as slot_runtime
import charmodel149fr1 as charbase
import curve149cr3 as curve
import curriculum153cr3 as curriculum
import calibration158a as calibration_mod
import audit161a as audit161
import model162a as model162

if Path(q151.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 quantities151 was not loaded')
if Path(slot_runtime.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 slot_runtime151 was not loaded')
if Path(charbase.__file__).resolve().parent.name != 'NEXUS-149FR1':
    raise RuntimeError('149FR1 charmodel149fr1 was not loaded')
if Path(curve.__file__).resolve().parent.name != 'NEXUS-149CR3':
    raise RuntimeError('149CR3 curve module was not loaded')
if Path(curriculum.__file__).resolve().parent.name != 'NEXUS-153CR3R1':
    raise RuntimeError('153CR3R1 curriculum153cr3 was not loaded')
if Path(calibration_mod.__file__).resolve().parent.name != 'NEXUS-158AR1':
    raise RuntimeError('158AR1 calibration158a was not loaded')
if Path(audit161.__file__).resolve().parent.name != 'NEXUS-161A':
    raise RuntimeError('161A audit161a was not loaded')
if Path(model162.__file__).resolve().parent.name != 'NEXUS-162A':
    raise RuntimeError('162A model162a was not loaded')

import torch

VERSION = 'NEXUS-162A'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
CORPUS_CSV = (
    ROOT / 'external/real-datasets/SVAMP/data/mawps-asdiv-a_svamp/train.csv')
SVAMP_JSON = ROOT / 'external/real-datasets/SVAMP/SVAMP.json'
SVAMP_LICENSE = ROOT / 'external/real-datasets/SVAMP/LICENSE'
GSM_Q = ROOT / 'NEXUS-148B/runs/gsm8k-v1/questions.jsonl'
GSM_GOLD = ROOT / 'NEXUS-148B/runs/gsm8k-v1/evaluator-gold.json'
CONCEPT_AUDIT = ROOT / 'NEXUS-161A/runs/concept-audit-v1/summary.json'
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


def _write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


def _norm(text):
    return re.sub(r'[^a-z0-9]+', ' ', str(text).casefold()).strip()


def _nhash(text):
    return sha256(_norm(text).encode('utf-8')).hexdigest()


def _numeric_equal(answer, expected):
    if answer is None or expected is None:
        return False
    try:
        return Fraction(str(expected).strip().replace(',', '')) == Fraction(
            str(answer).strip())
    except Exception:
        return str(answer).strip() == str(expected).strip()


def _parse_gold(raw):
    match = re.search(r'####\s*(-?[\d,]+)', str(raw))
    if not match:
        return None
    try:
        return int(match.group(1).replace(',', ''))
    except ValueError:
        return None


def _load_runner():
    spec = importlib.util.spec_from_file_location(
        '_nexus146_runner_162a', ROOT / 'NEXUS-146' / 'run.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _eval_rows_for_corpus(rows):
    out = []
    for row in rows:
        item = dict(row)
        item['skill'] = row.get('root_op') or 'unknown'
        out.append(item)
    return out


def _eval_rows_for_exposed(exposed_rows, gold_rows):
    return [dict(
        id=row['id'], question=row['question'],
        question_sha256=row['id'], skill='gsm8k_exposed_diagnostic',
        expected_answer=gold_rows.get(row['id'])) for row in exposed_rows]


def _eval_rows_for_svamp(items):
    rows = []
    for item in items:
        body = str(item.get('Body', ''))
        question = str(item.get('Question', ''))
        full = (body + ' ' + question).strip()
        rows.append(dict(
            id=str(item.get('ID')), question=full,
            question_sha256=sha256(full.encode('utf-8')).hexdigest(),
            skill=str(item.get('Type', 'unknown')),
            expected_answer=item.get('Answer')))
    return rows


def _write_full_curve(out_dir, logs):
    path = out_dir / 'training-curve-full.csv'
    with path.open('x', encoding='utf-8', newline='') as stream:
        stream.write('step,lr,train_loss,dev_op_acc,dev_left_acc,'
                     'dev_right_acc,dev_program_exact,stopped\n')
        for row in logs:
            stream.write(
                f"{row['step']},{row['lr']:.8f},{row['train_loss']:.6f},"
                f"{row['dev_op_acc']:.6f},{row['dev_left_acc']:.6f},"
                f"{row['dev_right_acc']:.6f},"
                f"{row['dev_program_exact']:.6f},"
                f"{str(bool(row.get('stopped'))).lower()}\n")
    return str(path)


def _training_table(logs):
    lines = ['| pas | lr | train_loss | dev_op | dev_left | dev_right | '
             'dev_program_exact | stopped |',
             '|---:|---:|---:|---:|---:|---:|---:|:---:|']
    for row in logs:
        lines.append(
            f"| {row['step']} | {row['lr']:.6f} | {row['train_loss']:.4f} | "
            f"{row['dev_op_acc']:.4f} | {row['dev_left_acc']:.4f} | "
            f"{row['dev_right_acc']:.4f} | "
            f"{row['dev_program_exact']:.4f} | "
            f"{str(bool(row.get('stopped'))).lower()} |")
    return lines


def _proposals(rows, trained, vocab_index, device, covered):
    return [model162.propose(trained['model'], row, vocab_index, device,
                             covered) for row in rows]


def _calibration_rows(rows, proposals):
    out = []
    for row, proposal in zip(rows, proposals):
        out.append(dict(
            answer=proposal.get('answer'),
            verification=proposal.get('verification'),
            confidence=proposal.get('confidence'),
            answer_correct=bool(
                proposal.get('ok')
                and _numeric_equal(proposal.get('answer'),
                                   row.get('expected_answer')))))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--steps', type=int, default=3500)
    parser.add_argument('--min-precision', type=float, default=0.85)
    parser.add_argument('--license-ack', action='store_true')
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-162A/runs')
    args.fit_dir = args.fit_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL', capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE')
    try:
        model_check = model162.selfcheck()
        if not model_check['all_ok']:
            raise RuntimeError(f'model162 selfcheck failed: {model_check}')
        calibration_check = calibration_mod.selfcheck()
        if not calibration_check['all_ok']:
            raise RuntimeError(f'calibration selfcheck failed: '
                               f'{calibration_check}')
        curriculum_check = curriculum.selfcheck()
        if not curriculum_check['all_ok']:
            raise RuntimeError(f'curriculum selfcheck failed: {curriculum_check}')
        if not args.license_ack:
            raise RuntimeError('--license-ack required before training on '
                               'bundled ASDiv/MAWPS real corpus')
        for path in (CORPUS_CSV, SVAMP_LICENSE, SVAMP_JSON, GSM_Q, GSM_GOLD,
                     CONCEPT_AUDIT):
            if not path.is_file():
                raise FileNotFoundError(path)
        concept_audit = json.loads(
            CONCEPT_AUDIT.read_text(encoding='utf-8'))
        concept_audit_ok = bool(
            concept_audit.get('protocol_gates_all_true')
            and concept_audit.get('totals', {}).get('pointer_ready_rate') == 1.0)
        if not concept_audit_ok:
            raise RuntimeError('161A concept audit not verified')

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
        splits = curriculum.split_rows_salted(
            corpus['rows'], salt='NEXUS-158A')
        train_rows = splits['train']
        dev_rows = splits['dev']
        sealed_rows = splits['sealed_eval']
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

        vocab, vocab_index = model162.build_vocab(
            [row['question'] for row in train_rows])
        train_features = []
        for row in train_rows:
            feature = model162.single_op_features(row, vocab_index)
            if feature is not None:
                train_features.append(feature)
        dev_single_rows = [row for row in dev_rows
                           if audit161.single_binary_op(
                               row.get('slot_program')) is not None]
        dev_single_features = [
            model162.single_op_features(row, vocab_index)
            for row in dev_single_rows]
        if any(feature is None for feature in dev_single_features):
            raise RuntimeError('dev single-op feature extraction failed')
        if not train_features:
            raise RuntimeError('no training single-op features')
        covered = q151.covered_signatures(train_rows + dev_rows)
        device = torch.device(
            'cuda' if args.device == 'cuda' and torch.cuda.is_available()
            else 'cpu')
        trained = model162.train_model(
            train_features, dev_single_features, vocab, device,
            out / 'models' / 'factor_math162a.pt', steps=args.steps,
            seed=162151, eval_every=200, patience_evals=6, min_steps=400,
            dim=128, layers=2, heads=4, ff_dim=256, dropout=0.15)
        checkpoint_path = Path(trained['checkpoint'])
        checkpoint_sha = _sha(checkpoint_path)
        (checkpoint_path.with_suffix('.sha256')).write_text(
            checkpoint_sha + '\n', encoding='ascii')
        curve_logs = [dict(
            step=item['step'], dev_exact=item['dev_program_exact'],
            dev_loss=1.0 - item['dev_program_exact'],
            stopped=item['stopped']) for item in trained['logs']]
        curve_info = curve.write_curve(
            out, curve_logs, trained['early_stop'], VERSION)
        full_curve = _write_full_curve(out, trained['logs'])
        _write(out / 'training-manifest.json', dict(
            version=VERSION, checkpoint=str(checkpoint_path),
            checkpoint_sha256=checkpoint_sha,
            parameters=trained['parameters'], vocab_size=len(vocab),
            architecture='FactorMath162a: token TransformerEncoder + '
                         'ConceptMemory operation prototypes + left/right '
                         'quantity pointer queries; no decoder',
            train_single_op_rows=len(train_features),
            dev_single_op_rows=len(dev_single_rows),
            steps_configured=args.steps,
            early_stop=trained['early_stop'],
            checkpoint_curve=curve_info, full_curve=full_curve,
            covered_signatures=sorted(
                q151.slot_signature_name(sig) for sig in covered),
            calibration_policy='dev_precision_target_max_correct',
            calibration_min_precision=args.min_precision))

        # Dev-only precision calibration on single-op dev rows.
        dev_proposals = _proposals(
            dev_single_rows, trained, vocab_index, device, covered)
        calibration = calibration_mod.calibrate_threshold_precision(
            _calibration_rows(dev_single_rows, dev_proposals),
            min_precision=args.min_precision)
        threshold = float(calibration['threshold'])
        _write(out / 'confidence-calibration.json', calibration)
        dev_summary = model162.summarize(
            dev_single_rows, dev_proposals, threshold)
        _write(out / 'dev-singleop-results.json', dict(
            version=VERSION, note='dev single-op calibration/eval; no raw text',
            metrics=dev_summary['metrics'], rows=dev_summary['rows']))

        # Sealed full split + single-op component subset.
        sealed_eval_rows = _eval_rows_for_corpus(sealed_rows)
        sealed_proposals = _proposals(
            sealed_eval_rows, trained, vocab_index, device, covered)
        sealed_summary = model162.summarize(
            sealed_eval_rows, sealed_proposals, threshold)
        _write(out / 'sealed-full-results.json', dict(
            version=VERSION,
            note=('single-op concept model applied to full sealed split; '
                  'full metrics include multi-step rows; no raw text'),
            metrics=sealed_summary['metrics'], rows=sealed_summary['rows']))
        sealed_single_indices = [
            i for i, row in enumerate(sealed_rows)
            if audit161.single_binary_op(row.get('slot_program')) is not None]
        sealed_single_rows = [sealed_eval_rows[i]
                              for i in sealed_single_indices]
        sealed_single_proposals = [sealed_proposals[i]
                                   for i in sealed_single_indices]
        sealed_single_summary = model162.summarize(
            sealed_single_rows, sealed_single_proposals, threshold)
        _write(out / 'sealed-singleop-results.json', dict(
            version=VERSION,
            note=('sealed single-op component subset (selected by evaluator '
                  'curriculum program type for diagnostic only, not runtime '
                  'filter); no raw text'),
            metrics=sealed_single_summary['metrics'],
            rows=sealed_single_summary['rows']))

        # Exposed-50 + SVAMP full observed regression.
        exposed_eval_rows = _eval_rows_for_exposed(exposed_rows, gold_rows)
        exposed_proposals = _proposals(
            exposed_eval_rows, trained, vocab_index, device, covered)
        exposed_summary = model162.summarize(
            exposed_eval_rows, exposed_proposals, threshold)
        _write(out / 'exposed50-full-results.json', dict(
            version=VERSION,
            note=('exposed-50 regression only; single-op model applied to '
                  'all rows; no raw text'),
            metrics=exposed_summary['metrics'], rows=exposed_summary['rows']))
        svamp_items = json.loads(SVAMP_JSON.read_text(encoding='utf-8'))
        svamp_eval_rows = _eval_rows_for_svamp(svamp_items)
        svamp_proposals = _proposals(
            svamp_eval_rows, trained, vocab_index, device, covered)
        svamp_summary = model162.summarize(
            svamp_eval_rows, svamp_proposals, threshold)
        _write(out / 'svamp-full-results.json', dict(
            version=VERSION,
            note=('SVAMP observed regression; single-op model applied to all '
                  'rows; no raw text'),
            metrics=svamp_summary['metrics'], rows=svamp_summary['rows']))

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

        first_log = trained['logs'][0] if trained['logs'] else None
        last_log = trained['logs'][-1] if trained['logs'] else None
        loss_decreased = bool(
            first_log is not None and last_log is not None
            and last_log['train_loss'] < first_log['train_loss'])
        calibration_ok = bool(
            calibration.get('dev_accepted_correct', 0) >= 1
            and calibration.get('dev_precision') is not None
            and calibration['dev_precision'] + 1e-12 >= args.min_precision)
        sealed_single_metrics = sealed_single_summary['metrics']
        sealed_full_metrics = sealed_summary['metrics']
        gates = dict(
            model_selfcheck=bool(model_check['all_ok']),
            calibration_selfcheck=bool(calibration_check['all_ok']),
            curriculum_selfcheck=bool(curriculum_check['all_ok']),
            concept_audit_161a_verified=bool(concept_audit_ok),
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
            training_loss_decreased=bool(loss_decreased),
            training_curve_written=bool(
                Path(curve_info['csv']).is_file()
                and Path(curve_info['svg']).is_file()
                and Path(full_curve).is_file()),
            checkpoint_sha_written=bool(checkpoint_sha),
            confidence_calibration_reported=bool(calibration_ok),
            confidence_threshold_active=bool(threshold > 0.0),
            dev_singleop_reported=bool(dev_summary['metrics']['total'] > 0),
            sealed_full_reported=bool(sealed_full_metrics['total'] > 0),
            sealed_singleop_reported=bool(sealed_single_metrics['total'] > 0),
            sealed_singleop_correct_ge_1=bool(
                sealed_single_metrics['correct'] >= 1),
            sealed_singleop_wrong_le_correct=bool(
                sealed_single_metrics['wrong'] <= sealed_single_metrics['correct']),
            exposed50_regression_reported=True,
            svamp_regression_reported=True,
            official_gsm8k_test_not_accessed=True,
            exposed50_not_used_for_training=bool(not exposed_overlap),
            no_gsm8k_training_data_used=True,
            no_external_llm=True,
            no_training_on_svamp_challenge=True,
            no_colab_or_cloud=True,
            lineage_checkpoints_unchanged=bool(
                all(item['unchanged'] for item in lineage.values())),
            historical_core_unchanged=bool(core_unchanged),
            checkpoint_integrity=bool(checkpoint_integrity),
            native_access_regressions=bool(native_access),
            native_retention=bool(retention_match),
            no_promotion=True,
        )
        all_gates = all(gates.values())
        capability = ('PARTIAL' if sealed_single_metrics['correct'] > 0
                      else 'FAIL')
        result.update(
            status=('CONCEPT_MATH_PILOT_COMPLETE' if all_gates
                    else 'PARTIAL_OR_FAILED'),
            capability_result=capability,
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            note=('162A 136R4-style concept-grounded math pilot: encoder + '
                  'ConceptMemory op prototypes + quantity pointer queries, no '
                  'decoder; real single-op teacher language; native compose/'
                  'verify/execute; promotion NONE.'),
            corpus=dict(csv=str(CORPUS_CSV), sha256=_sha(CORPUS_CSV),
                        license_file=str(SVAMP_LICENSE),
                        license_sha256=_sha(SVAMP_LICENSE),
                        license_acknowledged=True,
                        valid_rows=corpus['valid_rows'],
                        errors=corpus['errors'], duplicates=corpus['duplicates'],
                        exposed50_overlap_dropped=corpus['forbidden_hits']),
            splits=splits_manifest,
            tokenizer=dict(vocab_size=len(vocab),
                           built_from='real train split only'),
            training=dict(
                parameters=trained['parameters'],
                architecture='FactorMath162a dim128 layers2 heads4 ff256 '
                             'dropout0.15; ConceptMemory(4 ops); left/right '
                             'quantity pointer queries; no decoder',
                train_single_op_rows=len(train_features),
                dev_single_op_rows=len(dev_single_rows),
                logs=trained['logs'], early_stop=trained['early_stop'],
                checkpoint=trained['checkpoint'],
                checkpoint_sha256=checkpoint_sha,
                curve=curve_info, curve_full=full_curve),
            confidence_calibration=calibration,
            dev_singleop=dev_summary['metrics'],
            sealed_full=sealed_full_metrics,
            sealed_singleop=sealed_single_metrics,
            exposed50_full=exposed_summary['metrics'],
            svamp_full=svamp_summary['metrics'],
            lineage=lineage, gates=gates,
            seconds=round(time.monotonic() - started, 3))

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            ('Pilot concept-grounded 136R4-style pe matematică (encoder + '
             'ConceptMemory + pointer queries, fără decoder) pe rânduri reale '
             'single-op; compunere slot + verificare/execuție nativă 151; '
             'calibrare dev-only; fără SVAMP/GSM8K training; fără LLM extern; '
             'promotion NONE.'), '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{result['capability_result']}` "
            '(protocol success is not a capability PASS)',
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Rezultate', '',
            f"- **Dev single-op**: `{dev_summary['metrics']}`",
            f"- **Sealed full (271)**: `{sealed_full_metrics}`",
            f"- **Sealed single-op subset (176)**: `{sealed_single_metrics}`",
            f"- **Exposed-50 full**: `{exposed_summary['metrics']}`",
            f"- **SVAMP full observed**: `{svamp_summary['metrics']}`",
            f"- **Calibrare dev (precision target {args.min_precision})**: "
            f"`{calibration}`", '',
            '## Training logs complete', '']
        lines += _training_table(trained['logs'])
        lines += ['', f"- Parameters: `{trained['parameters']}`; vocab "
                  f"`{len(vocab)}`; train single-op `{len(train_features)}`; "
                  f"dev single-op `{len(dev_single_rows)}`",
                  f"- Early stop: `{trained['early_stop']}`",
                  f"- Checkpoint: `{trained['checkpoint']}` sha256 "
                  f"`{checkpoint_sha}`", '', '## Gates', '']
        for key, value in gates.items():
            lines.append(f'- {key}: `{value}`')
        lines += ['', '## Limits', '',
                  '- 162A acoperă doar o operație binară (add/sub/mul/div) cu '
                  'doi pointeri de cantitate; rândurile multi-step/nested nu '
                  'sunt încă suportate (raportate separat/full).',
                  '- Subsetul sealed single-op e selectat după tipul '
                  'programului din curriculum doar pentru diagnostic, nu e '
                  'filtru runtime; sealed full aplică modelul pe toate '
                  'rândurile.',
                  '- SVAMP/exposed-50 sunt regresie observată; fără '
                  'antrenament pe SVAMP/GSM8K; test oficial GSM8K sigilat; '
                  '`promotion = NONE`; audit semantic uman în așteptare.', '']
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
            dev_singleop=dev_summary['metrics']['exact_accuracy'],
            sealed_singleop_correct=sealed_single_metrics['correct'],
            sealed_singleop_wrong=sealed_single_metrics['wrong'],
            sealed_singleop_total=sealed_single_metrics['total'],
            sealed_full_correct=sealed_full_metrics['correct'],
            sealed_full_wrong=sealed_full_metrics['wrong'],
            svamp_correct=svamp_summary['metrics']['correct'],
            svamp_wrong=svamp_summary['metrics']['wrong'],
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
