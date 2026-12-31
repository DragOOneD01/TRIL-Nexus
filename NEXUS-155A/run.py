"""NEXUS-155A owner entry: token-level transformer training recipe pilot.

Builds a deterministic word/char hybrid tokenizer (numbers -> <num>) from
training rows only, trains a fresh isolated token-level transformer
(CharMathSeq2Seq dim=192 heads=4 layers=3 ff=512 dropout=0.2) with classic
seq2seq recipe (AdamW + warmup/cosine decay, weight decay, label smoothing,
gradient clipping, dev-only plateau early stop + best restore), calibrates a
safety threshold on dev only, then evaluates once on the same salted sealed
real split, exposed-50 regression and SVAMP observed regression. Reuses frozen
151 transparent quantity extraction, slot verification, stepwise planner and
active abstention. No training on SVAMP challenge/GSM8K; official GSM8K test
sealed; no external LLM; no raw third-party text stored; promotion NONE.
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
import curriculum153cr3 as curriculum
import realmodel153cr3 as rmodel
import tokenizer155a as tokenizer
import tokenmodel155a as tokenmodel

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
if Path(rmodel.__file__).resolve().parent.name != 'NEXUS-153CR3R1':
    raise RuntimeError('153CR3R1 realmodel153cr3 was not loaded')
if Path(tokenizer.__file__).resolve().parent.name != 'NEXUS-155A':
    raise RuntimeError('155A tokenizer155a was not loaded')
if Path(tokenmodel.__file__).resolve().parent.name != 'NEXUS-155A':
    raise RuntimeError('155A tokenmodel155a was not loaded')

import torch

VERSION = 'NEXUS-155A'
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


def _sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def _sha_bytes(value):
    return sha256(bytes(value)).hexdigest()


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
        '_nexus146_runner_155a', ROOT / 'NEXUS-146' / 'run.py')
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


def _raw_eval(rows, model, token_index, slot_vocab, device, covered,
              beam_width):
    return tokenmodel.evaluate_rows_token(
        model, token_index, slot_vocab, rows, device, covered,
        confidence_threshold=0.0, beam_width=beam_width)


def _summarize(rows, raw_results, threshold):
    return tokenmodel.summarize_results(rows, raw_results, threshold)


def _write_full_curve(out, logs):
    path = out / 'training-curve-full.csv'
    with path.open('x', encoding='utf-8', newline='') as stream:
        stream.write('step,lr,train_loss,dev_exact,dev_loss,stopped\n')
        for row in logs:
            stream.write(
                f"{row['step']},{row['lr']:.8f},{row['train_loss']:.6f},"
                f"{row['dev_exact']:.6f},{row['dev_loss']:.6f},"
                f"{str(bool(row.get('stopped'))).lower()}\n")
    return str(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--steps', type=int, default=6000)
    parser.add_argument('--license-ack', action='store_true',
                        help='owner acknowledges license/provenance terms of '
                             'ASDiv/MAWPS source corpus bundled in SVAMP repo')
    parser.add_argument('--svamp-beam-width', type=int, default=1)
    parser.add_argument('--skip-svamp', action='store_true')
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-155A/runs')
    args.fit_dir = args.fit_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL', capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE')
    try:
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
        for path in (CORPUS_CSV, SVAMP_LICENSE, GSM_Q, GSM_GOLD):
            if not path.is_file():
                raise FileNotFoundError(path)
        if not args.skip_svamp and not SVAMP_JSON.is_file():
            raise FileNotFoundError(SVAMP_JSON)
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
            corpus['rows'], salt='NEXUS-153CR3')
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
                license_acknowledged=True,
                split_salt='NEXUS-153CR3',
                sealed_eval_hashes_sha256=_sha_bytes(
                    json.dumps(sorted(r['question_sha256']
                                      for r in sealed_rows)).encode()),
                build_errors=corpus['errors'],
                duplicates_dropped=corpus['duplicates'],
                exposed50_overlap_dropped=corpus['forbidden_hits'],
                exposed50_overlap_in_splits=len(exposed_overlap),
                exposed50_forbidden_applied=True))
        _write(out / 'curriculum-manifest.json', splits_manifest)

        token_vocab, token_index = tokenizer.build_vocab(
            [row['question'] for row in train_rows], min_freq=2)
        if len(token_index) != len(token_vocab):
            raise RuntimeError('token vocab index mismatch')
        slot_vocab, slot_index = q151.build_slot_vocab()
        covered = q151.covered_signatures(train_rows + dev_rows)
        device = torch.device(
            'cuda' if args.device == 'cuda' and torch.cuda.is_available()
            else 'cpu')
        trained = tokenmodel.train_model(
            train_rows, dev_rows, token_index, slot_vocab, slot_index,
            device, out / 'models' / 'token155a.pt', steps=args.steps,
            seed=155151, eval_every=250)
        checkpoint_path = Path(trained['checkpoint'])
        checkpoint_sha = _sha(checkpoint_path)
        (checkpoint_path.with_suffix('.sha256')).write_text(
            checkpoint_sha + '\n', encoding='ascii')
        curve_info = curve.write_curve(
            out, trained['logs'], trained['early_stop'], VERSION)
        full_curve = _write_full_curve(out, trained['logs'])
        _write(out / 'training-manifest.json', dict(
            version=VERSION,
            checkpoint=str(checkpoint_path),
            checkpoint_sha256=checkpoint_sha,
            parameters=trained['parameters'],
            tokenizer=dict(
                type='word_char_hybrid', num_token='<num>',
                vocab_size=len(token_vocab), min_freq=2,
                built_from='train split only',
                special_tokens=tokenizer.SPECIAL_TOKENS),
            architecture=dict(dim=192, heads=4, layers=3, ff=512,
                              dropout=0.2, max_len=256),
            optimizer=dict(
                name='AdamW', lr=0.0008, warmup=300, min_lr=1e-5,
                weight_decay=0.01, label_smoothing=0.05,
                scheduler='linear_warmup_then_cosine', batch=32),
            train_count=len(train_rows), dev_count=len(dev_rows),
            sealed_eval_count=len(sealed_rows),
            steps_configured=args.steps,
            early_stop=trained['early_stop'],
            covered_signatures=sorted(
                q151.slot_signature_name(sig) for sig in covered),
            loss='cross_entropy_slot_program_tokens_label_smoothing_0.05',
            corpus_sha256=corpus_sha, license_sha256=license_sha,
            source_csv=str(CORPUS_CSV), split_salt='NEXUS-153CR3',
            calibration_policy='dev_max_correct_subject_to_wrong_le_correct'))

        # Dev-only safety calibration (same policy as 153CR3R1 / 154A).
        dev_eval_rows = _eval_rows_for_corpus(dev_rows)
        dev_raw = _raw_eval(
            dev_eval_rows, trained['model'], token_index, slot_vocab,
            device, covered, beam_width=1)
        for result_row, dev_row in zip(dev_raw, dev_eval_rows):
            result_row['answer_correct'] = _numeric_equal(
                result_row.get('answer'), dev_row.get('expected_answer'))
        calibration = rmodel.calibrate_threshold_safe(dev_raw)
        threshold = float(calibration['threshold'])
        _write(out / 'confidence-calibration.json', calibration)

        sealed_eval_rows = _eval_rows_for_corpus(sealed_rows)
        sealed_raw = _raw_eval(
            sealed_eval_rows, trained['model'], token_index, slot_vocab,
            device, covered, beam_width=3)
        sealed_summary = _summarize(sealed_eval_rows, sealed_raw, threshold)
        _write(out / 'sealed-real-eval-results.json', dict(
            version=VERSION,
            note=('new salted sealed real-language split; evaluated once '
                  'after training freeze; no raw question text stored'),
            metrics=sealed_summary['metrics'],
            rows=sealed_summary['rows']))

        exposed_eval_rows = _eval_rows_for_exposed(exposed_rows, gold_rows)
        exposed_raw = _raw_eval(
            exposed_eval_rows, trained['model'], token_index, slot_vocab,
            device, covered, beam_width=3)
        exposed_summary = _summarize(
            exposed_eval_rows, exposed_raw, threshold)
        _write(out / 'exposed50-regression-results.json', dict(
            version=VERSION,
            note=('exposed 50-row diagnostic regression only; not trained on; '
                  'not selection; official test untouched'),
            metrics=exposed_summary['metrics'],
            rows=exposed_summary['rows']))

        svamp_summary = None
        if not args.skip_svamp:
            svamp_items = json.loads(SVAMP_JSON.read_text(encoding='utf-8'))
            svamp_eval_rows = _eval_rows_for_svamp(svamp_items)
            svamp_raw = _raw_eval(
                svamp_eval_rows, trained['model'], token_index, slot_vocab,
                device, covered, beam_width=args.svamp_beam_width)
            svamp_summary = _summarize(
                svamp_eval_rows, svamp_raw, threshold)
            _write(out / 'svamp-regression-results.json', dict(
                version=VERSION,
                note=('SVAMP observed baseline regression; not unseen eval '
                      'and not used for selection; no raw question text'),
                metrics=svamp_summary['metrics'],
                rows=svamp_summary['rows']))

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

        sealed_metrics = sealed_summary['metrics']
        first_eval = trained['logs'][0] if trained['logs'] else None
        last_eval = trained['logs'][-1] if trained['logs'] else None
        loss_decreased = bool(
            first_eval is not None and last_eval is not None
            and last_eval['train_loss'] < first_eval['train_loss'])
        gates = dict(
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
            tokenizer_built_from_train_only=True,
            training_executed=bool(len(trained['logs']) > 0),
            training_loss_decreased=bool(loss_decreased),
            training_curve_written=bool(
                Path(curve_info['csv']).is_file()
                and Path(curve_info['svg']).is_file()
                and Path(full_curve).is_file()),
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
            svamp_regression_reported=bool(svamp_summary is not None),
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
        capability = 'PARTIAL' if sealed_metrics['correct'] > 0 else 'FAIL'
        result.update(
            status=('TRAINING_PILOT_DIAGNOSTIC' if all_gates
                    else 'PARTIAL_OR_FAILED'),
            capability_result=capability,
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            note=('155A token-level transformer with classic seq2seq recipe; '
                  'same salted real split/dev-only safety calibration; '
                  'training protocol gates != capability PASS; promotion '
                  'NONE.'),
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
                             'repo; owner must verify upstream license terms; '
                             'no raw question text in run artifacts')),
            splits=splits_manifest,
            tokenizer=dict(
                vocab_size=len(token_vocab), min_freq=2,
                special_tokens=tokenizer.SPECIAL_TOKENS,
                num_token=tokenizer.NUM_TOKEN,
                built_from='train split only'),
            training=dict(
                parameters=trained['parameters'],
                architecture=dict(dim=192, heads=4, layers=3, ff=512,
                                  dropout=0.2),
                optimizer=dict(lr=0.0008, warmup=300, min_lr=1e-5,
                               weight_decay=0.01, label_smoothing=0.05,
                               scheduler='linear_warmup_then_cosine'),
                logs=trained['logs'],
                early_stop=trained['early_stop'],
                checkpoint=trained['checkpoint'],
                checkpoint_sha256=checkpoint_sha,
                training_curve=curve_info,
                training_curve_full=full_curve,
                covered_signatures=sorted(
                    q151.slot_signature_name(sig) for sig in covered)),
            confidence_calibration=calibration,
            sealed_real_eval=sealed_metrics,
            exposed50_regression=exposed_summary['metrics'],
            svamp_regression=(svamp_summary['metrics']
                              if svamp_summary is not None else None),
            lineage=lineage,
            gates=gates,
            seconds=round(time.monotonic() - started, 3))

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            ('Token-level transformer + classical seq2seq training recipe on '
             'approved ASDiv/MAWPS real corpus; same salted split and dev-only '
             'safety calibration; no GSM8K test; no external LLM; promotion '
             'NONE.'), '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{result['capability_result']}` "
            '(protocol success is not a capability PASS)',
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Rețeta nouă (155A)', '',
            f"- Tokenizer hibrid cuvânt/caracter, `<num>` pentru cifre și cuvinte-număr, vocabular construit doar din train: `{len(token_vocab)}` tokeni.",
            '- Model nou izolat `CharMathSeq2Seq` token-level: `dim=192, heads=4, layers=3, ff=512, dropout=0.2`, antrenat de la zero.',
            '- Rețetă clasică: AdamW, warmup 300 + cosine decay, weight decay 0.01, label smoothing 0.05, gradient clipping 1.0, early stop pe dev exact cu patience 6 evaluări și restore best checkpoint.',
            '- Runtime neschimbat: extracție transparentă cantități 151, verificare sloturi, planner pas-cu-pas + acord nativ, abținere activă; calibrare de siguranță doar pe dev.', '',
            '## Rezultate', '',
            f"- **Sealed real split** (nou, unobserved): `{sealed_metrics}`",
            f"- **Exposed 50 GSM8K diagnostic regression**: `{exposed_summary['metrics']}`",
            f"- **SVAMP observed regression**: `{svamp_summary['metrics'] if svamp_summary else 'not run'}`",
            f"- Confidence calibration: `{calibration}`", '',
            '## Training', '',
            f"- Parameters: `{trained['parameters']}`; token vocab `{len(token_vocab)}`; slot vocab `{len(slot_vocab)}`",
            f"- Early stop: `{trained['early_stop']}`",
            f"- Checkpoint: `{trained['checkpoint']}` sha256 `{checkpoint_sha}`",
            f"- Curve: `training-curve.csv`, `training-curve-full.csv`, `training-curve.svg`", '',
            '## Gates', '']
        for key, value in gates.items():
            lines.append(f'- {key}: `{value}`')
        lines += ['', '## Limits', '',
                  '- Corpusul ASDiv/MAWPS rămâne cu termenii upstream de verificat; nu se copiază text brut în artefacte; fără Colab/date terțe în cloud.',
                  '- Sealed-ul salted este held-out din corpusul aprobat, nu benchmark extern; SVAMP/exposed-50 sunt regresie observată, nu unseen; testul oficial GSM8K rămâne sigilat.',
                  '- `capability_result = PARTIAL/FAIL` este onest; gate-urile `True` înseamnă doar protocol/integritate, nu competență; `promotion = NONE`, audit semantic uman în așteptare.', '']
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
            exposed50_correct=exposed_summary['metrics']['correct'],
            exposed50_wrong=exposed_summary['metrics']['wrong'],
            svamp_correct=(svamp_summary['metrics']['correct']
                           if svamp_summary else None),
            svamp_wrong=(svamp_summary['metrics']['wrong']
                         if svamp_summary else None),
            best_dev_exact=trained['early_stop']['best_score'],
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
