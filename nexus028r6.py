"""Frozen English translator with bounded HRL/Frontier plan adjudication."""

import argparse
from contextlib import redirect_stdout
import json
import os
from pathlib import Path
import sys
import time
import traceback

import torch

import nexus028 as old
import nexus028r1 as parent
import nexus028r1_validation as legacy_validation
import nexus028r3 as previous
import nexus028r4_diagnostic as diagnostic
import nexus028r5 as typed
import nexus028r6_frontier as frontier


NAME = 'NEXUS-028R6-FRONTIER-ADJUDICATION'


class Session(typed.Session):
    def propose(self, text):
        greedy = super().propose(text)
        available = []
        observations = frontier.observation_spans(text)
        trace = {}
        try:
            available, decode_trace = frontier.proposals(self, text, greedy)
            selected, trace = frontier.adjudicate(self, available, observations)
        except (ValueError, RuntimeError) as exc:
            selected = None
            decode_trace = {'error': str(exc)}
            trace = {'reason': 'adjudication_error', 'selected': None}
        verification = {'candidates': available, 'observation_spans': observations, 'beam': decode_trace,
                        'frontier': trace, 'greedy_r5': greedy}
        if selected is not None:
            candidate = available[selected]
            return {'plan': candidate['plan'], 'sequence': {'tokens': candidate['tokens'], 'terminated': True},
                    'selection': 'frontier', 'verification': verification}
        plan = greedy.get('plan')
        # Preserve the existing narrow research/formal/road routes where the
        # witness schema is inapplicable. Quantity and class never use this
        # bypass when independent observations fail to settle the proposals.
        if (plan is not None and plan['kind'] in ('math', 'road', 'research')
                and not (observations['measurements'] or observations['explicit_roles'])):
            return {**greedy, 'selection': 'unchanged_legacy_route', 'verification': verification}
        return {'plan': None, 'error': trace.get('reason') or 'interpretation_unresolved',
                'selection': 'abstain', 'verification': verification}


