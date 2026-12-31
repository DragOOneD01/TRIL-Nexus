"""NEXUS-154A — pre-René method vs current method head-to-head pilot.

Pre-René method: frozen NEXUS-151 slot-program model (trained from scratch on
our own synthetic slot curriculum), its original synthetic covered-signature
set, transparent quantity extraction/verification/stepwise native execution and
active abstention. No evidence-graph/J1-J8 layer, no real-corpus training.

Current method: frozen NEXUS-153CR3R1 continuation checkpoint (warm-started from
151, trained on the approved real ASDiv/MAWPS source corpus with salted split),
when its run checkpoint is available; otherwise the current arm is reported as
not available and the comparison stays incomplete (fail honest).

Both arms are evaluated on exactly the same new salted sealed real split,
exposed-50 regression and SVAMP observed regression, with the same dev-only
safety calibration policy (max accepted correct subject to wrong <= correct;
fallback abstain-all). No optimization/training is performed here; all
historical checkpoints/runs are read-only; no raw third-party text stored;
no GSM8K test access; no external LLM; promotion NONE.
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
import slotmodel151 as slotmodel
import curriculum153cr3 as curriculum
import realmodel153cr3 as rmodel

if Path(math_runtime149b.__file__).resolve().parent.name != 'NEXUS-149BR1':
    raise RuntimeError('fixed 149BR1 math_runtime149b was not loaded')
if Path(q151.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 quantities151 was not loaded')
if Path(slot_runtime.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 slot_runtime151 was not loaded')
if Path(charbase.__file__).resolve().parent.name != 'NEXUS-149FR1':
    raise RuntimeError('149FR1 charmodel149fr1 was not loaded')
if Path(slotmodel.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 slotmodel151 was not loaded')
if Path(curriculum.__file__).resolve().parent.name != 'NEXUS-153CR3R1':
    raise RuntimeError('153CR3R1 curriculum153cr3 was not loaded')
if Path(rmodel.__file__).resolve().parent.name != 'NEXUS-153CR3R1':
    raise RuntimeError('153CR3R1 realmodel153cr3 was not loaded')

import torch

VERSION = 'NEXUS-154A'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
PRE_CKPT = ROOT / 'NEXUS-151/runs/slot-v1/models/slot151.pt'
PRE_SHA = 'fee0a108420607f6d0f8fb1e499cb66fd8bdfd15bb2054bb8b2105f43e4d3eeb'
PRE_SUMMARY = ROOT / 'NEXUS-151/runs/slot-v1/summary.json'
CURRENT_DEFAULT_GLOB = 'NEXUS-153CR3R1/runs/*/models/real153cr3.pt'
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
    ('151', PRE_CKPT, PRE_SHA),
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


def _torch_load(path):
    try:
        return torch.load(path, map_location='cpu', weights_only=False)
    except TypeError:
        return torch.load(path, map_location='cpu')


_SIG_TOKEN_RE = re.compile(r'[A-Za-z_][A-Za-z0-9_]*|[(),]')


def parse_signature_name(text):
    """Parse a slot_signature_name string back into a signature tuple."""
    tokens = _SIG_TOKEN_RE.findall(str(text))
    if ''.join(tokens) != str(text).replace(' ', ''):
        raise ValueError(f'bad signature characters: {text!r}')
    position = [0]

    def parse():
        if position[0] >= len(tokens):
            raise ValueError('incomplete signature')
        token = tokens[position[0]]
        position[0] += 1
        if token == 'q':
            return ('q',)
        if token in ('add', 'sub', 'mul', 'div'):
            if tokens[position[0]:position[0] + 1] != ['(']:
                raise ValueError('expected (')
            position[0] += 1
            left = parse()
            if tokens[position[0]:position[0] + 1] != [',']:
                raise ValueError('expected ,')
            position[0] += 1
            right = parse()
            if tokens[position[0]:position[0] + 1] != [')']:
                raise ValueError('expected )')
            position[0] += 1
            return (token, left, right)
        if token == 'frac_of':
            if tokens[position[0]:position[0] + 1] != ['(']:
                raise ValueError('expected (')
            position[0] += 1
            value = parse()
            if tokens[position[0]:position[0] + 1] != [',']:
                raise ValueError('expected ,')
            position[0] += 1
            p = parse()
            if tokens[position[0]:position[0] + 1] != [',']:
                raise ValueError('expected ,')
            position[0] += 1
            q = parse()
            if tokens[position[0]:position[0] + 1] != [')']:
                raise ValueError('expected )')
            position[0] += 1
            return (token, value, p, q)
        raise ValueError(f'unknown signature token: {token}')

    signature = parse()
    if position[0] != len(tokens):
        raise ValueError('trailing signature tokens')
    if q151.slot_signature_name(signature) != str(text).replace(' ', ''):
        raise ValueError('signature roundtrip mismatch')
    return signature


def selfcheck():
    program = q151.parse_slot_program(['add', 'mul', 'q0', 'q1', 'q2'])
    name = q151.slot_signature_name(q151.slot_program_signature(program))
    parsed = parse_signature_name(name)
    frac_name = 'sub(q,frac_of(q,q,q))'
    frac_parsed = parse_signature_name(frac_name)
    checks = dict(
        signature_roundtrip=bool(
            q151.slot_signature_name(parsed) == name
            and q151.slot_signature_name(frac_parsed) == frac_name),
        bad_signature_rejected=bool(_reject_bad_signature()),
        numeric_equal_fraction=bool(
            _numeric_equal('37/2', '18.5')
            and not _numeric_equal('24', '5')),
    )
    return dict(checks=checks, all_ok=all(checks.values()))


def _reject_bad_signature():
    try:
        parse_signature_name('add(q,q')
    except ValueError:
        return True
    return False


def _load_model(path, device):
    ckpt = _torch_load(path)
    char_vocab = list(ckpt['char_vocab'])
    slot_vocab = list(ckpt['program_vocab'])
    model = charbase.CharMathSeq2Seq(
        len(char_vocab), len(slot_vocab),
        dim=ckpt['dim'], heads=ckpt['heads'], layers=ckpt['layers'])
    model.load_state_dict(ckpt['model'])
    model.to(device)
    model.eval()
    return dict(
        model=model,
        char_vocab=char_vocab,
        char_index={char: i for i, char in enumerate(char_vocab)},
        slot_vocab=slot_vocab,
        slot_index={token: i for i, token in enumerate(slot_vocab)})


def _raw_eval(rows, bundle, device, covered, beam_width):
    results = slotmodel.evaluate_rows_slot(
        bundle['model'], bundle['char_vocab'], bundle['char_index'],
        bundle['slot_vocab'], bundle['slot_index'], rows, device, covered,
        0.0, beam_width=beam_width)
    for result, row in zip(results, rows):
        result['_exact'] = _numeric_equal(
            result.get('answer'), row.get('expected_answer'))
        result['_candidate_exact'] = _numeric_equal(
            result.get('candidate_answer'), row.get('expected_answer'))
    return results


def _summarize(rows, results, threshold):
    out_rows = []
    correct = wrong = active = low_conf = 0
    status_counts = {}
    per_skill = {}
    raw_top_executable = 0
    raw_top_correct = 0
    raw_program_exact = 0
    for row, result in zip(rows, results):
        if result.get('candidate_answer') is not None:
            raw_top_executable += 1
        if result.get('_candidate_exact'):
            raw_top_correct += 1
        if (row.get('slot_tokens') is not None
                and result.get('predicted_tokens') == row.get('slot_tokens')):
            raw_program_exact += 1
        status = result.get('status')
        detail = result.get('detail')
        confidence = result.get('confidence')
        answer = result.get('answer')
        exact = False
        if status == 'verified_answer' and answer is not None:
            if confidence is None or float(confidence) < float(threshold):
                status = 'abstained'
                low_conf += 1
                detail = (f'low_program_confidence:'
                          f'{float(confidence or 0.0):.6f}<{float(threshold):.6f}')
                answer_out = None
            else:
                answer_out = answer
                exact = _numeric_equal(answer_out, row.get('expected_answer'))
        else:
            status = 'abstained'
            answer_out = None
        if status == 'verified_answer':
            if exact:
                correct += 1
            else:
                wrong += 1
        else:
            active += 1
        status_counts[status] = status_counts.get(status, 0) + 1
        skill = row.get('skill') or 'unknown'
        bucket = per_skill.setdefault(
            skill, dict(total=0, correct=0, wrong=0, abstained=0))
        bucket['total'] += 1
        if status == 'verified_answer' and exact:
            bucket['correct'] += 1
        elif status == 'verified_answer':
            bucket['wrong'] += 1
        else:
            bucket['abstained'] += 1
        out_rows.append(dict(
            id=row.get('id'), question_sha256=row.get('question_sha256'),
            skill=skill, status=status, detail=detail,
            predicted_tokens=result.get('predicted_tokens'),
            answer=answer_out, evaluator_gold=row.get('expected_answer'),
            exact_match=exact, confidence=confidence,
            verification=result.get('verification'),
            planner_retries=len((result.get('planner') or {}).get(
                'attempts', []))))
    total = len(rows)
    metrics = dict(
        total=total, correct=correct, wrong=wrong,
        active_abstentions=active, passive_abstentions=0,
        low_confidence_abstentions=low_conf,
        exact_accuracy=(correct / total if total else None),
        answered=correct + wrong,
        answered_accuracy=(correct / (correct + wrong)
                           if (correct + wrong) else None),
        threshold=float(threshold),
        status_counts=status_counts,
        raw_top_executable=raw_top_executable,
        raw_top_correct=raw_top_correct,
        raw_top_accuracy=(raw_top_correct / total if total else None),
        raw_program_exact=raw_program_exact,
        raw_program_exact_rate=(raw_program_exact / total if total else None),
        per_skill=per_skill)
    return dict(rows=out_rows, metrics=metrics)


def _eval_rows_for_corpus(rows):
    out = []
    for row in rows:
        item = dict(row)
        item['skill'] = row.get('root_op') or 'unknown'
        out.append(item)
    return out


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


def _evaluate_arm(name, checkpoint, bundle, covered, device, datasets,
                  svamp_beam_width, pre_original_threshold=None):
    dev_raw = _raw_eval(
        datasets['dev_dev_calibration'], bundle, device, covered, beam_width=1)
    for result, row in zip(dev_raw, datasets['dev_dev_calibration']):
        result['answer_correct'] = _numeric_equal(
            result.get('answer'), row.get('expected_answer'))
    calibration = rmodel.calibrate_threshold_safe(dev_raw)
    threshold = float(calibration['threshold'])
    arm = dict(
        name=name, checkpoint=str(checkpoint),
        checkpoint_sha256=_sha(checkpoint),
        covered_signatures=sorted(
            q151.slot_signature_name(sig) for sig in covered),
        calibration=calibration, threshold=threshold,
        datasets={})
    for key, rows, beam in (
            ('sealed', datasets['sealed'], 3),
            ('exposed50', datasets['exposed50'], 3),
            ('svamp', datasets['svamp'], svamp_beam_width)):
        if rows is None:
            arm['datasets'][key] = None
            continue
        raw = _raw_eval(rows, bundle, device, covered, beam_width=beam)
        treated = _summarize(rows, raw, threshold)
        entry = dict(metrics=treated['metrics'], rows=treated['rows'])
        if key == 'sealed' and pre_original_threshold is not None:
            original = _summarize(rows, raw, pre_original_threshold)
            entry['metrics_at_original_0.8'] = original['metrics']
        arm['datasets'][key] = entry
    return arm


def _outcome(row):
    if row['status'] == 'verified_answer' and row['exact_match']:
        return 'correct'
    if row['status'] == 'verified_answer':
        return 'wrong'
    return 'abstain'


def _paired(pre_rows, current_rows):
    transitions = {}
    for pre, current in zip(pre_rows, current_rows):
        key = f"{_outcome(pre)}->{_outcome(current)}"
        transitions[key] = transitions.get(key, 0) + 1
    return transitions


def _comparison(pre_arm, current_arm, datasets):
    out = dict(arm_pre=pre_arm['name'], arm_current=current_arm['name'])
    for key in ('sealed', 'exposed50', 'svamp'):
        pre = pre_arm['datasets'].get(key)
        cur = current_arm['datasets'].get(key)
        if pre is None or cur is None:
            out[key] = None
            continue
        pm, cm = pre['metrics'], cur['metrics']
        out[key] = dict(
            pre={k: pm[k] for k in (
                'total', 'correct', 'wrong', 'active_abstentions',
                'exact_accuracy', 'raw_top_correct', 'raw_top_executable',
                'raw_program_exact')},
            current={k: cm[k] for k in (
                'total', 'correct', 'wrong', 'active_abstentions',
                'exact_accuracy', 'raw_top_correct', 'raw_top_executable',
                'raw_program_exact')},
            delta_current_minus_pre=dict(
                correct=cm['correct'] - pm['correct'],
                wrong=cm['wrong'] - pm['wrong'],
                active_abstentions=(cm['active_abstentions']
                                    - pm['active_abstentions']),
                exact_accuracy=((cm['exact_accuracy'] or 0.0)
                                - (pm['exact_accuracy'] or 0.0)),
                raw_top_correct=cm['raw_top_correct'] - pm['raw_top_correct']),
            transitions=_paired(pre['rows'], cur['rows']))
    return out


def _load_runner():
    spec = importlib.util.spec_from_file_location(
        '_nexus146_runner_154a', ROOT / 'NEXUS-146' / 'run.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _find_current_checkpoint(explicit):
    if explicit is not None:
        path = Path(explicit).resolve()
        return path if path.is_file() else None
    candidates = sorted(ROOT.glob(CURRENT_DEFAULT_GLOB),
                        key=lambda p: p.stat().st_mtime)
    return candidates[-1] if candidates else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--current-ckpt', type=Path, default=None)
    parser.add_argument('--license-ack', action='store_true',
                        help='owner acknowledges license/provenance terms of '
                             'ASDiv/MAWPS source corpus bundled in SVAMP repo')
    parser.add_argument('--svamp-beam-width', type=int, default=1)
    parser.add_argument('--pre-original-threshold', type=float, default=0.8)
    parser.add_argument('--skip-svamp', action='store_true')
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-154A/runs')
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
            raise RuntimeError('--license-ack required before using the '
                               'bundled ASDiv/MAWPS source corpus')
        for path in (CORPUS_CSV, SVAMP_LICENSE, GSM_Q, GSM_GOLD, PRE_CKPT,
                     PRE_SUMMARY):
            if not path.is_file():
                raise FileNotFoundError(path)
        if not args.skip_svamp and not SVAMP_JSON.is_file():
            raise FileNotFoundError(SVAMP_JSON)
        if not _sha(PRE_CKPT) == PRE_SHA:
            raise RuntimeError('pre-René 151 checkpoint SHA mismatch')
        summary_pre = json.loads(PRE_SUMMARY.read_text(encoding='utf-8'))
        covered_names = summary_pre['slot_summary']['covered_signatures']
        covered_pre = {parse_signature_name(name)
                       for name in covered_names}
        if len(covered_pre) != len(covered_names):
            raise RuntimeError('duplicate parsed 151 covered signatures')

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

        dev_eval_rows = _eval_rows_for_corpus(dev_rows)
        sealed_eval_rows = _eval_rows_for_corpus(sealed_rows)
        exposed_eval_rows = _eval_rows_for_exposed(exposed_rows, gold_rows)
        svamp_rows = None
        if not args.skip_svamp:
            svamp_items = json.loads(SVAMP_JSON.read_text(encoding='utf-8'))
            svamp_rows = _eval_rows_for_svamp(svamp_items)
        datasets = dict(
            dev_dev_calibration=dev_eval_rows,
            sealed=sealed_eval_rows,
            exposed50=exposed_eval_rows,
            svamp=svamp_rows)

        device = torch.device(
            'cuda' if args.device == 'cuda' and torch.cuda.is_available()
            else 'cpu')
        bundle_pre = _load_model(PRE_CKPT, device)
        pre_arm = _evaluate_arm(
            'pre_rene_151_frozen', PRE_CKPT, bundle_pre, covered_pre,
            device, datasets, args.svamp_beam_width,
            pre_original_threshold=args.pre_original_threshold)
        for key in ('sealed', 'exposed50', 'svamp'):
            entry = pre_arm['datasets'].get(key)
            if entry is not None:
                _write(out / f'pre-rene-{key}-results.json', dict(
                    version=VERSION, arm='pre_rene_151_frozen',
                    note=('pre-René frozen 151 model; no raw question text'),
                    metrics=entry['metrics'], rows=entry['rows']))
        current_path = _find_current_checkpoint(args.current_ckpt)
        current_arm = None
        current_sha = None
        if current_path is not None and current_path.is_file():
            current_sha = _sha(current_path)
            covered_current = q151.covered_signatures(
                train_rows + dev_rows)
            bundle_current = _load_model(current_path, device)
            current_arm = _evaluate_arm(
                'current_153cr3r1_real', current_path, bundle_current,
                covered_current, device, datasets, args.svamp_beam_width)
            for key in ('sealed', 'exposed50', 'svamp'):
                entry = current_arm['datasets'].get(key)
                if entry is not None:
                    _write(out / f'current-{key}-results.json', dict(
                        version=VERSION, arm='current_153cr3r1_real',
                        note=('current real-corpus continuation checkpoint; '
                              'no raw question text'),
                        metrics=entry['metrics'], rows=entry['rows']))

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

        def _metrics_only(arm):
            if arm is None:
                return None
            out_metrics = {}
            for key, entry in arm['datasets'].items():
                if entry is None:
                    out_metrics[key] = None
                    continue
                out_metrics[key] = dict(entry['metrics'])
                if 'metrics_at_original_0.8' in entry:
                    out_metrics[key]['metrics_at_original_0.8'] = (
                        entry['metrics_at_original_0.8'])
            return out_metrics

        comparison = (_comparison(pre_arm, current_arm, datasets)
                      if current_arm is not None else None)
        gates = dict(
            selfcheck=bool(check['all_ok']),
            license_acknowledged=bool(args.license_ack),
            source_corpus_present=bool(CORPUS_CSV.is_file()),
            source_license_present=bool(SVAMP_LICENSE.is_file()),
            corpus_valid_rows_ge_1=bool(corpus['valid_rows'] > 0),
            pre_checkpoint_integrity=bool(_sha(PRE_CKPT) == PRE_SHA),
            pre_covered_signatures_loaded=bool(len(covered_pre) > 0),
            splits_unique=bool(
                splits_manifest['train']['hashes_unique']
                and splits_manifest['dev']['hashes_unique']
                and splits_manifest['sealed_eval']['hashes_unique']),
            splits_disjoint=bool(
                splits_manifest['disjoint_train_dev']
                and splits_manifest['disjoint_train_sealed']
                and splits_manifest['disjoint_dev_sealed']),
            no_exposed50_overlap_in_splits=bool(not exposed_overlap),
            pre_sealed_reported=bool(
                pre_arm['datasets']['sealed'] is not None),
            pre_exposed50_reported=bool(
                pre_arm['datasets']['exposed50'] is not None),
            svamp_regression_reported=bool(
                pre_arm['datasets']['svamp'] is not None),
            current_arm_available=bool(current_arm is not None),
            current_sealed_reported=bool(
                current_arm is not None
                and current_arm['datasets']['sealed'] is not None),
            comparison_written=bool(comparison is not None),
            no_training_performed=True,
            official_gsm8k_test_not_accessed=True,
            exposed50_not_used_for_training=True,
            no_external_llm=True,
            no_gsm8k_training_data_used=True,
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
        result.update(
            status=('COMPARISON_COMPLETE' if all_gates
                    else 'PARTIAL_OR_INCOMPLETE'),
            capability_result='PARTIAL',
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            note=('Pre-René 151 synthetic-method arm vs current 153CR3R1 '
                  'real-corpus arm (if available) on same salted sealed split, '
                  'exposed-50 and SVAMP; no training; promotion NONE.'),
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
            arms=dict(
                pre_rene=dict(
                    definition=('frozen NEXUS-151 model trained from scratch '
                                'on our synthetic slot curriculum; original '
                                '151 synthetic covered signatures; no '
                                'evidence-graph/J1-J8 layer; pre-René method'),
                    checkpoint=str(PRE_CKPT),
                    checkpoint_sha256=_sha(PRE_CKPT),
                    summary_source=str(PRE_SUMMARY),
                    covered_signatures=sorted(covered_names),
                    calibration=pre_arm['calibration'],
                    threshold=pre_arm['threshold'],
                    datasets=_metrics_only(pre_arm)),
                current=dict(
                    definition=('frozen NEXUS-153CR3R1 checkpoint trained on '
                                'approved real ASDiv/MAWPS source corpus '
                                '(warm-start 151) if run exists; current '
                                'post-René real-language method'),
                    available=bool(current_arm is not None),
                    checkpoint=(str(current_path)
                                if current_path is not None else None),
                    checkpoint_sha256=current_sha,
                    covered_signatures=(
                        current_arm['covered_signatures']
                        if current_arm is not None else None),
                    calibration=(current_arm['calibration']
                                 if current_arm is not None else None),
                    threshold=(current_arm['threshold']
                               if current_arm is not None else None),
                    datasets=_metrics_only(current_arm))),
            comparison=comparison,
            lineage=lineage,
            gates=gates,
            seconds=round(time.monotonic() - started, 3))

        def _brief(entry):
            if entry is None:
                return 'not run'
            m = entry['metrics']
            text = (f"corect={m['correct']}/{m['total']}, "
                    f"greșite={m['wrong']}, abțineri={m['active_abstentions']}, "
                    f"raw_top_corect={m['raw_top_correct']}, "
                    f"raw_program_exact={m['raw_program_exact']}")
            if 'metrics_at_original_0.8' in entry:
                m0 = entry['metrics_at_original_0.8']
                text += (f"; la prag original 0.8: corect={m0['correct']}, "
                         f"greșite={m0['wrong']}, "
                         f"abțineri={m0['active_abstentions']}")
            return text

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            ('Comparație controlată pre-René vs curent pe același split real '
             'sigilat, exposed-50 și SVAMP; fără antrenament; fără GSM8K test; '
             'fără LLM extern; promotion NONE.'), '',
            f"capability_result — `{result['capability_result']}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Definirea celor două metode', '',
            '- **Pre-René (151)**: model frozen NEXUS-151 antrenat de la zero pe curriculum nostru sintetic de sloturi, semnături acoperite originale 151, fără strat evidence-graph/J1-J8, fără antrenament pe corpus real.',
            '- **Curent (153CR3R1)**: checkpoint frozen 153CR3R1 antrenat pe corpusul real ASDiv/MAWPS (warm-start 151) dacă rularea există; altfel brațul curent este raportat lipsă și comparația rămâne incompletă.',
            '- Ambele brațe folosesc același split salted `NEXUS-153CR3`, aceeași calibrare de siguranță pe dev (wrong <= correct, fallback abstain-all), același runtime slot/planner/verificare; nu se antrenează nimic aici.', '',
            '## Rezultate', '',
            f"- **Pre-René sealed real**: {_brief(pre_arm['datasets']['sealed'])}",
            f"- **Curent sealed real**: {_brief(current_arm['datasets']['sealed'] if current_arm else None)}",
            f"- **Pre-René exposed-50 regression**: {_brief(pre_arm['datasets']['exposed50'])}",
            f"- **Curent exposed-50 regression**: {_brief(current_arm['datasets']['exposed50'] if current_arm else None)}",
            f"- **Pre-René SVAMP observed regression**: {_brief(pre_arm['datasets']['svamp'])}",
            f"- **Curent SVAMP observed regression**: {_brief(current_arm['datasets']['svamp'] if current_arm else None)}",
            '', '## Calibrare dev-only', '',
            f"- Pre-René: `{pre_arm['calibration']}`",
            f"- Curent: `{current_arm['calibration'] if current_arm else 'not available'}`",
            '', '## Comparație pereche (dacă brațul curent e disponibil)', '',
            f"- `{comparison}`" if comparison is not None else '- Brațul curent nu este disponibil; rulează 153CR3R1 sau dă `--current-ckpt`.',
            '', '## Gates', '']
        for key, value in gates.items():
            lines.append(f'- {key}: `{value}`')
        lines += ['', '## Limits', '',
                  '- Pre-René arm este checkpoint-ul frozen 151, nu o re-antrenare; metoda noastră dinainte de René este astfel exact artefactul validat atunci.',
                  '- Dacă 153CR3R1 nu a fost rulat, comparația nu poate arăta diferența pe același split; se raportează doar brațul pre-René și gate-ul `current_arm_available=False`.',
                  '- SVAMP și exposed-50 sunt regresie/observate, nu unseen; noul split salted este held-out din corpusul aprobat, nu benchmark extern; testul oficial GSM8K rămâne sigilat.',
                  '- `promotion = NONE`; audit semantic uman în așteptare.', '']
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
        pre_m = pre_arm['datasets']['sealed']['metrics']
        cur_m = (current_arm['datasets']['sealed']['metrics']
                 if current_arm else None)
        print(json.dumps(dict(
            stage='DONE', status=result['status'],
            capability_result=result['capability_result'],
            provenance_status=result['provenance_status'],
            pre_sealed_correct=pre_m['correct'],
            pre_sealed_wrong=pre_m['wrong'],
            pre_sealed_total=pre_m['total'],
            current_sealed_correct=(cur_m['correct'] if cur_m else None),
            current_sealed_wrong=(cur_m['wrong'] if cur_m else None),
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
