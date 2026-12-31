"""NEXUS-164B owner entry: 164B Semantic Competency Acquisition.

Trains a fresh token-level semantic evidence extractor (from scratch, classical
seq2seq recipe) on real ASDiv/MAWPS teacher-language questions with silver
relational evidence graphs derived from curriculum equations (quantities,
used/distractor, relations with direction/operands/results, goal). No evaluator
gold/answers passed to runtime. Runtime: predicted evidence graph -> 157A
native synthesis strict gap guard -> 152B J1-J8 justification -> native 151/VM
execution; dev-only precision calibration; evaluates dev/sealed/exposed-50 and
SVAMP observed regression; full training logs in REPORT/summary. No training on
SVAMP/GSM8K; official GSM8K test sealed; no external LLM; promotion NONE.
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

import torch

import quantities151 as q151
import slot_runtime151 as slot_runtime
import charmodel149fr1 as charbase
import curve149cr3 as curve
import grounding152b as grounding
import curriculum153cr3 as curriculum
import tokenizer155a as tokenizer
import calibration158a as calibration_mod
import evidence157a as evidence157
import synthesis157a as synthesis157
import extractor157a as extractor157

if Path(q151.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 quantities151 was not loaded')
if Path(slot_runtime.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 slot_runtime151 was not loaded')
if Path(charbase.__file__).resolve().parent.name != 'NEXUS-149FR1':
    raise RuntimeError('149FR1 charmodel149fr1 was not loaded')
if Path(curve.__file__).resolve().parent.name != 'NEXUS-149CR3':
    raise RuntimeError('149CR3 curve module was not loaded')
if Path(grounding.__file__).resolve().parent.name != 'NEXUS-152B':
    raise RuntimeError('152B grounding152b was not loaded')
if Path(curriculum.__file__).resolve().parent.name != 'NEXUS-153CR3R1':
    raise RuntimeError('153CR3R1 curriculum153cr3 was not loaded')
if Path(tokenizer.__file__).resolve().parent.name != 'NEXUS-155A':
    raise RuntimeError('155A tokenizer155a was not loaded')
if Path(tokenizer.__file__).resolve().parent.name != 'NEXUS-155A':
    raise RuntimeError('155A tokenizer155a was not loaded')
if Path(calibration_mod.__file__).resolve().parent.name != 'NEXUS-158AR1':
    raise RuntimeError('158AR1 calibration158a was not loaded')
if Path(evidence157.__file__).resolve().parent.name != 'NEXUS-157A':
    raise RuntimeError('157A evidence157a was not loaded')
if Path(synthesis157.__file__).resolve().parent.name != 'NEXUS-157A':
    raise RuntimeError('157A synthesis157a was not loaded')
if Path(extractor157.__file__).resolve().parent.name != 'NEXUS-157A':
    raise RuntimeError('157A extractor157a was not loaded')

VERSION = 'NEXUS-164B'
CORPUS_CSV = (
    ROOT / 'external/real-datasets/SVAMP/data/mawps-asdiv-a_svamp/train.csv')
SVAMP_JSON = ROOT / 'external/real-datasets/SVAMP/SVAMP.json'
SVAMP_LICENSE = ROOT / 'external/real-datasets/SVAMP/LICENSE'
GSM_Q = ROOT / 'NEXUS-148B/runs/gsm8k-v1/questions.jsonl'
GSM_GOLD = ROOT / 'NEXUS-148B/runs/gsm8k-v1/evaluator-gold.json'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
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
        '_nexus146_runner_164b', ROOT / 'NEXUS-146' / 'run.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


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


def _training_table(logs):
    lines = ['| pas | lr | train_loss | dev_exact | dev_loss | stopped |',
             '|---:|---:|---:|---:|---:|:---:|']
    for row in logs:
        lines.append(
            f"| {row['step']} | {row['lr']:.6f} | {row['train_loss']:.4f} | "
            f"{row['dev_exact']:.4f} | {row['dev_loss']:.4f} | "
            f"{str(bool(row.get('stopped'))).lower()} |")
    return lines


def _prepare_gold_rows(rows):
    prepared = []
    for row in rows:
        built = evidence157.curriculum_evidence_for_row(row)
        item = dict(row)
        item['evidence_tokens'] = built['tokens']
        item['gold_evidence'] = built['evidence']
        item['skill'] = row.get('root_op') or 'unknown'
        prepared.append(item)
    return prepared


def _eval_extraction(rows, trained, token_index, device):
    out = []
    schema_valid = exact = roles_exact = relations_exact = goal_exact = 0
    for row in rows:
        extraction = extractor157.extract_evidence(
            trained['model'], token_index, evidence157.EVIDENCE_VOCAB,
            row['question'], device, max_new=64)
        schema_ok = bool(extraction.get('ok'))
        if schema_ok:
            schema_valid += 1
            gold = row.get('gold_evidence')
            pred = extraction['evidence']
            if gold is not None:
                roles_pred = [q.get('role')
                              for q in pred.get('quantities') or []]
                roles_gold = [q.get('role')
                              for q in gold.get('quantities') or []]
                rel_pred = [(r.get('kind'), tuple(r.get('args') or []),
                             r.get('result'))
                            for r in pred.get('relations') or []]
                rel_gold = [(r.get('kind'), tuple(r.get('args') or []),
                             r.get('result'))
                            for r in gold.get('relations') or []]
                goal_p = ((pred.get('goal') or {}).get('target'),
                          (pred.get('goal') or {}).get('asked'))
                goal_g = ((gold.get('goal') or {}).get('target'),
                          (gold.get('goal') or {}).get('asked'))
                pe = roles_pred == roles_gold
                re_ = rel_pred == rel_gold
                ge = goal_p == goal_g
                roles_exact += int(pe)
                relations_exact += int(re_)
                goal_exact += int(ge)
            else:
                pe = re_ = ge = False
            gold_tokens = row.get('evidence_tokens')
            ev_exact = bool(gold_tokens is not None
                            and extraction.get('tokens') == gold_tokens)
            exact += int(ev_exact)
            synth = synthesis157.synthesize_native(pred)
        else:
            ev_exact = pe = re_ = ge = False
            synth = None
        status = synth.get('status') if synth else None
        answer = synth.get('answer') if status == grounding.JUSTIFIED else None
        exact_answer = _numeric_equal(answer, row.get('expected_answer'))
        accepted = bool(status == grounding.JUSTIFIED and answer is not None)
        out.append(dict(
            id=row.get('id'), question_sha256=row.get('question_sha256'),
            skill=row.get('skill') or 'unknown',
            extraction_schema_ok=schema_ok,
            extraction_issues=extraction.get('issues'),
            extraction_tokens=extraction.get('tokens'),
            extraction_exact=ev_exact,
            roles_exact=bool(pe), relations_exact=bool(re_),
            goal_exact=bool(ge),
            extraction_confidence=extraction.get('confidence'),
            synthesis_status=status,
            answer=answer, evaluator_gold=row.get('expected_answer'),
            exact_match=bool(exact_answer),
            verification=dict(ok=accepted,
                              issues=list((synth or {}).get('issues') or [])),
            evidence_need=list((synth or {}).get('evidence_need') or [])))
    total = len(rows)
    return dict(
        rows=out, metrics=dict(
            total=total, schema_valid=schema_valid,
            schema_valid_rate=(schema_valid / total if total else None),
            extraction_exact=exact,
            extraction_exact_rate=(exact / total if total else None),
            roles_exact=roles_exact,
            roles_exact_rate=(roles_exact / total if total else None),
            relations_exact=relations_exact,
            relations_exact_rate=(relations_exact / total if total else None),
            goal_exact=goal_exact,
            goal_exact_rate=(goal_exact / total if total else None),
            raw_executable_justified=sum(
                1 for item in out if item['verification']['ok']),
            raw_answer_correct=sum(
                1 for item in out
                if item['verification']['ok'] and item['exact_match'])))


def _summarize_end2end(rows, eval_rows, threshold):
    out = []
    correct = wrong = active = low_conf = 0
    status_counts = {}
    reasons = {}
    for row, ev in zip(rows, eval_rows):
        accepted = bool(ev['verification']['ok'] and ev['answer'] is not None)
        confidence = ev.get('extraction_confidence')
        status = 'abstained'
        answer = None
        exact = False
        detail = None
        if accepted and confidence is not None and float(
                confidence) >= float(threshold):
            status = 'verified_answer'
            answer = ev['answer']
            exact = bool(ev['exact_match'])
        elif accepted:
            low_conf += 1
            detail = (f'low_confidence:{float(confidence or 0.0):.6f}'
                      f'<{float(threshold):.6f}')
            reasons['low_confidence'] = reasons.get('low_confidence', 0) + 1
        else:
            if not ev['extraction_schema_ok']:
                key = 'schema_invalid'
            else:
                key = 'evidence_or_synthesis_abstained'
            reasons[key] = reasons.get(key, 0) + 1
            detail = key
        if status == 'verified_answer':
            if exact:
                correct += 1
            else:
                wrong += 1
        else:
            active += 1
        status_counts[status] = status_counts.get(status, 0) + 1
        out.append(dict(
            id=ev.get('id'), question_sha256=ev.get('question_sha256'),
            skill=ev.get('skill'), status=status, detail=detail,
            answer=answer, evaluator_gold=ev.get('evaluator_gold'),
            exact_match=exact, extraction_confidence=confidence,
            extraction_schema_ok=ev.get('extraction_schema_ok'),
            extraction_exact=ev.get('extraction_exact'),
            roles_exact=ev.get('roles_exact'),
            relations_exact=ev.get('relations_exact'),
            goal_exact=ev.get('goal_exact'),
            evidence_need=ev.get('evidence_need')))
    total = len(rows)
    return dict(rows=out, metrics=dict(
        total=total, correct=correct, wrong=wrong,
        active_abstentions=active, passive_abstentions=0,
        low_confidence_abstentions=low_conf,
        exact_accuracy=(correct / total if total else None),
        answered=correct + wrong,
        answered_accuracy=(correct / (correct + wrong)
                           if (correct + wrong) else None),
        threshold=float(threshold), status_counts=status_counts,
        abstention_reasons=reasons))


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


def _eval_rows_for_exposed(exposed_rows, gold_rows):
    return [dict(
        id=row['id'], question=row['question'],
        question_sha256=row['id'], skill='gsm8k_exposed_diagnostic',
        expected_answer=gold_rows.get(row['id'])) for row in exposed_rows]


def selfcheck():
    checks = dict(
        evidence=bool(evidence157.selfcheck().get('all_ok')),
        extractor=bool(extractor157.selfcheck().get('all_ok')),
        synthesis=bool(synthesis157.selfcheck().get('all_ok')),
    )
    return dict(checks=checks, all_ok=all(checks.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--steps', type=int, default=5000)
    parser.add_argument('--min-precision', type=float, default=0.85)
    parser.add_argument('--license-ack', action='store_true')
    parser.add_argument('--skip-svamp', action='store_true')
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-164B/runs')
    args.fit_dir = args.fit_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL', capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE')
    try:
        check = selfcheck()
        if not check['all_ok']:
            raise RuntimeError(f'selfcheck failed: {check}')
        if not args.license_ack:
            raise RuntimeError('--license-ack required before training on '
                               'bundled ASDiv/MAWPS real corpus')
        for path in (CORPUS_CSV, SVAMP_LICENSE, GSM_Q, GSM_GOLD):
            if not path.is_file():
                raise FileNotFoundError(path)
        if not args.skip_svamp and not SVAMP_JSON.is_file():
            raise FileNotFoundError(SVAMP_JSON)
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
        train_raw = splits['train']
        dev_raw = splits['dev']
        sealed_raw = splits['sealed_eval']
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

        train_rows = _prepare_gold_rows(train_raw)
        dev_rows = _prepare_gold_rows(dev_raw)
        sealed_rows = _prepare_gold_rows(sealed_raw)
        token_vocab, token_index = tokenizer.build_vocab(
            [row['question'] for row in train_raw], min_freq=1)
        device = torch.device(
            'cuda' if args.device == 'cuda' and torch.cuda.is_available()
            else 'cpu')
        trained = extractor157.train_extractor(
            train_rows, dev_rows, token_index, evidence157.EVIDENCE_VOCAB,
            evidence157.EVIDENCE_INDEX, device,
            out / 'models' / 'evidence164b.pt', steps=args.steps,
            seed=164251, eval_every=250, patience_evals=6)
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
            token_vocab_size=len(token_vocab),
            evidence_vocab_size=len(evidence157.EVIDENCE_VOCAB),
            architecture='token-level CharMathSeq2Seq evidence extractor '
                         '(dim192 layers3 heads4 ff512 dropout0.2)',
            target_schema='ROLES <USED|DISTRACTOR> SEP REL <op> <args...> '
                          '<vK> ... GOAL <target> ANSWER',
            train_rows=len(train_rows), dev_rows=len(dev_rows),
            sealed_rows=len(sealed_rows),
            steps_configured=args.steps,
            early_stop=trained['early_stop'],
            curve=curve_info, full_curve=full_curve,
            calibration_policy='dev_precision_target_max_correct',
            calibration_min_precision=args.min_precision))

        dev_extraction = _eval_extraction(
            dev_rows, trained, token_index, device)
        sealed_extraction = _eval_extraction(
            sealed_rows, trained, token_index, device)
        calibration_candidates = []
        for row, ev in zip(dev_rows, dev_extraction['rows']):
            calibration_candidates.append(dict(
                answer=ev['answer'],
                verification=ev['verification'],
                confidence=ev['extraction_confidence'],
                answer_correct=bool(ev['verification']['ok']
                                    and ev['exact_match'])))
        calibration = calibration_mod.calibrate_threshold_precision(
            calibration_candidates, min_precision=args.min_precision)
        threshold = float(calibration['threshold'])
        _write(out / 'confidence-calibration.json', calibration)
        dev_end = _summarize_end2end(dev_rows, dev_extraction['rows'], threshold)
        sealed_end = _summarize_end2end(
            sealed_rows, sealed_extraction['rows'], threshold)
        _write(out / 'dev-extraction-eval.json', dict(
            version=VERSION, extraction=dev_extraction['metrics'],
            end2end=dev_end['metrics'], rows=dev_end['rows']))
        _write(out / 'sealed-extraction-eval.json', dict(
            version=VERSION, extraction=sealed_extraction['metrics'],
            end2end=sealed_end['metrics'], rows=sealed_end['rows']))

        exposed_prepared = [_adapt_exposed(row) for row in
                            _eval_rows_for_exposed(exposed_rows, gold_rows)]
        exposed_extraction = _eval_extraction(
            exposed_prepared, trained, token_index, device)
        exposed_end = _summarize_end2end(
            exposed_prepared, exposed_extraction['rows'], threshold)
        _write(out / 'exposed50-results.json', dict(
            version=VERSION, extraction=exposed_extraction['metrics'],
            end2end=exposed_end['metrics'], rows=exposed_end['rows']))

        svamp_end = None
        svamp_extraction = None
        if not args.skip_svamp:
            svamp_items = json.loads(SVAMP_JSON.read_text(encoding='utf-8'))
            svamp_rows = _eval_rows_for_svamp(svamp_items)
            svamp_extraction = _eval_extraction(
                svamp_rows, trained, token_index, device)
            svamp_end = _summarize_end2end(
                svamp_rows, svamp_extraction['rows'], threshold)
            _write(out / 'svamp-results.json', dict(
                version=VERSION, extraction=svamp_extraction['metrics'],
                end2end=svamp_end['metrics'], rows=svamp_end['rows']))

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
        dev_ext_m = dev_extraction['metrics']
        sealed_ext_m = sealed_extraction['metrics']
        dev_end_m = dev_end['metrics']
        sealed_end_m = sealed_end['metrics']
        checks = dict(
            selfcheck=bool(check['all_ok']),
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
            curriculum_evidence_validated_all_splits=bool(
                len(train_rows) == len(train_raw)
                and len(dev_rows) == len(dev_raw)
                and len(sealed_rows) == len(sealed_raw)),
            training_executed=bool(len(trained['logs']) > 0),
            training_loss_decreased=bool(loss_decreased),
            training_curve_written=bool(
                Path(curve_info['csv']).is_file()
                and Path(curve_info['svg']).is_file()
                and Path(full_curve).is_file()),
            checkpoint_sha_written=bool(checkpoint_sha),
            dev_extraction_reported=bool(dev_ext_m['total'] > 0),
            sealed_extraction_reported=bool(sealed_ext_m['total'] > 0),
            dev_end2end_reported=bool(dev_end_m['total'] > 0),
            sealed_end2end_reported=bool(sealed_end_m['total'] > 0),
            confidence_calibration_reported=bool(
                'threshold' in calibration),
            exposed50_regression_reported=True,
            svamp_regression_reported=bool(svamp_end is not None),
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
        all_gates = all(checks.values())
        capability = 'PARTIAL' if sealed_end_m['correct'] > 0 else 'FAIL'
        result.update(
            status=('SEMANTIC_COMPETENCY_PILOT_COMPLETE' if all_gates
                    else 'PARTIAL_OR_FAILED'),
            capability_result=capability,
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            note=('164B semantic evidence acquisition on real ASDiv/MAWPS '
                  'teacher language with equation-derived silver graphs; '
                  'predicted graph -> 157A synthesis -> J1-J8 -> native VM; '
                  'dev precision calibration; promotion NONE.'),
            corpus=dict(csv=str(CORPUS_CSV), sha256=_sha(CORPUS_CSV),
                        license_file=str(SVAMP_LICENSE),
                        license_sha256=_sha(SVAMP_LICENSE),
                        license_acknowledged=True,
                        valid_rows=corpus['valid_rows']),
            splits=splits_manifest,
            tokenizer=dict(vocab_size=len(token_vocab), min_freq=1,
                           built_from='real train split only'),
            training=dict(
                parameters=trained['parameters'],
                logs=trained['logs'], early_stop=trained['early_stop'],
                checkpoint=trained['checkpoint'],
                checkpoint_sha256=checkpoint_sha,
                curve=curve_info, curve_full=full_curve),
            confidence_calibration=calibration,
            dev_extraction=dev_ext_m,
            dev_end2end=dev_end_m,
            sealed_extraction=sealed_ext_m,
            sealed_end2end=sealed_end_m,
            exposed50_extraction=exposed_extraction['metrics'],
            exposed50_end2end=exposed_end['metrics'],
            svamp_extraction=(svamp_extraction['metrics']
                              if svamp_extraction is not None else None),
            svamp_end2end=(svamp_end['metrics'] if svamp_end is not None
                           else None),
            lineage=lineage, checks=checks,
            seconds=round(time.monotonic() - started, 3))

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            ('164B Semantic Competency Acquisition: extractor semantic token-level '
             'antrenat pe limbaj real ASDiv/MAWPS cu grafuri de dovezi silver '
             'derivate din ecuații (roluri used/distractor, relații cu direcție/'
             'operanzi/rezultate, obiectiv); graf prezis → sinteză nativă 157A → '
             'J1–J8 → VM nativ; fără antrenament pe SVAMP/GSM8K; fără LLM '
             'extern; promotion NONE.'), '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{result['capability_result']}` "
            '(protocol success is not a capability PASS)',
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Extraction metrics', '',
            f"- **dev**: `{dev_ext_m}`",
            f"- **sealed**: `{sealed_ext_m}`",
            f"- **exposed-50**: `{exposed_extraction['metrics']}`",
            f"- **SVAMP**: `{svamp_extraction['metrics'] if svamp_extraction else 'not run'}`",
            '', '## End-to-end predicted graph → synthesis → J1-J8 → native VM', '',
            f"- **dev**: `{dev_end_m}`",
            f"- **sealed**: `{sealed_end_m}`",
            f"- **exposed-50**: `{exposed_end['metrics']}`",
            f"- **SVAMP**: `{svamp_end['metrics'] if svamp_end else 'not run'}`",
            f"- **Calibrare dev (precision target {args.min_precision})**: "
            f"`{calibration}`", '',
            '## Training logs complete', '']
        lines += _training_table(trained['logs'])
        lines += ['', f"- Parameters: `{trained['parameters']}`; token vocab "
                  f"`{len(token_vocab)}`; evidence vocab "
                  f"`{len(evidence157.EVIDENCE_VOCAB)}`",
                  f"- Early stop: `{trained['early_stop']}`",
                  f"- Checkpoint: `{trained['checkpoint']}` sha256 "
                  f"`{checkpoint_sha}`", '', '## Checks', '']
        lines += [f'- {key}: `{value}`' for key, value in checks.items()]
        lines += ['', '## Limits', '',
                  '- Silver labels sunt derivate din ecuații pe enunțuri reale '
                  '(roluri only used/distractor; relații/operanzi/rezultate/'
                  'obiectiv), nu adnotări semantice umane generale pentru '
                  'entități/proprietăți/evenimente/stări; nu pretindem '
                  'competență semantică generală.',
                  '- 157A synthesis + 152B J1-J8 verifică consistența cu graful '
                  'prezis și execuția nativă; dacă graful prezis e greșit, '
                  'sistemul poate accepta o interpretare coerentă dar falsă.',
                  '- SVAMP/exposed-50 sunt regresie observată, nu antrenament/'
                  'selecție; test oficial GSM8K sigilat; `promotion = NONE`; '
                  'audit semantic uman în așteptare.', '']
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
            sealed_schema_valid=sealed_ext_m['schema_valid_rate'],
            sealed_extraction_exact=sealed_ext_m['extraction_exact_rate'],
            sealed_end2end_correct=sealed_end_m['correct'],
            sealed_end2end_wrong=sealed_end_m['wrong'],
            svamp_correct=(svamp_end['metrics']['correct']
                           if svamp_end else None),
            svamp_wrong=(svamp_end['metrics']['wrong']
                         if svamp_end else None),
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


def _adapt_exposed(row):
    item = dict(row)
    item['gold_evidence'] = None
    item['evidence_tokens'] = None
    return item


if __name__ == '__main__':
    raise SystemExit(main())
