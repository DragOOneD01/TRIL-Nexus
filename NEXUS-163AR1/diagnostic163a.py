"""NEXUS-163AR1 diagnostic: separate natural-language grounding from
spec-to-program/native-execution competence, and error-analyze 162A.

R1 fix: set CUBLAS_WORKSPACE_CONFIG before importing torch/CUDA (163A crashed
in native access regression gate with deterministic CuBLAS error on CUDA >=10.2).
No training/weight updates; no GSM8K access; no external LLM.

Original 163A diagnostic: separate natural-language grounding from
spec-to-program/native-execution competence, and error-analyze 162A.

Arms on the same real salt=NEXUS-158A dev/sealed rows:
  A) structured_evidence_spec: curriculum-derived public evidence graph
     (157A serializer) -> fixed native synthesizer (157A strict gap guard) ->
     152B J1-J8 justification + native VM execution.
  B) raw_language_162a: frozen 162A concept model (encoder+ConceptMemory+
     pointers) on raw question text with its frozen precision threshold.
Also: 162A raw error decomposition (operation vs left/right pointer mistakes),
sealed full vs single-op split, and 8-contract HRL catalog availability audit
(144B/145B/146 used 8 contracts; 162A used only 4 op concepts and no HRL loop).
"""

import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import argparse
import ast
from fractions import Fraction
from hashlib import sha256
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
          str(ROOT / 'NEXUS-155A'), str(ROOT / 'NEXUS-158AR1'),
          str(ROOT / 'NEXUS-161A'), str(ROOT / 'NEXUS-162A'),
          str(ROOT / 'NEXUS-157A'), str(ROOT / 'NEXUS-147B-2'),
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
import grounding152b as grounding
import curriculum153cr3 as curriculum
import audit161a as audit161
import model162a as model162
import evidence157a as evidence157
import synthesis157a as synthesis157

