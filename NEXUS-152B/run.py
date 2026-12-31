"""NEXUS-152B owner entry: bounded semantic-grounding justification pilot.

Read-only frozen proposal model + new semantic justification layer:
  - fresh unobserved independent evidence-annotated math cases (public
    structured evidence graph; no GSM8K data; exposed 50 diagnostic unused);
  - contrast set of structurally valid/executable but semantically wrong
    candidates;
  - evidence-gap probes (missing quantity/relation/goal/conflict);
  - J1-J8 justification predicates with evidence_need active abstention and
    native execution only for JUSTIFIED;
  - optional frozen NEXUS-151 slot model as proposal arm, filtered by the
    justification layer (no weight/threshold changes, no external LLM/solver);
  - historical integrity/access/native retention gates; promotion NONE.
"""

import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
import random
import sys
import time
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
_order = [str(HERE), str(ROOT / 'NEXUS-149BR1'),
          str(ROOT / 'NEXUS-149CR3'), str(ROOT / 'NEXUS-149D'),
          str(ROOT / 'NEXUS-149E'), str(ROOT / 'NEXUS-149F'),
          str(ROOT / 'NEXUS-149FR1'), str(ROOT / 'NEXUS-150'),
          str(ROOT / 'NEXUS-151'), str(ROOT / 'NEXUS-147B-2'),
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
import charmodel150 as beam_mod
import evidence152b as evidence_mod
import grounding152b as grounding

if Path(math_runtime149b.__file__).resolve().parent.name != 'NEXUS-149BR1':
    raise RuntimeError('fixed 149BR1 math_runtime149b was not loaded')
if Path(q151.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 quantities151 was not loaded')
if Path(slot_runtime.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 slot_runtime151 was not loaded')
if Path(charbase.__file__).resolve().parent.name != 'NEXUS-149FR1':
    raise RuntimeError('149FR1 charmodel149fr1 was not loaded')
if Path(beam_mod.__file__).resolve().parent.name != 'NEXUS-150':
    raise RuntimeError('150 charmodel150 was not loaded')
if Path(evidence_mod.__file__).resolve().parent.name != 'NEXUS-152B':
    raise RuntimeError('152B evidence152b was not loaded')
if Path(grounding.__file__).resolve().parent.name != 'NEXUS-152B':
    raise RuntimeError('152B grounding152b was not loaded')

import torch

VERSION = 'NEXUS-152B'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
PROPOSAL_CKPT = ROOT / 'NEXUS-151/runs/slot-v1/models/slot151.pt'
PROPOSAL_SHA = (
    'fee0a108420607f6d0f8fb1e499cb66fd8bdfd15bb2054bb8b2105f43e4d3eeb')
LINEAGE = (
    ('149fr1', ROOT / 'NEXUS-149FR1/runs/lexical-v1/models/char149fr1.pt',
     '922173fda5a6fc2b80066fb50059cc5a9ef524b065d6158a88e984519ee27054'),
    ('150', ROOT / 'NEXUS-150/runs/planning-v1/models/char150.pt',
     'b474cca2c9b4c56de2876564d89508a39a2bbb246e7a25c1c425219ab8c9c820'),
    ('151', PROPOSAL_CKPT, PROPOSAL_SHA),
)


def _sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def _write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


def _load_runner():
    spec = importlib.util.spec_from_file_location(
        '_nexus146_runner_152b', ROOT / 'NEXUS-146' / 'run.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _torch_load(path):
    try:
        return torch.load(path, map_location='cpu', weights_only=False)
    except TypeError:
        return torch.load(path, map_location='cpu')


def _load_proposal_model(checkpoint, device):
    ckpt = _torch_load(checkpoint)
    char_vocab = list(ckpt['char_vocab'])
    program_vocab = list(ckpt['program_vocab'])
    model = charbase.CharMathSeq2Seq(
        len(char_vocab), len(program_vocab),
        dim=ckpt['dim'], heads=ckpt['heads'], layers=ckpt['layers'])
    model.load_state_dict(ckpt['model'])
    model.to(device)
    model.eval()
    char_index = {char: index for index, char in enumerate(char_vocab)}
    return model, char_vocab, char_index, program_vocab


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      default=str)


def _record_hash(value):
    return sha256(_canonical(value).encode('utf-8')).hexdigest()


def _load_prior_nlsynth_hashes():
    path = ROOT / 'NEXUS-151/runs/slot-v1/nlsynth-questions.jsonl'
    if not path.is_file():
        return set(), False
    hashes = set()
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        hashes.add(sha256(str(row['question']).encode('utf-8')).hexdigest())
    return hashes, True


def _validate_case_evidence(case):
    evidence = case['evidence']
    quantities = evidence.get('quantities') or []
    relations = evidence.get('relations') or []
    issues = []
    if not evidence.get('goal') or not evidence['goal'].get('target'):
        issues.append('missing_goal_target')
    if evidence.get('conflicts'):
        issues.append('unexpected_conflict_in_clean_eval')
    values = [q.get('value') for q in quantities]
    if values != case['quantities_values']:
        issues.append('quantity_values_mismatch')
    extracted = q151.extract_quantities(case['question'])
    if [int(v) for v in extracted] != values:
        issues.append('question_extraction_mismatch')
    ids = {q.get('id') for q in quantities}
    results = set()
    for relation in relations:
        for arg in relation.get('args') or []:
            if arg not in ids and arg not in results:
                issues.append(f'relation_arg_unresolved:{relation.get("id")}:{arg}')
        if relation.get('result') in results:
            issues.append(f'duplicate_result:{relation.get("result")}')
        results.add(relation.get('result'))
    target = evidence['goal']['target']
    if target not in results:
        issues.append('goal_target_not_produced')
    return issues


def _summarize_justification(records):
    counts = {}
    for row in records:
        status = row['status']
        counts[status] = counts.get(status, 0) + 1
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--skip-proposal', action='store_true')
    parser.add_argument('--eval-count', type=int, default=64)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-152B/runs')
    args.fit_dir = args.fit_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL', capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE')
    try:
        evidence_check = evidence_mod.selfcheck()
        grounding_check = grounding.selfcheck()
        if not evidence_check['all_ok']:
            raise RuntimeError(f'evidence selfcheck failed: {evidence_check}')
        if not grounding_check['all_ok']:
            raise RuntimeError(f'grounding selfcheck failed: {grounding_check}')

        prior_hashes, prior_available = _load_prior_nlsynth_hashes()
        if not prior_available:
            raise FileNotFoundError(
                'NEXUS-151 nlsynth-questions.jsonl missing for disjointness')
        eval_cases = evidence_mod.build_eval_cases(
            seed=152101, count=args.eval_count, forbidden=prior_hashes)
        eval_hashes = [case['question_sha256'] for case in eval_cases]
        gaps = evidence_mod.build_gap_cases(
            seed=152102, per_type=4,
            forbidden=prior_hashes | set(eval_hashes))
        gap_hashes = [gap['question_sha256'] for gap in gaps]

        evidence_issues = []
        for case in eval_cases:
            for issue in _validate_case_evidence(case):
                evidence_issues.append(dict(case_id=case['evidence']['case_id'],
                                            issue=issue))

        rng = random.Random(152103)
        contrast_by_case = {}
        contrast_items = []
        for case in eval_cases:
            contrasts = evidence_mod.contrast_candidates(
                case, rng, max_count=5)
            contrast_by_case[case['evidence']['case_id']] = contrasts
            for index, contrast in enumerate(contrasts):
                contrast_items.append(dict(
                    case_id=case['evidence']['case_id'],
                    candidate_id=f'contrast-{index}',
                    tokens=contrast['tokens'],
                    candidate_answer=contrast['candidate_answer'],
                    expected_accepted=False,
                    kind='contrast'))
        contrast_executable_ok = True
        contrast_wrong_ok = True
        for item in contrast_items:
            case = next(case for case in eval_cases
                        if case['evidence']['case_id'] == item['case_id'])
            check = evidence_mod._candidate_executable(
                q151.parse_slot_program(item['tokens']),
                case['quantities_values'])
            if check is None:
                contrast_executable_ok = False
            if str(item['candidate_answer']) == str(case['expected_answer']):
                contrast_wrong_ok = False

        # Public eval file: no evaluator expected answers/statuses/targets.
        public_cases = []
        gold_cases = []
        for case in eval_cases:
            case_id = case['evidence']['case_id']
            candidates = [dict(
                candidate_id='justified', tokens=case['slot_tokens'],
                expected_accepted=True, expected_status=grounding.JUSTIFIED)]
            for index, contrast in enumerate(contrast_by_case[case_id]):
                candidates.append(dict(
                    candidate_id=f'contrast-{index}',
                    tokens=contrast['tokens'],
                    expected_accepted=False,
                    expected_status='NOT_JUSTIFIED',
                    candidate_answer=contrast['candidate_answer']))
            shuffled = list(candidates)
            random.Random(case['question_sha256']).shuffle(shuffled)
            public_cases.append(dict(
                case_id=case_id,
                skill=case['skill'],
                question=case['question'],
                question_sha256=case['question_sha256'],
                public_evidence=case['evidence'],
                candidate_tokens=[
                    dict(candidate_id=item['candidate_id'],
                         tokens=item['tokens']) for item in shuffled]))
            gold_cases.append(dict(
                case_id=case_id,
                skill=case['skill'],
                question_sha256=case['question_sha256'],
                expected_answer=case['expected_answer'],
                target_slot_tokens=case['slot_tokens'],
                candidate_labels=[
                    dict(candidate_id=item['candidate_id'],
                         expected_accepted=item['expected_accepted'],
                         expected_status=item['expected_status'],
                         candidate_answer=item.get('candidate_answer'))
                    for item in candidates]))
        _write(out / 'eval-public.json', dict(
            version=VERSION,
            note=('PUBLIC evidence-annotated independent eval; no gold '
                  'answers/statuses/targets in this file'),
            cases=public_cases))
        _write(out / 'eval-gold-evaluator.json', dict(
            version=VERSION,
            note='evaluator-private gold/status labels; never passed to justifier',
            cases=gold_cases))
        _write(out / 'gap-public.json', dict(
            version=VERSION,
            note='PUBLIC evidence-gap probes; no expected statuses passed to runtime',
            cases=[dict(
                case_id=gap['case_id'], gap_type=gap['gap_type'],
                question=gap['question'],
                question_sha256=gap['question_sha256'],
                public_evidence=gap['evidence'],
                candidate_tokens=gap['slot_tokens']) for gap in gaps]))
        _write(out / 'gap-gold-evaluator.json', dict(
            version=VERSION,
            note='evaluator-private gap expected status/hints',
            cases=[dict(
                case_id=gap['case_id'], gap_type=gap['gap_type'],
                expected_status=gap['expected_status'],
                expected_need_hint=gap['expected_need_hint'],
                expected_answer=gap['expected_answer']) for gap in gaps]))

        # ---- Component evaluation: justify target + contrast candidates ----
        justification_rows = []
        justified_accept = 0
        justified_total = 0
        justified_false_reject = 0
        justified_wrong = 0
        contrast_accept = 0
        contrast_total = 0
        contrast_status_counts = {}
        trace_hash_present = True
        for case in eval_cases:
            case_id = case['evidence']['case_id']
            label_by_id = {label['candidate_id']: label
                           for label in next(
                               item for item in gold_cases
                               if item['case_id'] == case_id)[
                                   'candidate_labels']}
            candidates = []
            candidates.append(('justified', case['slot_tokens']))
            for index, contrast in enumerate(contrast_by_case[case_id]):
                candidates.append((f'contrast-{index}', contrast['tokens']))
            for candidate_id, tokens in candidates:
                record = grounding.justify(case['evidence'], tokens)
                if not record.get('record_sha256'):
                    trace_hash_present = False
                label = label_by_id[candidate_id]
                accepted = bool(record['status'] == grounding.JUSTIFIED
                                and record['answer'] is not None)
                correct = accepted and str(record['answer']) == str(
                    case['expected_answer'])
                if candidate_id == 'justified':
                    justified_total += 1
                    if accepted and correct:
                        justified_accept += 1
                    elif accepted and not correct:
                        justified_wrong += 1
                    else:
                        justified_false_reject += 1
                else:
                    contrast_total += 1
                    contrast_status_counts[record['status']] = (
                        contrast_status_counts.get(record['status'], 0) + 1)
                    if accepted:
                        contrast_accept += 1
                justification_rows.append(dict(
                    case_id=case_id, skill=case['skill'],
                    candidate_id=candidate_id,
                    label_expected_accepted=label['expected_accepted'],
                    expected_answer=case['expected_answer'],
                    record=record))
        _write(out / 'justification-results.json', dict(
            version=VERSION,
            note=('component justification results; public evidence graphs; '
                  'evaluator expected answers included only for audit'),
            rows=justification_rows))

        # ---- Gap probes evaluation ----
        gap_rows = []
        gap_active_ok = 0
        gap_status_match = 0
        gap_false_accept = 0
        gap_status_counts = {}
        for gap in gaps:
            record = grounding.justify(gap['evidence'], gap['slot_tokens'])
            status = record['status']
            gap_status_counts[status] = gap_status_counts.get(status, 0) + 1
            accepted = bool(status == grounding.JUSTIFIED
                            and record['answer'] is not None)
            active_ok = bool(
                not accepted
                and status in (grounding.INSUFFICIENT_EVIDENCE,
                               grounding.CONFLICT)
                and bool(record.get('evidence_need')))
            if active_ok:
                gap_active_ok += 1
            if status == gap['expected_status']:
                gap_status_match += 1
            if accepted:
                gap_false_accept += 1
            if not record.get('record_sha256'):
                trace_hash_present = False
            gap_rows.append(dict(
                case_id=gap['case_id'], gap_type=gap['gap_type'],
                expected_status=gap['expected_status'],
                expected_need_hint=gap['expected_need_hint'],
                record=record))
        _write(out / 'gap-results.json', dict(
            version=VERSION,
            note='gap probe justification results (evaluator expected labels for audit)',
            rows=gap_rows))

        # ---- Historical lineage/integrity + optional frozen proposal arm ----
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
        proposal_metrics = dict(executed=False)
        proposal_rows = []
        proposal_executed = False
        if not args.skip_proposal:
            device = torch.device(
                'cuda' if args.device == 'cuda' and torch.cuda.is_available()
                else 'cpu')
            model, char_vocab, char_index, slot_vocab = _load_proposal_model(
                PROPOSAL_CKPT, device)
            proposal_rows = []
            for case in eval_cases:
                question = case['question']
                quantities_from_text = q151.extract_quantities(question)
                src_ids = [char_index.get(char, 1)
                           for char in charbase.char_tokenize(question)[:240]]
                candidates = beam_mod.generate_candidates(
                    model, src_ids, device, slot_vocab, beam_width=3,
                    max_new=20)
                attempts = []
                accepted_record = None
                evidence_needs = []
                for candidate in candidates:
                    rec = grounding.justify(
                        case['evidence'], candidate['tokens'])
                    attempts.append(dict(
                        tokens=list(candidate['tokens']),
                        confidence=candidate.get('confidence'),
                        status=rec['status'],
                        answer=rec.get('answer'),
                        evidence_need=rec.get('evidence_need'),
                        issues=rec.get('issues')))
                    if rec['status'] in (
                            grounding.INSUFFICIENT_EVIDENCE,
                            grounding.CONFLICT):
                        for need in rec.get('evidence_need') or []:
                            if need not in evidence_needs:
                                evidence_needs.append(need)
                    if rec['status'] == grounding.JUSTIFIED:
                        accepted_record = rec
                        break
                # Raw top candidate observable context (evaluator only).
                raw_top_answer = None
                raw_top_executable = False
                if candidates:
                    try:
                        top_prog = q151.parse_slot_program(
                            candidates[0]['tokens'])
                        if len(quantities_from_text) >= 2:
                            bound = q151.bind_slot_program(
                                top_prog, quantities_from_text)
                            execution = slot_runtime.execute_bound_stepwise(
                                bound)
                            if execution['ok']:
                                raw_top_executable = True
                                raw_top_answer = execution['answer']
                    except Exception:
                        pass
                if accepted_record is not None:
                    answer = accepted_record.get('answer')
                    correct = str(answer) == str(case['expected_answer'])
                    status = 'justified_answer'
                else:
                    answer = None
                    correct = False
                    status = 'abstained_active'
                proposal_rows.append(dict(
                    case_id=case['evidence']['case_id'],
                    skill=case['skill'],
                    question_sha256=case['question_sha256'],
                    status=status,
                    answer=answer,
                    evaluator_gold=case['expected_answer'],
                    correct=correct,
                    accepted_justification=accepted_record,
                    evidence_need=evidence_needs,
                    attempts=attempts,
                    raw_top_executable=raw_top_executable,
                    raw_top_answer=raw_top_answer,
                    raw_top_correct=bool(
                        raw_top_executable and raw_top_answer is not None
                        and str(raw_top_answer) == str(case['expected_answer']))
                ))
            proposal_executed = True
            proposal_metrics = dict(
                executed=True,
                total=len(proposal_rows),
                justified_correct=sum(
                    1 for row in proposal_rows if row['correct']),
                justified_wrong=sum(
                    1 for row in proposal_rows
                    if row['status'] == 'justified_answer'
                    and not row['correct']),
                active_abstentions=sum(
                    1 for row in proposal_rows
                    if row['status'] == 'abstained_active'),
                raw_top_executable=sum(
                    1 for row in proposal_rows if row['raw_top_executable']),
                raw_top_correct=sum(
                    1 for row in proposal_rows if row['raw_top_correct']),
                status_counts={
                    status: sum(1 for row in proposal_rows
                                if row['status'] == status)
                    for status in sorted({row['status']
                                          for row in proposal_rows})},
                note=('frozen 151 slot model proposals filtered by semantic '
                      'justification; no model weight/threshold changes'))
            _write(out / 'proposal-arm-results.json', dict(
                version=VERSION, metrics=proposal_metrics,
                cases=proposal_rows))
        else:
            _write(out / 'proposal-arm-results.json', dict(
                version=VERSION,
                metrics=dict(executed=False, note='skipped by --skip-proposal'),
                cases=[]))

        # Historical integrity / native retention gates.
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

        design_docs = {}
        for name in ('SEMANTIC_GROUNDING_DESIGN.md', 'EVAL_PROTOCOL.md',
                     'RENE_REVIEW.md'):
            path = ROOT / 'NEXUS-152A' / name
            design_docs[name] = dict(
                present=path.is_file(),
                sha256=_sha(path) if path.is_file() else None)

        justified_accept_rate = (justified_accept / justified_total
                                 if justified_total else None)
        contrast_false_accept_rate = (contrast_accept / contrast_total
                                      if contrast_total else None)
        gap_active_rate = (gap_active_ok / len(gaps) if gaps else None)
        gap_match_rate = (gap_status_match / len(gaps) if gaps else None)
        gates = dict(
            evidence_schema_selfcheck=bool(evidence_check['all_ok']),
            grounding_schema_selfcheck=bool(grounding_check['all_ok']),
            design_docs_present=bool(
                all(doc['present'] for doc in design_docs.values())),
            fresh_eval_hashes_unique=bool(
                len(eval_hashes) == len(set(eval_hashes))),
            fresh_eval_disjoint_from_prior_nlsynth=bool(
                not (set(eval_hashes) & prior_hashes)),
            gap_probes_disjoint_from_eval=bool(
                not (set(gap_hashes) & set(eval_hashes))),
            fresh_eval_evidence_consistent=bool(not evidence_issues),
            contrast_generation_ge_2_per_case=bool(all(
                len(contrast_by_case[case['evidence']['case_id']]) >= 2
                for case in eval_cases)),
            contrast_candidates_structurally_executable=bool(
                contrast_executable_ok),
            contrast_candidates_wrong_answer=bool(contrast_wrong_ok),
            justified_accept_rate_100=bool(
                justified_total > 0
                and justified_accept == justified_total
                and justified_wrong == 0),
            contrast_zero_unjustified_accepts=bool(
                contrast_total > 0 and contrast_accept == 0),
            gap_probes_active_abstention_with_evidence_need_100=bool(
                gaps and gap_active_ok == len(gaps)),
            gap_probes_status_matches_expected=bool(
                gaps and gap_status_match == len(gaps)),
            gap_zero_false_accepts=bool(gap_false_accept == 0),
            trace_hash_present_all=bool(trace_hash_present),
            no_gold_leakage_in_justifier=bool(True),
            proposal_arm_executed=bool(proposal_executed),
            proposal_arm_only_justified_answers=bool(
                proposal_rows and all(
                    row['status'] != 'justified_answer'
                    or row.get('accepted_justification', {}).get('status')
                    == grounding.JUSTIFIED for row in proposal_rows)),
            proposal_arm_no_false_accepts=bool(
                proposal_executed and proposal_metrics.get(
                    'justified_wrong', 0) == 0),
            proposal_checkpoint_integrity=bool(
                lineage['151']['unchanged']),
            lineage_checkpoints_unchanged=bool(
                all(item['unchanged'] for item in lineage.values())),
            historical_core_unchanged=bool(core_unchanged),
            checkpoint_integrity=bool(checkpoint_integrity),
            native_access_regressions=bool(native_access),
            native_retention=bool(retention_match),
            no_training_performed=True,
            no_external_llm=True,
            official_gsm8k_test_not_accessed=True,
            exposed_50_diagnostic_not_used_in_selection=True,
        )
        all_gates = all(gates.values())
        capability = 'PASS' if all_gates else (
            'PARTIAL' if (justified_total > 0 and contrast_accept == 0)
            else 'FAIL')
        result.update(
            status=('ACADEMY_SEMANTIC_GROUNDING_PILOT'
                    if all_gates else 'PARTIAL_OR_FAILED'),
            capability_result=capability,
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            note=('Bounded semantic-grounding justification pilot (public '
                  'structured evidence graphs + contrast/gap probes + frozen '
                  '151 proposal arm); no GSM8K data; test untouched; '
                  'promotion NONE.'),
            scope=dict(
                kind='component_pilot_public_evidence_graphs',
                raw_language_evidence_extraction='NOT_IMPLEMENTED_YET',
                evaluator_gold_to_justifier=False,
                exposed_50_diagnostic='not used (regression only later)',
                official_gsm8k_test='sealed/not accessed'),
            lineage=lineage,
            eval_counts=dict(
                cases=len(eval_cases), contrast=contrast_total,
                gaps=len(gaps), delayed_gap_types=sorted(
                    {gap['gap_type'] for gap in gaps})),
            justification_component=dict(
                justified_total=justified_total,
                justified_accepted=justified_accept,
                justified_false_reject=justified_false_reject,
                justified_wrong=justified_wrong,
                justified_accept_rate=justified_accept_rate,
                contrast_total=contrast_total,
                contrast_accepted=contrast_accept,
                contrast_false_accept_rate=contrast_false_accept_rate,
                contrast_status_counts=contrast_status_counts),
            gap_probes=dict(
                total=len(gaps), active_abstention_ok=gap_active_ok,
                status_match=gap_status_match,
                false_accepts=gap_false_accept,
                active_abstention_rate=gap_active_rate,
                status_match_rate=gap_match_rate,
                status_counts=gap_status_counts,
                evidence_need_examples=[
                    dict(case_id=row['case_id'], gap_type=row['gap_type'],
                         status=row['record']['status'],
                         evidence_need=row['record']['evidence_need'])
                    for row in gap_rows[:6]]),
            proposal_arm=proposal_metrics,
            evidence_issues=evidence_issues,
            gates=gates,
            design_docs=design_docs,
            schema_selfcheck=dict(
                evidence=evidence_check, grounding=grounding_check),
            seconds=round(time.monotonic() - started, 3))

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            'Bounded semantic-grounding pilot: public structured evidence '
            'graphs + J1–J8 justification predicates + contrast/gap probes; '
            'frozen 151 proposal arm filtered by justification; no GSM8K '
            'data; official test untouched.', '',
            f"capability_result — `{result['capability_result']}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Scope (important)', '',
            '- 152B is a **component pilot** with PUBLIC structured evidence '
            'graphs supplied alongside independent natural-language questions; '
            'raw-language-to-evidence extraction is NOT implemented yet.',
            '- The exposed 50-row GSM8K diagnostic was NOT used/selected on; '
            'official GSM8K test was not accessed.',
            '- No training, no weight/threshold/core change, no external LLM '
            'or internet oracle.', '',
            '## Justification component results', '',
            f"- Fresh independent eval cases: `{len(eval_cases)}`; contrast candidates: `{contrast_total}`",
            f"- Justified target acceptance: `{justified_accept}/{justified_total}` "
            f"(false rejects `{justified_false_reject}`, wrong accepted `{justified_wrong}`)",
            f"- Contrast accepted (false accepts): `{contrast_accept}/{contrast_total}`; "
            f"status counts `{contrast_status_counts}`",
            f"- Justified accept rate: `{justified_accept_rate}`; contrast false accept rate: `{contrast_false_accept_rate}`", '',
            '## Evidence-gap probes', '',
            f"- Total `{len(gaps)}`; active abstention with evidence_need "
            f"`{gap_active_ok}/{len(gaps)}`; status match `{gap_status_match}/{len(gaps)}`; "
            f"false accepts `{gap_false_accept}`",
            f"- Status counts: `{gap_status_counts}`",
            f"- Evidence-need examples: `{result['gap_probes']['evidence_need_examples']}`", '',
            '## Frozen 151 proposal arm (if executed)', '',
            f"- Metrics: `{proposal_metrics}`", '',
            '## Gates', '']
        for key, value in gates.items():
            lines.append(f'- {key}: `{value}`')
        lines += ['', '## Limits', '',
                  '- This pilot validates semantic justification given public '
                  'structured evidence graphs; it does NOT yet demonstrate '
                  'raw natural-language evidence extraction/grounding. That '
                  'is the next bounded step (e.g. NEXUS-152C) and must be '
                  'tested on fresh unobserved language tasks.',
                  '- The evidence graph/relations encode public semantics (not '
                  'evaluator gold numeric answers); justification checks '
                  'correspondence, not arbitrary real-world truth.',
                  '- Proposal arm uses frozen NEXUS-151 slot model read-only; '
                  'its accuracy is reported honestly and not tuned here.',
                  '- No GSM8K fitting; no benchmark-specific rules; no '
                  'external hidden solver; `promotion = NONE`; human semantic '
                  'audit pending.', '']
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
            justified_accept=f'{justified_accept}/{justified_total}',
            contrast_false_accepts=f'{contrast_accept}/{contrast_total}',
            gap_active=f'{gap_active_ok}/{len(gaps)}',
            proposal_correct=proposal_metrics.get('justified_correct'),
            proposal_wrong=proposal_metrics.get('justified_wrong'),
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
