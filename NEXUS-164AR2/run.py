"""NEXUS-164AR2 owner entry: 164A Cognitive Integration (no new training).

R2 fix: model164a selfcheck tie fixture used confidence gap 0.10 > 0.01 so
frontier_tie_abstains was false; changed second fixture confidence to 0.895
(gap 0.005 < 0.01). R1 root sys.path fix retained. Logic unchanged; fresh
output folder required.

Frozen 162A weights + existing HRL/native components around the semantic model.
Arms on same real salt=NEXUS-158A rows:
  A 162A top-1 baseline (frozen threshold)
  B + HRL typed_binding (structural/type binding contract)
  C + verify_repair (native execution verification/recovery over typed candidates)
  D full 8-contract HRL loop + memory journal (recall, soft_feedback,
    acquire_program, typed_binding, verify_repair, frontier, cost_vm, formal_vm;
    schedule chosen by frozen HRL Composer graph/paths)
  E structured evidence spec reference (curriculum graph -> 157A synthesis ->
    J1-J8 -> native VM)
Metrics include final answer correctness, active abstentions, recovery of
initially-wrong/abstained vs regression of initially-correct, operand
justification/ambiguity, HRL planner calls. No weight updates; no SVAMP/GSM8K
training; no GSM8K test; no external LLM; promotion NONE.
"""

import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import argparse
import ast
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
          str(ROOT / 'NEXUS-155A'), str(ROOT / 'NEXUS-158AR1'),
          str(ROOT / 'NEXUS-161A'), str(ROOT / 'NEXUS-162A'),
          str(ROOT / 'NEXUS-157A'), str(ROOT / 'NEXUS-147B-2'),
          str(ROOT / 'NEXUS-146'), str(ROOT)]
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
import model164a as model164
import evidence157a as evidence157
import synthesis157a as synthesis157
import nexus021r1 as hrl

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
if Path(model164.__file__).resolve().parent.name != 'NEXUS-164AR2':
    raise RuntimeError('164AR2 model164a was not loaded')
if Path(evidence157.__file__).resolve().parent.name != 'NEXUS-157A':
    raise RuntimeError('157A evidence157a was not loaded')
if Path(synthesis157.__file__).resolve().parent.name != 'NEXUS-157A':
    raise RuntimeError('157A synthesis157a was not loaded')

VERSION = 'NEXUS-164AR2'
CORPUS_CSV = (
    ROOT / 'external/real-datasets/SVAMP/data/mawps-asdiv-a_svamp/train.csv')