if Path(q151.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 quantities151 was not loaded')
if Path(slot_runtime.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 slot_runtime151 was not loaded')
if Path(charbase.__file__).resolve().parent.name != 'NEXUS-149FR1':
    raise RuntimeError('149FR1 charmodel149fr1 was not loaded')
if Path(grounding.__file__).resolve().parent.name != 'NEXUS-152B':
    raise RuntimeError('152B grounding152b was not loaded')
if Path(curriculum.__file__).resolve().parent.name != 'NEXUS-153CR3R1':
    raise RuntimeError('153CR3R1 curriculum153cr3 was not loaded')
if Path(audit161.__file__).resolve().parent.name != 'NEXUS-161A':
    raise RuntimeError('161A audit161a was not loaded')
if Path(model162.__file__).resolve().parent.name != 'NEXUS-162A':
    raise RuntimeError('162A model162a was not loaded')
if Path(evidence157.__file__).resolve().parent.name != 'NEXUS-157A':
    raise RuntimeError('157A evidence157a was not loaded')
if Path(synthesis157.__file__).resolve().parent.name != 'NEXUS-157A':
    raise RuntimeError('157A synthesis157a was not loaded')

VERSION = 'NEXUS-163AR1'
CORPUS_CSV = (
    ROOT / 'external/real-datasets/SVAMP/data/mawps-asdiv-a_svamp/train.csv')
SVAMP_JSON = ROOT / 'external/real-datasets/SVAMP/SVAMP.json'
SVAMP_LICENSE = ROOT / 'external/real-datasets/SVAMP/LICENSE'
GSM_Q = ROOT / 'NEXUS-148B/runs/gsm8k-v1/questions.jsonl'
GSM_GOLD = ROOT / 'NEXUS-148B/runs/gsm8k-v1/evaluator-gold.json'
MODEL_162A_SUMMARY = ROOT / 'NEXUS-162A/runs/concept-math-v1/summary.json'
HRL_CATALOG_FILE = ROOT / 'nexus021r1.py'
HRL_REPORTS = (
    ('144B', ROOT / 'NEXUS-144B/runs/loop-v1/summary.json'),
    ('145B-R1', ROOT / 'NEXUS-145B-R1/runs/category-v1/summary.json'),
    ('146R2', ROOT / 'NEXUS-146R2/runs/language-v1/summary.json'),
)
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
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        '_nexus146_runner_163a', ROOT / 'NEXUS-146' / 'run.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_162a(device):
    if not MODEL_162A_SUMMARY.is_file():
        raise FileNotFoundError(MODEL_162A_SUMMARY)
    summary = json.loads(MODEL_162A_SUMMARY.read_text(encoding='utf-8'))
    checkpoint = Path(summary['training']['checkpoint'])
    if not checkpoint.is_file():
        raise FileNotFoundError(checkpoint)
    expected_sha = summary['training']['checkpoint_sha256']
    actual_sha = _sha(checkpoint)
    if actual_sha != expected_sha:
        raise RuntimeError('162A checkpoint SHA mismatch')
    ckpt = torch.load(checkpoint, map_location='cpu', weights_only=False)
    vocab = list(ckpt['token_vocab'])
    arch = dict(ckpt.get('architecture') or {})
    model_obj = model162.FactorMath162a(
        len(vocab),
        dim=arch.get('dim', 128), layers=arch.get('layers', 2),
        heads=arch.get('heads', 4), ff_dim=arch.get('ff_dim', 256),
        dropout=arch.get('dropout', 0.15),
        max_len=arch.get('max_len', model162.MAX_LEN))
    model_obj.load_state_dict(ckpt['model'])
    model_obj.to(device)
    model_obj.eval()
    return dict(
        model=model_obj, vocab=vocab,
        vocab_index={token: i for i, token in enumerate(vocab)},
        checkpoint=str(checkpoint), checkpoint_sha256=expected_sha,
        threshold=float(summary['confidence_calibration']['threshold']),
        summary=summary)


def _structured_spec_eval(rows):
    out_rows = []
    correct = wrong = active = program_exact = 0
    status_counts = {}
    for row in rows:
        quantities_values = row.get('quantities_values') or q151.extract_quantities(
            row['question'])
        tokens = evidence157.serialize_evidence(
            row['slot_program'], quantities_values)
        parsed = evidence157.build_evidence_from_tokens(row['question'], tokens)
        if not parsed['ok']:
            synth = dict(status=grounding.INSUFFICIENT_EVIDENCE, tokens=[],
                         answer=None, evidence_need=parsed['issues'],
                         issues=parsed['issues'])
        else:
            synth = synthesis157.synthesize_native(parsed['evidence'])
        status = synth.get('status')
        tokens = synth.get('tokens') or []
        answer = synth.get('answer') if status == grounding.JUSTIFIED else None
        exact = _numeric_equal(answer, row.get('expected_answer'))
        prog_exact = bool(tokens == row.get('slot_tokens'))
        if status == grounding.JUSTIFIED:
            if exact:
                correct += 1
            else:
                wrong += 1
        else:
            active += 1
        if prog_exact:
            program_exact += 1
        status_counts[status] = status_counts.get(status, 0) + 1
        out_rows.append(dict(
            id=row.get('id'), question_sha256=row.get('question_sha256'),
            status=status, tokens=tokens, answer=answer,
            evaluator_gold=row.get('expected_answer'),
            exact_match=exact, program_exact=prog_exact,
            evidence_need=synth.get('evidence_need') or [],
            issues=synth.get('issues') or []))
    total = len(rows)
    return dict(rows=out_rows, metrics=dict(
        total=total, correct=correct, wrong=wrong,
        active_abstentions=active, passive_abstentions=0,
        exact_accuracy=(correct / total if total else None),
        program_exact=program_exact,
        status_counts=status_counts))


def _raw_eval(rows, bundle, device, covered):
    proposals = [model162.propose(
        bundle['model'], row, bundle['vocab_index'], device, covered)
        for row in rows]
    summary = model162.summarize(rows, proposals, bundle['threshold'])
    return summary, proposals


def _error_analysis(rows, proposals):
    counts = {}
    examples = []

    def bump(key):
        counts[key] = counts.get(key, 0) + 1

    for row, proposal in zip(rows, proposals):
        gold = audit161.audit_row(row)
        if not gold.get('single_op') or not gold.get('pointer_ready'):
            continue
        gold_op = gold['operation']
        gold_left = gold['left_slot']
        gold_right = gold['right_slot']
        pred_op = proposal.get('op')
        pred_left = proposal.get('left_slot')
        pred_right = proposal.get('right_slot')
        raw_exact = bool(proposal.get('ok')
                         and pred_op == gold_op
                         and pred_left == gold_left
                         and pred_right == gold_right)
        accepted = bool(proposal.get('ok')
                        and proposal.get('confidence') is not None)
        if raw_exact:
            continue
        categories = []
        if pred_op != gold_op:
            categories.append('op_wrong')
        if pred_left != gold_left:
            categories.append('left_pointer_wrong')
        if pred_right != gold_right:
            categories.append('right_pointer_wrong')
        if pred_left == gold_right and pred_right == gold_left:
            categories.append('operands_swapped')
        if not proposal.get('ok'):
            categories.append('verification_or_pointer_mismatch')
        key = '+'.join(categories) if categories else 'other'
        bump(key)
        if accepted:
            bump('accepted_wrong_total')
        else:
            bump('abstained_raw_wrong_total')
        if len(examples) < 12:
            examples.append(dict(
                question_sha256=row.get('question_sha256'),
                gold_op=gold_op, pred_op=pred_op,
                gold_left=gold_left, gold_right=gold_right,
                pred_left=pred_left, pred_right=pred_right,
                categories=categories,
                confidence=proposal.get('confidence'),
                status='accepted' if accepted else 'abstained'))
    return dict(category_counts=counts, sample_examples=examples)


def _hrl_catalog_audit():
    text = HRL_CATALOG_FILE.read_text(encoding='utf-8')
    tree = ast.parse(text)
    catalog = None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == 'CATALOG':
                    try:
                        catalog = ast.literal_eval(node.value)
                    except Exception:
                        catalog = None
    entries = [row[0] for row in catalog] if isinstance(catalog, (list, tuple)) \
        else []
    reports = {}
    for name, path in HRL_REPORTS:
        if path.is_file():
            data = json.loads(path.read_text(encoding='utf-8'))
            reports[name] = dict(
                present=True, status=data.get('status'),
                capability_result=data.get('capability_result'),
                provenance_status=data.get('provenance_status'),
                hrl_calls_total=data.get('hrl_calls_total'),
                planner_calls_total=data.get('planner_calls_total'),
                training_updates=data.get('training_updates'))
        else:
            reports[name] = dict(present=False)
    return dict(
        catalog_file=str(HRL_CATALOG_FILE),
        catalog_sha256=_sha(HRL_CATALOG_FILE),
        contract_names=entries,
        contract_count=len(entries),
        reports=reports)


def selfcheck():
    row = dict(
        question='Milo has 10 pencils and receives 4 more.',
        slot_program=dict(op='add', a=0, b=1),
        slot_tokens=['add', 'q0', 'q1'],
        quantities_values=[10, 4],
        expected_answer='14', question_sha256='x')
    structured = _structured_spec_eval([row])['metrics']
    tokens = evidence157.serialize_evidence(
        row['slot_program'], row['quantities_values'])
    parsed = evidence157.build_evidence_from_tokens(row['question'], tokens)
    result = synthesis157.synthesize_native(parsed['evidence'])
    checks = dict(
        structured_spec_solves=bool(
            structured['correct'] == 1
            and structured['program_exact'] == 1),
        raw_evidence_roundtrip=bool(
            parsed['ok'] and result['status'] == grounding.JUSTIFIED
            and result['tokens'] == ['add', 'q0', 'q1']),
        numeric_equal=bool(_numeric_equal('14', '14')),
    )
    return dict(checks=checks, all_ok=all(checks.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--fit-dir', type=Path,
                        default=ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1')
    parser.add_argument('--license-ack', action='store_true')
    parser.add_argument('--svamp-beam-width', type=int, default=1)
    parser.add_argument('--skip-svamp', action='store_true')
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-163AR1/runs')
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
            raise RuntimeError('--license-ack required for real ASDiv/MAWPS '
                               'audit')
        for path in (CORPUS_CSV, SVAMP_LICENSE, GSM_Q, GSM_GOLD,
                     MODEL_162A_SUMMARY, HRL_CATALOG_FILE):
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

        device = torch.device(
            'cuda' if args.device == 'cuda' and torch.cuda.is_available()
            else 'cpu')
        bundle = _load_162a(device)
        covered = q151.covered_signatures(train_rows + dev_rows)

        dev_eval_rows = []
        for row in dev_rows:
            item = dict(row)
            item['skill'] = row.get('root_op') or 'unknown'
            dev_eval_rows.append(item)
        sealed_eval_rows = []
        for row in sealed_rows:
            item = dict(row)
            item['skill'] = row.get('root_op') or 'unknown'
            sealed_eval_rows.append(item)

        # Structured spec vs raw language on same real rows.
        struct_dev = _structured_spec_eval(dev_eval_rows)
        raw_dev_summary, raw_dev_props = _raw_eval(
            dev_eval_rows, bundle, device, covered)
        struct_sealed = _structured_spec_eval(sealed_eval_rows)
        raw_sealed_summary, raw_sealed_props = _raw_eval(
            sealed_eval_rows, bundle, device, covered)

        dev_single_idx = [
            i for i, row in enumerate(dev_eval_rows)
            if audit161.single_binary_op(row.get('slot_program')) is not None]
        sealed_single_idx = [
            i for i, row in enumerate(sealed_eval_rows)
            if audit161.single_binary_op(row.get('slot_program')) is not None]
        dev_single_rows = [dev_eval_rows[i] for i in dev_single_idx]
        raw_dev_single_props = [raw_dev_props[i] for i in dev_single_idx]
        raw_dev_single = model162.summarize(
            dev_single_rows, raw_dev_single_props, bundle['threshold'])
        sealed_single_rows = [sealed_eval_rows[i] for i in sealed_single_idx]
        raw_sealed_single_props = [raw_sealed_props[i]
                                   for i in sealed_single_idx]
        raw_sealed_single = model162.summarize(
            sealed_single_rows, raw_sealed_single_props, bundle['threshold'])

        # Error analysis on 162A raw single-op rows.
        errors_dev = _error_analysis(dev_single_rows, raw_dev_single_props)
        errors_sealed = _error_analysis(
            sealed_single_rows, raw_sealed_single_props)

        # Exposed-50 + SVAMP raw full regression (162A frozen).
        exposed_eval_rows = [dict(
            id=row['id'], question=row['question'],
            question_sha256=row['id'], skill='gsm8k_exposed_diagnostic',
            expected_answer=gold_rows.get(row['id'])) for row in exposed_rows]
        exposed_summary, _exposed_props = _raw_eval(
            exposed_eval_rows, bundle, device, covered)
        svamp_summary = None
        if not args.skip_svamp:
            svamp_items = json.loads(SVAMP_JSON.read_text(encoding='utf-8'))
            svamp_rows = []
            for item in svamp_items:
                body = str(item.get('Body', ''))
                question = str(item.get('Question', ''))
                full = (body + ' ' + question).strip()
                svamp_rows.append(dict(
                    id=str(item.get('ID')), question=full,
                    question_sha256=sha256(full.encode('utf-8')).hexdigest(),
                    skill=str(item.get('Type', 'unknown')),
                    expected_answer=item.get('Answer')))
            svamp_summary, _svamp_props = _raw_eval(
                svamp_rows, bundle, device, covered)

        hrl_audit = _hrl_catalog_audit()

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

        struct_dev_metrics = struct_dev['metrics']
        struct_sealed_metrics = struct_sealed['metrics']
        raw_dev_single_metrics = raw_dev_single['metrics']
        raw_sealed_single_metrics = raw_sealed_single['metrics']
        raw_sealed_full_metrics = raw_sealed_summary['metrics']
        structured_ok = bool(
            struct_dev_metrics['correct'] > 0
            and struct_sealed_metrics['correct'] > 0)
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
            frozen_162a_checkpoint_integrity=bool(
                bundle['checkpoint_sha256'] == _sha(bundle['checkpoint'])),
            structured_spec_arm_executed=bool(
                struct_dev_metrics['total'] > 0
                and struct_sealed_metrics['total'] > 0),
            structured_spec_correct_ge_1=bool(structured_ok),
            raw_language_arm_executed=bool(
                raw_dev_single_metrics['total'] > 0
                and raw_sealed_single_metrics['total'] > 0),
            error_analysis_reported=bool(
                errors_dev['category_counts'] or
                errors_sealed['category_counts']),
            hrl_8_contracts_detected=bool(hrl_audit['contract_count'] == 8),
            hrl_reports_present=bool(all(
                item.get('present') for item in hrl_audit['reports'].values())),
            exposed50_regression_reported=True,
            svamp_regression_reported=bool(svamp_summary is not None),
            no_training_performed=True,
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
        all_checks = all(checks.values())
        result.update(
            status=('GROUNDING_DIAGNOSTIC_COMPLETE' if all_checks
                    else 'PARTIAL_OR_FAILED'),
            capability_result='PARTIAL',
            provenance_status='VERIFIED' if all_checks else 'UNKNOWN',
            protocol_gates_all_true=bool(all_checks),
            note=('163A separation diagnostic: structured evidence spec vs raw '
                  'language 162A on same real rows; 162A error decomposition; '
                  '8-contract HRL catalog audit; no training; promotion NONE.'),
            corpus=dict(csv=str(CORPUS_CSV), sha256=_sha(CORPUS_CSV),
                        license_file=str(SVAMP_LICENSE),
                        license_sha256=_sha(SVAMP_LICENSE),
                        license_acknowledged=True,
                        valid_rows=corpus['valid_rows']),
            splits=splits_manifest,
            model_162a=dict(
                checkpoint=bundle['checkpoint'],
                checkpoint_sha256=bundle['checkpoint_sha256'],
                threshold=bundle['threshold']),
            comparison=dict(
                dev=dict(
                    total=len(dev_eval_rows),
                    single_op=len(dev_single_rows),
                    structured_spec=struct_dev_metrics,
                    raw_language_singleop=raw_dev_single_metrics),
                sealed=dict(
                    total=len(sealed_eval_rows),
                    single_op=len(sealed_single_rows),
                    structured_spec=struct_sealed_metrics,
                    raw_language_singleop=raw_sealed_single_metrics,
                    raw_language_full=raw_sealed_full_metrics)),
            error_analysis=dict(dev=errors_dev, sealed=errors_sealed),
            hrl_catalog=hrl_audit,
            exposed50_full=exposed_summary['metrics'],
            svamp_full=(svamp_summary['metrics']
                        if svamp_summary is not None else None),
            lineage=lineage, checks=checks,
            seconds=round(time.monotonic() - started, 3))

        _write(out / 'comparison.json', dict(
            version=VERSION, comparison=result['comparison'],
            error_analysis=result['error_analysis'],
            hrl_catalog=hrl_audit, model_162a=result['model_162a']))
        _write(out / 'raw-dev-full-results.json', dict(
            version=VERSION, note='162A raw-language full dev; no raw text',
            metrics=raw_dev_summary['metrics'],
            rows=raw_dev_summary['rows']))
        _write(out / 'raw-sealed-results.json', dict(
            version=VERSION, note='162A raw-language sealed full; no raw text',
            metrics=raw_sealed_full_metrics,
            rows=raw_sealed_summary['rows']))
        _write(out / 'raw-sealed-singleop-results.json', dict(
            version=VERSION, note='162A raw-language sealed single-op subset; '
                                  'diagnostic only; no raw text',
            metrics=raw_sealed_single_metrics,
            rows=raw_sealed_single['rows']))
        _write(out / 'structured-spec-sealed-results.json', dict(
            version=VERSION, note='structured evidence spec -> 157A synthesis '
                                  '-> J1-J8 -> native execution; no raw text',
            metrics=struct_sealed_metrics, rows=struct_sealed['rows']))

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            ('Diagnostic unde stăm: Arm A specificație structurată (graf de '
             'dovezi din curriculum → sinteză nativă 157A → J1–J8 → VM nativ) '
             'vs Arm B limbaj natural brut (model 162A frozen). Include error '
             'analysis 162A și audit catalog HRL 8 contracte; fără antrenament; '
             'promotion NONE.'), '',
            f"protocol_gates_all_true — `{all_checks}`",
            f"capability_result — `{result['capability_result']}` "
            '(protocol success is not a capability PASS)',
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Comparație directă pe aceleași rânduri reale', '',
            '| set | total | single-op | Arm A spec structurată (corect/greșit/abț) | '
            'Arm B limbaj brut single-op (corect/greșit/abț) | Arm B raw top |',
            '|---|---:|---:|---|---|---|']
        for label, total, single, struct_m, raw_m in (
                ('dev', len(dev_eval_rows), len(dev_single_rows),
                 struct_dev_metrics, raw_dev_single_metrics),
                ('sealed', len(sealed_eval_rows), len(sealed_single_rows),
                 struct_sealed_metrics, raw_sealed_single_metrics)):
            lines.append(
                f"| {label} | {total} | {single} | "
                f"{struct_m['correct']}/{struct_m['wrong']}/"
                f"{struct_m['active_abstentions']} "
                f"(exact {struct_m['exact_accuracy']}) | "
                f"{raw_m['correct']}/{raw_m['wrong']}/"
                f"{raw_m['active_abstentions']} "
                f"(exact {raw_m['exact_accuracy']}) | "
                f"{raw_m['raw_top_correct']}/{raw_m['total']} "
                f"({raw_m['raw_top_accuracy']}) |")
        lines += ['',
                  f"- **Sealed full raw 162A**: `{raw_sealed_full_metrics}`",
                  f"- **Exposed-50 raw 162A**: `{exposed_summary['metrics']}`",
                  f"- **SVAMP raw 162A**: "
                  f"`{svamp_summary['metrics'] if svamp_summary else 'not run'}`",
                  '', '## Error analysis 162A (raw single-op, unde a greșit)', '',
                  f"- dev categories: `{errors_dev['category_counts']}`",
                  f"- sealed categories: `{errors_sealed['category_counts']}`", '',
                  '## Catalog HRL 8 contracte', '',
                  f"- contracte detectate: `{hrl_audit['contract_count']}` "
                  f"`{hrl_audit['contract_names']}`",
                  f"- rapoarte 144B/145B/146: `{hrl_audit['reports']}`",
                  '- 162A a folosit doar 4 prototipuri de operație + 2 pointeri, '
                  'fără planner-ul HRL cu 8 contracte/verify_repair/memorie; '
                  '163A nu pretinde că a testat bucla HRL completă.', '',
                  '## Checks', '']
        lines += [f'- {key}: `{value}`' for key, value in checks.items()]
        lines += ['', '## Limits', '',
                  '- Arm A primește specificația structurată (graf de dovezi din '
                  'curriculum); Arm B primește doar textul brut. Nu e o '
                  'comparație între două modele identice, ci separă capacitatea '
                  'backend-ului simbolic/nativ de grounding-ul din limbaj.',
                  '- Arm B single-op e modelul 162A antrenat doar pe single-op; '
                  'rândurile multi-step din sealed full nu sunt suportate de '
                  '162A și sunt raportate separat/full.',
                  '- SVAMP/exposed-50 sunt regresie observată; fără antrenament '
                  'pe SVAMP/GSM8K; test oficial GSM8K sigilat; `promotion = '
                  'NONE`; audit semantic uman în așteptare.', '']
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
            struct_dev=struct_dev_metrics['exact_accuracy'],
            struct_sealed=struct_sealed_metrics['exact_accuracy'],
            raw_sealed_singleop=raw_sealed_single_metrics['raw_top_accuracy'],
            raw_sealed_full=raw_sealed_full_metrics['exact_accuracy'],
            folder=str(out)), ensure_ascii=True), flush=True)
        return 0 if all_checks else 2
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
