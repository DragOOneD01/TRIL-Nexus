"""NEXUS-159A owner entry: diagnose the ~70% plateau.

Controlled diagnostic on the same fresh split as 158A (salt=NEXUS-158A):
  arms:
    small_plain = dim96 / layers2 / ff192, real train only
    large_plain = dim192 / layers3 / ff512, real train only (158A capacity)
    large_aug   = large_plain + real-utterance lexical surface augmentation
                  (deterministic 25% char-fallback tokenization, same spelling
                  and same slot-program label; no new templates/semantics)
Logs train_exact_sample, train_loss, dev_exact, dev_loss for every eval, full
train exact at best checkpoint, dev-only precision calibration (default 0.85),
sealed/exposed-50/SVAMP observed regression per arm; full training logs in
REPORT/summary; no SVAMP/GSM8K training; no external LLM; promotion NONE.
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
          str(ROOT / 'NEXUS-158AR1'), str(ROOT / 'NEXUS-147B-2'),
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
import curriculum153cr3 as curriculum
import tokenizer155a as tokenizer
import tokenmodel155a as tokenmodel
import calibration158a as calibration_mod
import model159a as model159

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
if Path(curriculum.__file__).resolve().parent.name != 'NEXUS-153CR3R1':
    raise RuntimeError('153CR3R1 curriculum153cr3 was not loaded')
if Path(tokenizer.__file__).resolve().parent.name != 'NEXUS-155A':
    raise RuntimeError('155A tokenizer155a was not loaded')
if Path(tokenmodel.__file__).resolve().parent.name != 'NEXUS-155A':
    raise RuntimeError('155A tokenmodel155a was not loaded')
if Path(calibration_mod.__file__).resolve().parent.name != 'NEXUS-158AR1':
    raise RuntimeError('158AR1 calibration158a was not loaded')
if Path(model159.__file__).resolve().parent.name != 'NEXUS-159A':
    raise RuntimeError('159A model159a was not loaded')

import torch

VERSION = 'NEXUS-159A'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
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
ARMS = dict(
    small_plain=dict(dim=96, heads=4, layers=2, ff=192, dropout=0.2,
                     augment=False),
    large_plain=dict(dim=192, heads=4, layers=3, ff=512, dropout=0.2,
                     augment=False),
    large_aug=dict(dim=192, heads=4, layers=3, ff=512, dropout=0.2,
                   augment=True),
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
        '_nexus146_runner_159a', ROOT / 'NEXUS-146' / 'run.py')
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


def _evaluate_dataset(rows, model, token_index, slot_vocab, device, covered,
                      threshold, beam_width):
    raw = tokenmodel.evaluate_rows_token(
        model, token_index, slot_vocab, rows, device, covered,
        confidence_threshold=0.0, beam_width=beam_width)
    return tokenmodel.summarize_results(rows, raw, threshold)


def _write_full_curve(out_dir, logs):
    path = out_dir / 'training-curve-full.csv'
    with path.open('x', encoding='utf-8', newline='') as stream:
        stream.write('step,lr,train_loss,train_exact_sample,dev_exact,'
                     'dev_loss,stopped\n')
        for row in logs:
            stream.write(
                f"{row['step']},{row['lr']:.8f},{row['train_loss']:.6f},"
                f"{row['train_exact_sample']:.6f},{row['dev_exact']:.6f},"
                f"{row['dev_loss']:.6f},"
                f"{str(bool(row.get('stopped'))).lower()}\n")
    return str(path)


def _training_table(logs):
    lines = ['| pas | lr | train_loss | train_exact_sample | dev_exact | '
             'dev_loss | stopped |',
             '|---:|---:|---:|---:|---:|---:|:---:|']
    for row in logs:
        lines.append(
            f"| {row['step']} | {row['lr']:.6f} | "
            f"{row['train_loss']:.4f} | {row['train_exact_sample']:.4f} | "
            f"{row['dev_exact']:.4f} | {row['dev_loss']:.4f} | "
            f"{str(bool(row.get('stopped'))).lower()} |")
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--steps', type=int, default=5000)
    parser.add_argument('--eval-every', type=int, default=250)
    parser.add_argument('--patience', type=int, default=5)
    parser.add_argument('--min-precision', type=float, default=0.85)
    parser.add_argument('--arms', default='small_plain,large_plain,large_aug')
    parser.add_argument('--license-ack', action='store_true',
                        help='owner acknowledges license/provenance terms of '
                             'ASDiv/MAWPS source corpus bundled in SVAMP repo')
    parser.add_argument('--svamp-beam-width', type=int, default=1)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-159A/runs')
    args.fit_dir = args.fit_dir.resolve()
    arm_names = [name.strip() for name in args.arms.split(',')
                 if name.strip()]
    for name in arm_names:
        if name not in ARMS:
            parser.error(f'unknown arm: {name}')
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL', capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE')
    try:
        model_check = model159.selfcheck()
        if not model_check['all_ok']:
            raise RuntimeError(f'model159 selfcheck failed: {model_check}')
        calibration_check = calibration_mod.selfcheck()
        if not calibration_check['all_ok']:
            raise RuntimeError(f'calibration selfcheck failed: '
                               f'{calibration_check}')
        tokenizer_check = tokenizer.selfcheck()
        if not tokenizer_check['all_ok']:
            raise RuntimeError(f'tokenizer selfcheck failed: {tokenizer_check}')
        tokenmodel_check = tokenmodel.selfcheck()
        if not tokenmodel_check['all_ok']:
            raise RuntimeError(f'tokenmodel selfcheck failed: {tokenmodel_check}')
        curriculum_check = curriculum.selfcheck()
        if not curriculum_check['all_ok']:
            raise RuntimeError(f'curriculum selfcheck failed: {curriculum_check}')
        if not args.license_ack:
            raise RuntimeError('--license-ack required before training on '
                               'bundled ASDiv/MAWPS real corpus')
        for path in (CORPUS_CSV, SVAMP_LICENSE, SVAMP_JSON, GSM_Q, GSM_GOLD):
            if not path.is_file():
                raise FileNotFoundError(path)
        corpus_sha = _sha(CORPUS_CSV)
        license_sha = _sha(SVAMP_LICENSE)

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
                corpus_csv=str(CORPUS_CSV), corpus_sha256=corpus_sha,
                license_file=str(SVAMP_LICENSE), license_sha256=license_sha,
                split_salt='NEXUS-158A',
                note=('same split as 158A for controlled plateau diagnosis; '
                      'sealed is observed regression only'),
                exposed50_overlap_in_splits=len(exposed_overlap)))
        _write(out / 'curriculum-manifest.json', splits_manifest)

        token_vocab, token_index = tokenizer.build_vocab(
            [row['question'] for row in train_rows], min_freq=1)
        slot_vocab, slot_index = q151.build_slot_vocab()
        covered = q151.covered_signatures(train_rows + dev_rows)
        dev_eval_rows = _eval_rows_for_corpus(dev_rows)
        sealed_eval_rows = _eval_rows_for_corpus(sealed_rows)
        exposed_eval_rows = _eval_rows_for_exposed(exposed_rows, gold_rows)
        svamp_items = json.loads(SVAMP_JSON.read_text(encoding='utf-8'))
        svamp_eval_rows = _eval_rows_for_svamp(svamp_items)
        device = torch.device(
            'cuda' if args.device == 'cuda' and torch.cuda.is_available()
            else 'cpu')
        augmented_rows = [dict(row, augment_char=True) for row in train_rows]
        arm_results = {}
        for arm_name in arm_names:
            config = ARMS[arm_name]
            arm_out = out / 'arms' / arm_name
            arm_out.mkdir(parents=True, exist_ok=True)
            train_set = (train_rows + augmented_rows
                         if config['augment'] else list(train_rows))
            trained = model159.train_arm(
                train_set, dev_rows, token_index, slot_vocab, slot_index,
                device, arm_out / 'models' / f'{arm_name}.pt',
                steps=args.steps, seed=159151,
                eval_every=args.eval_every, patience_evals=args.patience,
                dim=config['dim'], heads=config['heads'],
                layers=config['layers'], ff=config['ff'],
                dropout=config['dropout'])
            checkpoint_path = Path(trained['checkpoint'])
            checkpoint_sha = _sha(checkpoint_path)
            (checkpoint_path.with_suffix('.sha256')).write_text(
                checkpoint_sha + '\n', encoding='ascii')
            curve_info = curve.write_curve(
                arm_out, trained['logs'], trained['early_stop'], VERSION)
            full_curve = _write_full_curve(arm_out, trained['logs'])
            train_exact_count, train_exact_total = model159.exact_on_rows(
                trained['model'], train_rows, token_index, slot_vocab,
                slot_index, device)
            train_exact_full = (train_exact_count / train_exact_total
                                if train_exact_total else None)
            dev_results = tokenmodel.evaluate_rows_token(
                trained['model'], token_index, slot_vocab, dev_eval_rows,
                device, covered, confidence_threshold=0.0, beam_width=1)
            for result_row, dev_row in zip(dev_results, dev_eval_rows):
                result_row['answer_correct'] = _numeric_equal(
                    result_row.get('answer'), dev_row.get('expected_answer'))
            calibration = calibration_mod.calibrate_threshold_precision(
                dev_results, min_precision=args.min_precision)
            threshold = float(calibration['threshold'])
            _write(arm_out / 'confidence-calibration.json', calibration)
            sealed_summary = _evaluate_dataset(
                sealed_eval_rows, trained['model'], token_index, slot_vocab,
                device, covered, threshold, beam_width=3)
            exposed_summary = _evaluate_dataset(
                exposed_eval_rows, trained['model'], token_index, slot_vocab,
                device, covered, threshold, beam_width=3)
            svamp_summary = _evaluate_dataset(
                svamp_eval_rows, trained['model'], token_index, slot_vocab,
                device, covered, threshold, beam_width=args.svamp_beam_width)
            for key, summary in (('sealed', sealed_summary),
                                 ('exposed50', exposed_summary),
                                 ('svamp', svamp_summary)):
                _write(arm_out / f'{key}-results.json', dict(
                    version=VERSION, arm=arm_name,
                    note=('diagnostic arm; observed regression; no raw '
                          'question text'),
                    metrics=summary['metrics'], rows=summary['rows']))
            arm_entry = dict(
                arm=arm_name, config=config,
                train_rows_used=len(train_set),
                augmentation=('deterministic char-fallback tokenization for '
                              '25% word types on duplicate real train rows; '
                              'same labels/spelling; no new templates'
                              if config['augment'] else 'none'),
                parameters=trained['parameters'],
                checkpoint=str(checkpoint_path),
                checkpoint_sha256=checkpoint_sha,
                training_curve=curve_info,
                training_curve_full=full_curve,
                logs=trained['logs'],
                early_stop=trained['early_stop'],
                train_exact_full=train_exact_full,
                train_exact_full_count=train_exact_count,
                train_exact_full_total=train_exact_total,
                calibration=calibration,
                threshold=threshold,
                sealed=sealed_summary['metrics'],
                exposed50=exposed_summary['metrics'],
                svamp=svamp_summary['metrics'])
            arm_results[arm_name] = arm_entry
            print(f'159A arm={arm_name} params={trained["parameters"]} '
                  f'best_dev={trained["early_stop"]["best_score"]:.4f} '
                  f'train_exact_full={train_exact_full:.4f} '
                  f'sealed={sealed_summary["metrics"]["correct"]}/'
                  f'{sealed_summary["metrics"]["wrong"]}/'
                  f'{sealed_summary["metrics"]["active_abstentions"]}',
                  flush=True)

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

        arms_ok = bool(len(arm_results) == len(arm_names) and len(arm_names) > 0)
        all_curves = all(
            Path(item['training_curve']['csv']).is_file()
            and Path(item['training_curve']['svg']).is_file()
            and Path(item['training_curve_full']).is_file()
            for item in arm_results.values())
        all_loss_decreased = all(
            len(item['logs']) >= 2
            and item['logs'][-1]['train_loss'] < item['logs'][0]['train_loss']
            for item in arm_results.values())
        all_cal_ok = all(
            item['calibration'].get('dev_accepted_correct', 0) >= 1
            and item['calibration'].get('dev_precision') is not None
            and item['calibration']['dev_precision'] + 1e-12
            >= args.min_precision
            for item in arm_results.values())
        gates = dict(
            model_selfcheck=bool(model_check['all_ok']),
            calibration_selfcheck=bool(calibration_check['all_ok']),
            tokenizer_selfcheck=bool(tokenizer_check['all_ok']),
            tokenmodel_selfcheck=bool(tokenmodel_check['all_ok']),
            curriculum_selfcheck=bool(curriculum_check['all_ok']),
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
            arms_executed=bool(arms_ok),
            training_logs_reported=bool(all(
                len(item['logs']) > 0 for item in arm_results.values())),
            training_curves_written=bool(all_curves),
            training_loss_decreased_all_arms=bool(all_loss_decreased),
            checkpoint_sha_written=bool(all(
                len(item['checkpoint_sha256']) == 64
                for item in arm_results.values())),
            confidence_calibration_reported=bool(all_cal_ok),
            train_vs_dev_diagnostic_reported=bool(all(
                item['train_exact_full'] is not None
                for item in arm_results.values())),
            sealed_regression_reported=bool(all(
                item['sealed']['total'] > 0 for item in arm_results.values())),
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
        capability = 'PARTIAL' if (
            all(item['sealed']['correct'] > 0
                for item in arm_results.values())) else 'FAIL'
        result.update(
            status=('DIAGNOSTIC_COMPLETE' if all_gates
                    else 'PARTIAL_OR_FAILED'),
            capability_result=capability,
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            note=('159A plateau diagnosis: capacity sweep (small vs large) + '
                  'real-utterance char-fallback lexical augmentation; train '
                  'exact vs dev exact; same split as 158A; full logs; '
                  'promotion NONE.'),
            corpus=dict(csv=str(CORPUS_CSV), sha256=corpus_sha,
                        license_file=str(SVAMP_LICENSE),
                        license_sha256=license_sha,
                        license_acknowledged=True,
                        valid_rows=corpus['valid_rows'],
                        errors=corpus['errors'],
                        duplicates=corpus['duplicates'],
                        exposed50_overlap_dropped=corpus['forbidden_hits']),
            splits=splits_manifest,
            tokenizer=dict(vocab_size=len(token_vocab), min_freq=1,
                           built_from='real train split only'),
            augmentation=dict(
                method='deterministic char-fallback tokenization for 25% of '
                       'in-vocab word types on duplicate real train rows',
                train_original=len(train_rows),
                train_augmented=len(augmented_rows),
                label_or_spelling_changed=False,
                new_templates=False),
            arms=arm_results,
            lineage=lineage,
            gates=gates,
            seconds=round(time.monotonic() - started, 3))

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            ('Diagnostic plafon ~70%: capacitate mică vs mare vs augmentare '
             'lexicală din enunțuri reale; train exact vs dev exact; split '
             '158A; sealed/SVAMP observate; fără antrenament pe SVAMP/GSM8K; '
             'fără LLM extern; promotion NONE.'), '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{result['capability_result']}` "
            '(protocol success is not a capability PASS)',
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Sumar arme', '',
            '| armă | params | train_rows | best_dev | train_exact_full | '
            'sealed (C/W/A) | SVAMP (C/W/A) | exposed-50 (C/W/A) |',
            '|---|---:|---:|---:|---:|---|---|---|']
        for name, item in arm_results.items():
            lines.append(
                f"| {name} | {item['parameters']} | "
                f"{item['train_rows_used']} | "
                f"{item['early_stop']['best_score']:.4f} | "
                f"{item['train_exact_full']:.4f} | "
                f"{item['sealed']['correct']}/{item['sealed']['wrong']}/"
                f"{item['sealed']['active_abstentions']} | "
                f"{item['svamp']['correct']}/{item['svamp']['wrong']}/"
                f"{item['svamp']['active_abstentions']} | "
                f"{item['exposed50']['correct']}/"
                f"{item['exposed50']['wrong']}/"
                f"{item['exposed50']['active_abstentions']} |")
        lines += ['', '## Calibrare dev-only', '']
        for name, item in arm_results.items():
            lines.append(f"- **{name}**: `{item['calibration']}`")
        lines += ['', '## Training logs complete (toate armele)', '']
        for name, item in arm_results.items():
            lines += [f'### {name}', '',
                      f"Checkpoint: `{item['checkpoint']}` sha256 "
                      f"`{item['checkpoint_sha256']}`",
                      f"Early stop: `{item['early_stop']}`",
                      f"Train exact full (original train rows): "
                      f"`{item['train_exact_full']:.4f}` "
                      f"({item['train_exact_full_count']}/"
                      f"{item['train_exact_full_total']})", '']
            lines += _training_table(item['logs'])
            lines.append('')
        lines += ['## Gates', '']
        for key, value in gates.items():
            lines.append(f'- {key}: `{value}`')
        lines += ['', '## Limits', '',
                  '- Splitul este același ca 158A (salt NEXUS-158A); sealed-ul a fost deja observat în 158A, deci aici e doar regresie comparativă, nu unseen.',
                  '- Augmentarea lexicală schimbă doar suprafața de tokenizare (cuvânt vs caractere, aceeași ortografie și același program țintă); nu adaugă șabloane noi și nu schimbă semantica.',
                  '- SVAMP/exposed-50 sunt diagnostic/regresie observată; fără antrenament pe SVAMP/GSM8K; test oficial GSM8K sigilat; `promotion = NONE`; audit semantic uman în așteptare.', '']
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
            arms={name: dict(
                best_dev=item['early_stop']['best_score'],
                train_exact_full=item['train_exact_full'],
                sealed_correct=item['sealed']['correct'],
                sealed_wrong=item['sealed']['wrong'],
                svamp_correct=item['svamp']['correct'],
                svamp_wrong=item['svamp']['wrong'])
                for name, item in arm_results.items()},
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