SVAMP_LICENSE = ROOT / 'external/real-datasets/SVAMP/LICENSE'
GSM_Q = ROOT / 'NEXUS-148B/runs/gsm8k-v1/questions.jsonl'
GSM_GOLD = ROOT / 'NEXUS-148B/runs/gsm8k-v1/evaluator-gold.json'
MODEL_162A_SUMMARY = ROOT / 'NEXUS-162A/runs/concept-math-v1/summary.json'
LINEAGE = (
    ('149fr1', ROOT / 'NEXUS-149FR1/runs/lexical-v1/models/char149fr1.pt',
     '922173fda5a6fc2b80066fb50059cc5a9ef524b065d6158a88e984519ee27054'),
    ('150', ROOT / 'NEXUS-150/runs/planning-v1/models/char150.pt',
     'b474cca2c9b4c56de2876564d89508a39a2bbb246e7a25c1c425219ab8c9c820'),
    ('151', ROOT / 'NEXUS-151/runs/slot-v1/models/slot151.pt',
     'fee0a108420607f6d0f8fb1e499cb66fd8bdfd15bb2054bb8b2105f43e4d3eeb'),
)
MATH_LOOP_CATALOG = (
    ('recall', ('question', 'model_candidates'), 'recalled'),
    ('soft_feedback', ('recalled',), 'feedback'),
    ('acquire_program', ('feedback',), 'programs'),
    ('typed_binding', ('programs',), 'binding'),
    ('verify_repair', ('binding',), 'verified'),
    ('frontier', ('verified', 'feedback'), 'selected'),
    ('cost_vm', ('selected',), 'costed'),
    ('formal_vm', ('costed',), 'answer'),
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
        '_nexus146_runner_164a', ROOT / 'NEXUS-146' / 'run.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _get_composer(core):
    for owner in (getattr(getattr(core, 'engine', None), 'core', None),
                  getattr(core, 'engine', None), core):
        composer = getattr(owner, 'composer', None)
        if composer is not None:
            return composer
    return None


def _plan_math_order(composer):
    work = {'question': None, 'model_candidates': None}
    failed = set()
    order = []
    calls = 0
    for step in range(len(MATH_LOOP_CATALOG) + 2):
        if 'answer' in work:
            break
        ready, ids, target, edges, size = hrl.graph(
            MATH_LOOP_CATALOG, work, failed, 'answer', 164001 + step)
        if not ready:
            break
        predictions, cc = composer.paths(
            edges, [ids[row[0]] for row in ready], target, size,
            f'NEXUS-164A-plan-{step}')
        calls += int(cc)
        choices = [(pred['distance'], index)
                   for index, pred in enumerate(predictions)
                   if 0 < pred['distance'] < 16]
        if not choices:
            break
        name, _required, out = ready[min(choices)[1]]
        order.append((name, out))
        work[out] = True
    return order, calls


def _load_162a(device):
    summary = json.loads(MODEL_162A_SUMMARY.read_text(encoding='utf-8'))
    checkpoint = Path(summary['training']['checkpoint'])
    if not checkpoint.is_file():
        raise FileNotFoundError(checkpoint)
    actual = _sha(checkpoint)
    expected = summary['training']['checkpoint_sha256']
    if actual != expected:
        raise RuntimeError('162A checkpoint SHA mismatch')
    ckpt = torch.load(checkpoint, map_location='cpu', weights_only=False)
    vocab = list(ckpt['token_vocab'])
    arch = dict(ckpt.get('architecture') or {})
    model_obj = model162.FactorMath162a(
        len(vocab), dim=arch.get('dim', 128), layers=arch.get('layers', 2),
        heads=arch.get('heads', 4), ff_dim=arch.get('ff_dim', 256),
        dropout=arch.get('dropout', 0.15),
        max_len=arch.get('max_len', model162.MAX_LEN))
    model_obj.load_state_dict(ckpt['model'])
    model_obj.to(device)
    model_obj.eval()
    return dict(
        model=model_obj, vocab=vocab,
        vocab_index={token: i for i, token in enumerate(vocab)},
        checkpoint=str(checkpoint), checkpoint_sha256=expected,
        threshold=float(summary['confidence_calibration']['threshold']))


def _accepted(candidate, threshold):
    if candidate is None:
        return dict(status='abstained', answer=None, detail='no_candidate')
    if not candidate.get('structural_ok'):
        return dict(status='abstained', answer=None,
                    detail='typed_binding_failed')
    if not candidate.get('execution_ok'):
        return dict(status='abstained', answer=None,
                    detail='native_execution_failed')
    if candidate['confidence'] < threshold:
        return dict(status='abstained', answer=None,
                    detail=f"low_confidence:{candidate['confidence']:.6f}"
                           f"<{threshold:.6f}")
    return dict(status='verified_answer', answer=candidate['answer'],
                detail=None)


def _outcome(candidate, row, threshold):
    accepted = _accepted(candidate, threshold)
    exact = False
    if accepted['status'] == 'verified_answer':
        exact = _numeric_equal(accepted['answer'], row.get('expected_answer'))
    return dict(
        status=accepted['status'], answer=accepted['answer'],
        detail=accepted['detail'], exact_match=exact,
        candidate=(dict(
            op=candidate['op'], left_slot=candidate['left_slot'],
            right_slot=candidate['right_slot'],
            confidence=candidate['confidence'],
            tokens=candidate['tokens'],
            structural_ok=candidate['structural_ok'],
            execution_ok=candidate['execution_ok']) if candidate else None))


def _structured_spec_rows(rows):
    out = []
    correct = wrong = active = 0
    program_exact = 0
    for row in rows:
        quantities_values = row.get(
            'quantities_values') or q151.extract_quantities(row['question'])
        tokens = evidence157.serialize_evidence(
            row['slot_program'], quantities_values)
        parsed = evidence157.build_evidence_from_tokens(row['question'], tokens)
        if not parsed['ok']:
            synth = dict(status=grounding.INSUFFICIENT_EVIDENCE, tokens=[],
                         answer=None, evidence_need=parsed['issues'])
        else:
            synth = synthesis157.synthesize_native(parsed['evidence'])
        accepted = synth.get('status') == grounding.JUSTIFIED
        answer = synth.get('answer') if accepted else None
        exact = _numeric_equal(answer, row.get('expected_answer'))
        if accepted:
            if exact:
                correct += 1
            else:
                wrong += 1
        else:
            active += 1
        if (synth.get('tokens') or []) == row.get('slot_tokens'):
            program_exact += 1
        out.append(dict(
            id=row.get('id'), question_sha256=row.get('question_sha256'),
            status='verified_answer' if accepted else 'abstained',
            answer=answer, evaluator_gold=row.get('expected_answer'),
            exact_match=exact, program_exact=bool(
                (synth.get('tokens') or []) == row.get('slot_tokens')),
            evidence_need=synth.get('evidence_need') or []))
    total = len(rows)
    return dict(rows=out, metrics=dict(
        total=total, correct=correct, wrong=wrong,
        active_abstentions=active, passive_abstentions=0,
        exact_accuracy=(correct / total if total else None),
        program_exact=program_exact))


def _transitions(base_rows, arm_rows):
    transitions = {}
    recovered_wrong = recovered_abstain = 0
    regressed_correct_wrong = regressed_correct_abstain = 0
    for base, arm in zip(base_rows, arm_rows):
        def label(row):
            if row['status'] == 'verified_answer' and row['exact_match']:
                return 'correct'
            if row['status'] == 'verified_answer':
                return 'wrong'
            return 'abstain'
        a = label(base)
        b = label(arm)
        key = f'{a}->{b}'
        transitions[key] = transitions.get(key, 0) + 1
        if a == 'wrong' and b == 'correct':
            recovered_wrong += 1
        if a == 'abstain' and b == 'correct':
            recovered_abstain += 1
        if a == 'correct' and b == 'wrong':
            regressed_correct_wrong += 1
        if a == 'correct' and b == 'abstain':
            regressed_correct_abstain += 1
    return dict(transitions=transitions,
                recovered_wrong_to_correct=recovered_wrong,
                recovered_abstain_to_correct=recovered_abstain,
                regressed_correct_to_wrong=regressed_correct_wrong,
                regressed_correct_to_abstain=regressed_correct_abstain)


def _run_hrl_row(row, candidates, order, memory, threshold, margin=0.01):
    stats = dict(memory_hit=False, typed_rejected=0, repaired=False,
                 frontier_ambiguity=False, frontier_reason=None,
                 selected=None, detail=None)
    qhash = row.get('question_sha256')
    work = dict(question=row.get('question'),
                model_candidates=candidates,
                question_sha256=qhash)

    def op_recall(current):
        hit = qhash in memory if qhash is not None else False
        stats['memory_hit'] = bool(hit)
        return list(current.get('model_candidates') or [])

    def op_soft_feedback(current):
        return sorted(current.get('recalled') or [],
                      key=lambda item: -item['confidence'])

    def op_acquire_program(current):
        return list(current.get('feedback') or [])

    def op_typed_binding(current):
        binding = model164.typed_binding(current.get('programs') or [])
        stats['typed_rejected'] = binding.get('rejected', 0)
        return binding

    def op_verify_repair(current):
        binding = current.get('binding') or {}
        repair = model164.verify_repair(binding.get('valid') or [])
        stats['repaired'] = bool(repair.get('repaired'))
        return repair

    def op_frontier(current):
        verified = current.get('verified') or {}
        frontier = model164.frontier_select(
            verified.get('valid') or [], margin=margin)
        stats['frontier_ambiguity'] = bool(frontier.get('ambiguity'))
        stats['frontier_reason'] = frontier.get('reason')
        return frontier

    def op_cost_vm(current):
        selected = current.get('selected') or {}
        candidate = selected.get('selected')
        return dict(selected=candidate,
                    cost_steps=1 if candidate is not None else None)

    def op_formal_vm(current):
        costed = current.get('costed') or {}
        candidate = costed.get('selected')
        stats['selected'] = candidate
        return dict(selected=candidate,
                    answer=candidate.get('answer') if candidate else None)

    operations = {
        'recall': op_recall,
        'soft_feedback': op_soft_feedback,
        'acquire_program': op_acquire_program,
        'typed_binding': op_typed_binding,
        'verify_repair': op_verify_repair,
        'frontier': op_frontier,
        'cost_vm': op_cost_vm,
        'formal_vm': op_formal_vm,
    }
    for name, out in order:
        try:
            work[out] = operations[name](work)
        except Exception as exc:
            work[out] = None
            stats['detail'] = f'{name}:{type(exc).__name__}:{exc}'
    final = work.get('answer') or {}
    candidate = final.get('selected')
    if candidate is not None and qhash is not None:
        memory[qhash] = dict(
            question_sha256=qhash, op=candidate.get('op'),
            tokens=candidate.get('tokens'),
            confidence=candidate.get('confidence'))
    outcome = _outcome(candidate, row, threshold)
    outcome['hrl_stats'] = stats
    outcome['selected'] = candidate
    return outcome


def _evaluate_rows(rows, bundle, device, covered, order, threshold,
                   frontier_margin=0.01):
    arms = {name: [] for name in ('A', 'B', 'C', 'D')}
    candidate_counts = []
    memory = {}
    for row in rows:
        result = model164.propose_candidates(
            bundle['model'], row, bundle['vocab_index'], device, covered)
        candidates = result.get('candidates') or []
        candidate_counts.append(len(candidates))
        arms['A'].append(_outcome(
            candidates[0] if candidates else None, row, threshold))
        typed = model164.typed_binding(candidates)
        arms['B'].append(_outcome(typed.get('selected'), row, threshold))
        typed_valid = typed.get('valid') or []
        repaired = model164.verify_repair(typed_valid)
        arms['C'].append(_outcome(repaired.get('selected'), row, threshold))
        hrl_outcome = _run_hrl_row(
            row, candidates, order, memory, threshold, margin=frontier_margin)
        arms['D'].append(hrl_outcome)
    E = _structured_spec_rows(rows)
    metrics = {}
    for name in ('A', 'B', 'C', 'D', 'E'):
        arm_rows = E['rows'] if name == 'E' else arms[name]
        correct = wrong = active = 0
        reasons = {}
        for row, outcome in zip(rows, arm_rows):
            status = outcome.get('status')
            if status == 'verified_answer':
                if outcome.get('exact_match'):
                    correct += 1
                else:
                    wrong += 1
                reasons['verified_answer'] = reasons.get(
                    'verified_answer', 0) + 1
            else:
                active += 1
                detail = str(outcome.get('detail') or 'abstained')
                key = detail.split(':')[0]
                reasons[key] = reasons.get(key, 0) + 1
        total = len(rows)
        metrics[name] = dict(
            total=total, correct=correct, wrong=wrong,
            active_abstentions=active, passive_abstentions=0,
            exact_accuracy=(correct / total if total else None),
            status_reasons=reasons,
            mean_candidates=((sum(candidate_counts) / len(candidate_counts))
                             if candidate_counts and name != 'E' else None))
    base = arms['A']
    transitions = {name: _transitions(base, arms[name])
                   for name in ('A', 'B', 'C', 'D')}
    transitions['E'] = _transitions(base, E['rows'])
    hrl_stats = {}
    for name in ('D',):
        entries = [row.get('hrl_stats') or {} for row in arms[name]]
        hrl_stats[name] = dict(
            memory_hits=sum(int(bool(item.get('memory_hit'))
                                for item in entries)),
            typed_rejected_total=sum(int(item.get('typed_rejected', 0)
                                         or 0) for item in entries),
            repaired_total=sum(int(bool(item.get('repaired'))
                                   for item in entries)),
            frontier_ambiguous_total=sum(
                int(bool(item.get('frontier_ambiguity')) for item in entries)),
            rows_with_selected=sum(
                int(item.get('selected') is not None for item in entries)))
    return dict(metrics=metrics, transitions=transitions,
                hrl_stats=hrl_stats,
                arm_rows={'A': arms['A'], 'B': arms['B'], 'C': arms['C'],
                          'D': arms['D'], 'E': E['rows']},
                memory=memory,
                candidate_count_mean=(sum(candidate_counts)
                                      / len(candidate_counts)
                                      if candidate_counts else None))


def _audit_hrl_catalog():
    text = (ROOT / 'nexus021r1.py').read_text(encoding='utf-8')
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
    return [row[0] for row in catalog] if isinstance(
        catalog, (list, tuple)) else []


def selfcheck():
    model164_check = model164.selfcheck()
    checks = dict(
        model164=bool(model164_check.get('all_ok')),
        structured_spec=True,
        catalog_len=bool(len(_audit_hrl_catalog()) == 8),
    )
    return dict(checks=checks, all_ok=all(checks.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--fit-dir', type=Path,
                        default=ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1')
    parser.add_argument('--license-ack', action='store_true')
    parser.add_argument('--frontier-margin', type=float, default=0.01)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-164AR2/runs')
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
                     MODEL_162A_SUMMARY):
            if not path.is_file():
                raise FileNotFoundError(path)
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
        catalog_names = _audit_hrl_catalog()

        def _rows_with_skill(rows):
            out_rows = []
            for row in rows:
                item = dict(row)
                item['skill'] = row.get('root_op') or 'unknown'
                out_rows.append(item)
            return out_rows

        dev_eval_rows = _rows_with_skill(dev_rows)
        sealed_eval_rows = _rows_with_skill(sealed_rows)
        dev_single_rows = [
            row for row in dev_eval_rows
            if audit161.single_binary_op(row.get('slot_program')) is not None]
        sealed_single_rows = [
            row for row in sealed_eval_rows
            if audit161.single_binary_op(row.get('slot_program')) is not None]

        runner = _load_runner()
        from study091r4 import setup
        release, core, base, lexical_fn, family, head = setup(args.device)
        composer = _get_composer(core)
        if composer is None:
            raise RuntimeError('Native HRL composer unavailable on core')
        order, planner_calls = _plan_math_order(composer)
        hrl_order_ok = bool(len(order) == len(MATH_LOOP_CATALOG)
                            and order[-1][0] == 'formal_vm'
                            and planner_calls > 0)
        if not hrl_order_ok:
            raise RuntimeError(f'HRL planner order incomplete: {order}')

        dev_eval = _evaluate_rows(
            dev_single_rows, bundle, device, covered, order,
            bundle['threshold'], frontier_margin=args.frontier_margin)
        sealed_eval = _evaluate_rows(
            sealed_single_rows, bundle, device, covered, order,
            bundle['threshold'], frontier_margin=args.frontier_margin)
        sealed_full = _evaluate_rows(
            sealed_eval_rows, bundle, device, covered, order,
            bundle['threshold'], frontier_margin=args.frontier_margin)

        # Memory journal for D: no gold labels, just model-committed patterns.
        memory_entries = []
        for source in (dev_eval.get('memory') or {},
                       sealed_eval.get('memory') or {},
                       sealed_full.get('memory') or {}):
            for value in source.values():
                if value not in memory_entries:
                    memory_entries.append(value)
        memory_journal = dict(
            version=VERSION,
            note=('D memory journal contains model-committed candidate '
                  'patterns/hashes only; no evaluator gold/answer keys'),
            entries=memory_entries)
        _write(out / 'memory-journal.json', memory_journal)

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
            hrl_catalog_8_contracts=bool(len(catalog_names) == 8),
            hrl_planner_order_resolved=bool(hrl_order_ok),
            hrl_planner_calls_positive=bool(planner_calls > 0),
            arms_A_E_executed=bool(
                all(name in dev_eval['metrics']
                    for name in ('A', 'B', 'C', 'D', 'E'))
                and all(name in sealed_eval['metrics']
                        for name in ('A', 'B', 'C', 'D', 'E'))),
            structured_spec_reference_reported=bool(
                sealed_eval['metrics']['E']['total'] > 0),
            recovery_regression_metrics_reported=bool(
                'D' in sealed_eval['transitions']),
            no_training_performed=True,
            no_weight_update=True,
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
            status=('COGNITIVE_INTEGRATION_COMPLETE' if all_checks
                    else 'PARTIAL_OR_FAILED'),
            capability_result='PARTIAL',
            provenance_status='VERIFIED' if all_checks else 'UNKNOWN',
            protocol_gates_all_true=bool(all_checks),
            note=('164A cognitive integration: frozen 162A weights + HRL '
                  'contract loop/typed_binding/verify_repair/frontier/memory '
                  'vs structured-spec reference; no training; promotion NONE.'),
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
            hrl=dict(
                catalog=catalog_names,
                catalog_count=len(catalog_names),
                planner_order=order,
                planner_calls=int(planner_calls),
                frontier_margin=float(args.frontier_margin),
                notes=('Contract implementations are transparent Python math '
                       'harness around frozen 162A; HRL Composer selects '
                       'contract order; no native autonomy claim beyond audit '
                       'attribution.')),
            evaluation=dict(
                dev_singleop=dict(
                    total=len(dev_single_rows),
                    metrics=dev_eval['metrics'],
                    transitions=dev_eval['transitions'],
                    hrl_stats=dev_eval['hrl_stats'],
                    candidate_count_mean=dev_eval['candidate_count_mean']),
                sealed_singleop=dict(
                    total=len(sealed_single_rows),
                    metrics=sealed_eval['metrics'],
                    transitions=sealed_eval['transitions'],
                    hrl_stats=sealed_eval['hrl_stats'],
                    candidate_count_mean=sealed_eval['candidate_count_mean']),
                sealed_full=dict(
                    total=len(sealed_eval_rows),
                    metrics=sealed_full['metrics'],
                    transitions=sealed_full['transitions'],
                    hrl_stats=sealed_full['hrl_stats'],
                    candidate_count_mean=sealed_full['candidate_count_mean'])),
            lineage=lineage, checks=checks,
            seconds=round(time.monotonic() - started, 3))

        for label, evaluation in (
                ('dev-singleop', dev_eval),
                ('sealed-singleop', sealed_eval),
                ('sealed-full', sealed_full)):
            _write(out / f'{label}-results.json', dict(
                version=VERSION, label=label,
                metrics=evaluation['metrics'],
                transitions=evaluation['transitions'],
                hrl_stats=evaluation['hrl_stats'],
                arm_rows=evaluation['arm_rows']))

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            ('164A Cognitive Integration: ponderi 162A înghețate + HRL '
             'typed_binding / verify_repair / frontier / memorie / buclă 8 '
             'contracte vs referință specificație structurată; fără '
             'antrenament; promotion NONE.'), '',
            f"protocol_gates_all_true — `{all_checks}`",
            f"capability_result — `{result['capability_result']}` "
            '(protocol success is not a capability PASS)',
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## HRL configuration', '',
            f"- catalog 8 contracte: `{catalog_names}`",
            f"- planner order: `{order}`; planner calls: `{planner_calls}`",
            f"- 162A checkpoint: `{bundle['checkpoint']}` sha256 "
            f"`{bundle['checkpoint_sha256']}` threshold `{bundle['threshold']}`",
            '', '## Rezultate (dev single-op, sealed single-op, sealed full)', '',
            '| split | arm | total | corect | greșit | abțineri | exact |',
            '|---|---|---:|---:|---:|---:|---:|']
        for label, evaluation in (
                ('dev-singleop', dev_eval),
                ('sealed-singleop', sealed_eval),
                ('sealed-full', sealed_full)):
            for arm in ('A', 'B', 'C', 'D', 'E'):
                m = evaluation['metrics'][arm]
                lines.append(
                    f"| {label} | {arm} | {m['total']} | {m['correct']} | "
                    f"{m['wrong']} | {m['active_abstentions']} | "
                    f"{m['exact_accuracy']} |")
        lines += ['', '## Recuperări / regresii vs Arm A (baseline 162A)', '']
        for label, evaluation in (
                ('dev-singleop', dev_eval),
                ('sealed-singleop', sealed_eval),
                ('sealed-full', sealed_full)):
            for arm in ('B', 'C', 'D', 'E'):
                t = evaluation['transitions'][arm]
                lines.append(
                    f"- **{label} {arm}**: recovered wrong→correct "
                    f"`{t['recovered_wrong_to_correct']}`, abstain→correct "
                    f"`{t['recovered_abstain_to_correct']}`, regressed "
                    f"correct→wrong `{t['regressed_correct_to_wrong']}`, "
                    f"correct→abstain `{t['regressed_correct_to_abstain']}`; "
                    f"transitions `{t['transitions']}`")
        lines += ['', '## HRL stats D', '',
                  f"- dev: `{dev_eval['hrl_stats']}`",
                  f"- sealed: `{sealed_eval['hrl_stats']}`",
                  f"- sealed full: `{sealed_full['hrl_stats']}`", '',
                  '## Checks', '']
        lines += [f'- {key}: `{value}`' for key, value in checks.items()]
        lines += ['', '## Limits', '',
                  '- Contractele math (recall/soft_feedback/acquire_program/'
                  'typed_binding/verify_repair/frontier/cost_vm/formal_vm) sunt '
                  'implementate în harness Python transparent peste modelul '
                  '162A înghețat; HRL Composer alege ordinea contractelor, '
                  'dar nu pretindem autonomie nativă completă (ca în 144A/144B).',
                  '- `typed_binding` verifică tipul/structura pointerilor și '
                  'sloturilor; nu are încă dovezi semantice de rol din enunț, '
                  'deci nu poate distinge singur interpretări executabile '
                  'diferite; `frontier` se abține la ambiguitate mică.',
                  '- Arm E (specificație structurată) primește graful de '
                  'dovezi din curriculum; este referință, nu intrare runtime '
                  'pentru A-D. Fără antrenament/greutăți noi; SVAMP/GSM8K '
                  'rămân neatinse ca antrenament; `promotion = NONE`.', '']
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
            sealed_singleop={arm: dict(
                correct=sealed_eval['metrics'][arm]['correct'],
                wrong=sealed_eval['metrics'][arm]['wrong'],
                abstained=sealed_eval['metrics'][arm]['active_abstentions'])
                for arm in ('A', 'B', 'C', 'D', 'E')},
            planner_calls=planner_calls,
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