def scoring_details(path, report_path):
    counts = {'eligible_turns': 0, 'attempted_turns': 0, 'answer_plan_in_candidates': 0, 'greedy_r5': 0,
              'decoder_top_same_candidates': 0, 'structural_control': 0, 'frontier_correct': 0,
              'frontier_other_plan': 0, 'frontier_abstained': 0, 'frontier_calls': 0}
    with path.open(encoding='utf-8-sig') as file:
        requests = json.load(file)
    expected_turns = {(case['id'], i): turn['expect']['plan'] for case in requests
                      for i, turn in enumerate(case['turns'])
                      if isinstance(turn['expect'].get('plan'), dict) and not turn['request'].get('evidence')
                      and turn['expect']['plan']['kind'] in ('quantity', 'class')}
    counts['eligible_turns'] = len(expected_turns)
    details = []
    with report_path.open(encoding='utf-8') as file:
        for case in map(json.loads, file):
            for idx, turn in enumerate(case['turns']):
                key = case['id'], idx
                if key not in expected_turns:
                    continue
                counts['attempted_turns'] += 1
                expected = frontier.canonical(expected_turns[key])
                actual = turn['actual']
                proposal = actual.get('proposal') or {}
                verification = proposal.get('verification') or {}
                candidates = [frontier.canonical(row['plan']) for row in verification.get('candidates', [])]
                frontier_trace = verification.get('frontier') or {}
                greedy = frontier.canonical((verification.get('greedy_r5') or {}).get('plan'))
                picked = frontier_trace.get('selected')
                control = frontier_trace.get('structural_control')
                coverage = expected in candidates
                decoder_correct = bool(candidates and candidates[0] == expected)
                frontier_correct = picked is not None and candidates[picked] == expected
                control_correct = control is not None and candidates[control] == expected
                greedy_correct = greedy == expected
                counts['answer_plan_in_candidates'] += coverage
                counts['greedy_r5'] += greedy_correct
                counts['decoder_top_same_candidates'] += decoder_correct
                counts['structural_control'] += control_correct
                counts['frontier_correct'] += frontier_correct
                counts['frontier_other_plan'] += picked is not None and not frontier_correct
                counts['frontier_abstained'] += picked is None
                counts['frontier_calls'] += frontier_trace.get('controller_calls', 0)
                details.append({'case': case['id'], 'turn': idx + 1, 'candidate_count': len(candidates),
                                'correct_plan_in_candidates': coverage, 'greedy_R5_correct': greedy_correct,
                                'decoder_top_correct': decoder_correct, 'structural_control_correct': control_correct,
                                'frontier_correct': frontier_correct, 'frontier_selected_index': picked,
                                'reason': frontier_trace.get('reason'), 'native_status': actual.get('status')})
    coverage = counts['answer_plan_in_candidates']
    return {'counts': counts, 'correct_given_plan_present': {
        'decoder_top': counts['decoder_top_same_candidates'] / coverage if coverage else None,
        'frontier': counts['frontier_correct'] / coverage if coverage else None}, 'turns': details}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', default=diagnostic.CANDIDATE, type=Path)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    exam_options = parser.add_mutually_exclusive_group()
    exam_options.add_argument('--exam', action='store_true', help='Repeat the fixed 028R4 cases as regression probes')
    exam_options.add_argument('--exam-file', type=Path, help='Run an owner-supplied independent exam')
    parser.add_argument('--retention', action='store_true', help='Repeat archived integrated retention')
    a = parser.parse_args()
    a.candidate = a.candidate.resolve()
    exam_file = a.exam_file.resolve() if a.exam_file else diagnostic.EXAM if a.exam else None
    os.chdir(parent.ROOT)
    a.previous, a.checkpoints, a.parent = old.b.IR2, Path('runs'), old.R3RUN
    a.threads, a.eval_batch, a.history_cases = 4, 12, 8
    a.steps, a.seconds_per_item, a.r2_report = 4_000_000, 15.0, None
    a.term_budget, a.docs_per_provider, a.study_budget = 9, 1, 16
    a.network_budget, a.no_formal, a.offline = 12, False, True
    a.run = Path('runs') / NAME / str(time.time_ns())
    a.run.mkdir(parents=True, exist_ok=False)
    report = {'stage': NAME, 'status': 'BLOCKED', 'run_id': a.run.name, 'argv': sys.argv,
              'core_weight_updates': 0, 'interface_updates': 0, 'promotion': {'approved': False},
              'limits': {'complete_plans': frontier.PLAN_LIMIT, 'beam_width': frontier.BEAM_WIDTH,
                         'decode_tokens': frontier.MAX_TOKENS, 'evaluation_seconds': 600},
              'integrity_scope': 'pinned runtime inputs and frozen tensors',
              'gates': {'retention': None, 'regression_exam': None, 'independent_exam': None}}
    start = time.monotonic()
    print('Loading the frozen TRIL-Nexus core and candidate.', flush=True)
    try:
        if a.device == 'cuda':
            total = torch.cuda.get_device_properties(0).total_memory
            torch.cuda.set_per_process_memory_fraction(min(1.0, 2 * 1024**3 / total), 0)
        with (a.run / 'diagnostics.log').open('x', encoding='utf-8') as log:
            with redirect_stdout(log):
                x, historical, (_, _, baseline, vocab, semantic, parent_dir, evidence_report) = parent.load(a, report)
                model, vocab = previous.load_candidate(a.candidate, baseline, vocab, x.device)
            report['load_seconds'] = round(time.monotonic() - start, 2)
            report['candidate_sha256'] = old.b.sha(a.candidate)
            report['parents'] = {'IR3_summary_sha256': old.b.sha(old.b.IR3 / 'summary.json'),
                                 '027R3_summary_sha256': old.R3HASH, '028_interface_sha256': parent.CHECKPOINT_SHA,
                                 'candidate_summary_sha256': old.b.sha(a.candidate.with_name('summary.json')),
                                 '021R1_source_sha256': parent.COMPOSER_SHA,
                                 'R5_source_sha256': old.b.sha(Path(typed.__file__))}
            report['source_sha256'] = {Path(path).name: old.b.sha(Path(path)) for path in (__file__, frontier.__file__)}
            models = {**x.models, 'investigator': x.inv, 'premise': x.ver, 'evidence': x.ev,
                      'academy': semantic.model, 'historical_interface': baseline, 'candidate': model}
            before = {name: old.b.tensor_hash(module) for name, module in models.items()}

            def open_session():
                return Session(x, a, model, vocab, semantic, parent_dir, evidence_report)

            if a.retention or a.exam_file:
                print('Replaying archived integrated retention.', flush=True)
                with redirect_stdout(log):
                    report['retention'] = legacy_validation.retention(x, a, historical)
                report['gates']['retention'] = report['retention']['passed']
            if exam_file:
                print('Measuring the decoder and Frontier on the same candidate sets.', flush=True)
                with redirect_stdout(log):
                    report['exam'] = previous.exam(exam_file, open_session, a.run, time.monotonic() + 600)
                report['selection'] = scoring_details(exam_file, a.run / 'exam.jsonl')
                gate = 'independent_exam' if a.exam_file else 'regression_exam'
                report['gates'][gate] = report['exam']['passed']
                report['status'] = 'EXAM_RECORDED'
                print(json.dumps(report['selection']['counts']), flush=True)
            else:
                session = open_session()
                try:
                    previous.console(session, log, time.monotonic() + 600)
                finally:
                    session.save(a.run)
                report['status'] = 'SESSION_COMPLETE'
            report['gates']['frozen_weights'] = before == {
                name: old.b.tensor_hash(module) for name, module in models.items()}
    except KeyboardInterrupt:
        report['status'] = 'INTERRUPTED'
    except Exception as exc:
        report.update(status='ERROR', error=str(exc), traceback=traceback.format_exc())
        print(f'Run stopped: {exc}', flush=True)
    finally:
        report['seconds'] = round(time.monotonic() - start, 2)
        if a.device == 'cuda' and torch.cuda.is_initialized():
            report['cuda_peak_allocated_bytes'] = torch.cuda.max_memory_allocated()
        old.b.write(a.run / 'summary.json', report)
        print(report['status'], a.run / 'summary.json', flush=True)
    return int(report['status'] not in ('EXAM_RECORDED', 'SESSION_COMPLETE')
               or any(value is False for value in report['gates'].values()))


if __name__ == '__main__':
    raise SystemExit(main())
