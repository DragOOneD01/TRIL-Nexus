"""NEXUS-029R1: Calibrated Confidence-Abstention Gate on Frozen NEXUS-029 Translator.

Zero retraining, zero edits to NEXUS-029:
- Loads the saved NEXUS-029 translator.pt (verifying checkpoint_sha256).
- Adds a calibrated confidence gate (default min_confidence=0.75): any neural proposal
  with confidence < min_confidence is rejected honestly as ABSTAIN (low_confidence_proposal)
  instead of forcing a bogus plan on out-of-scope opinion/paradox questions.
- Can re-verify all 4 exam suites (60 cases) + run the interactive console.
"""

import argparse
from contextlib import redirect_stdout
import json
import os
from pathlib import Path
import sys
import time
import traceback

import nexus028 as old
import nexus028r1 as parent
import nexus028r8 as r8
import nexus028r13r2 as r13r2
import nexus028r14 as r14
import nexus028r14_model as r14_model
import nexus029 as r29


NAME = 'NEXUS-029R1-CALIBRATED-ABSTENTION'
DEFAULT_CANDIDATE = Path('runs/NEXUS-029-GENERAL-BILINGUAL/1797530382548572700/translator.pt')


class Session029R1(r29.Session029):
    """NEXUS-029 session with calibrated confidence abstention gate."""

    def __init__(self, *args, min_confidence=0.75, **kwargs):
        super().__init__(*args, **kwargs)
        self.min_confidence = min_confidence

    def propose(self, text):
        prop = super().propose(text)
        seq = prop.get('sequence') or {}
        conf = seq.get('confidence', 0.0)
        if prop.get('plan') is not None and conf < self.min_confidence:
            return {
                'plan': None,
                'sequence': seq,
                'reason': 'low_confidence_proposal',
                'confidence': round(float(conf), 4),
                'rejected_plan': prop['plan'],
            }
        return prop


def format_message_029r1(result):
    prop = result.get('proposal') or {}
    if result.get('status') in ('UNRESOLVED_LANGUAGE', 'ABSTAIN') and prop.get('reason') == 'low_confidence_proposal':
        conf = prop.get('confidence', 0.0)
        return (
            f'I am abstaining honestly (proposal confidence {conf:.1%} is below threshold). '
            'This question appears to be outside my grounded formal/graph operations.'
        )
    return r29.format_message_029(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, default=DEFAULT_CANDIDATE)
    parser.add_argument('--min-confidence', type=float, default=0.75)
    parser.add_argument('--verify-all', action='store_true', help='Re-verify all 60 exam cases with the confidence gate')
    parser.add_argument('--interactive', action='store_true')
    parser.add_argument('--online', action='store_true')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--beam', type=int, default=4)
    a = parser.parse_args()
    a.candidate = a.candidate.resolve()

    os.chdir(parent.ROOT)
    a.previous, a.checkpoints, a.parent = old.b.IR2, Path('runs'), old.R3RUN
    a.threads, a.eval_batch, a.history_cases = 4, 12, 8
    a.steps, a.seconds_per_item, a.r2_report = 4_000_000, 15.0, None
    a.term_budget, a.docs_per_provider, a.study_budget = 9, 1, 16
    a.offline, a.network_budget, a.no_formal = (not a.online), 12, False
    a.run = Path('runs') / NAME / str(time.time_ns())
    a.run.mkdir(parents=True, exist_ok=False)

    report = {
        'stage': NAME,
        'status': 'BLOCKED',
        'run_id': a.run.name,
        'candidate': str(a.candidate),
        'min_confidence': a.min_confidence,
        'core_weight_updates': 0,
        'promotion': {'approved': False},
        'gates': {'all_60_preserved': None, 'frozen_weights': None},
    }
    start = time.monotonic()
    print(f'Loading frozen TRIL-Nexus core + NEXUS-029 (min_confidence={a.min_confidence})...', flush=True)
    try:
        r14_model.get_tokenizer()
        with (a.run / 'diagnostics.log').open('x', encoding='utf-8') as log:
            with redirect_stdout(log):
                x, _, (_, _, original, _, semantic, parent_dir, evidence_report) = parent.load(a, report)
                model, vocab = r14.load_saved(a.candidate, x.device)
            report['candidate_sha256'] = old.b.sha(a.candidate)
            frozen = {**x.models, 'investigator': x.inv, 'premise': x.ver, 'evidence': x.ev,
                      'academy': semantic.model, '028_interface': original, '029_translator': model}
            before = {name: old.b.tensor_hash(m) for name, m in frozen.items()}

            def open_session():
                x.select.cache.clear()
                return Session029R1(
                    x, a, model, vocab, semantic, parent_dir, evidence_report,
                    beam_size=a.beam, min_confidence=a.min_confidence,
                )

            if a.verify_all:
                print('Re-verifying all 4 exams (60 cases) under calibrated confidence gate...', flush=True)
                with redirect_stdout(log):
                    reg = r8.run_exam_suite(Path('nexus028r4_diagnostic_exam.json'), a.run / 'regression_exam', open_session)
                    indep = r8.run_exam_suite(r29.INDEPENDENT_EXAM, a.run / 'independent_exam', open_session)
                    op = r13r2.run_open_exam(r29.OPEN_EXAM, a.run / 'open_exam', open_session)
                    gen = r13r2.run_open_exam(r29.GENERAL_EXAM, a.run / 'general_exam', open_session)
                reg_c = sum(v['correct'] for v in reg['strict']['groups'].values())
                ind_c = sum(v['correct'] for v in indep['strict']['groups'].values())
                total_ok = reg_c + ind_c + op['correct'] + gen['correct']
                report['scores'] = {
                    'regression': f'{reg_c}/15', 'independent': f'{ind_c}/24',
                    'open': f"{op['correct']}/{op['total']}", 'general': f"{gen['correct']}/{gen['total']}",
                    'total': f'{total_ok}/60',
                }
                report['gates']['all_60_preserved'] = (total_ok == 60)
                print('Calibrated gate verification:', json.dumps(report['scores']), flush=True)
                report['status'] = 'EXAM_RECORDED'

            if a.interactive:
                session = open_session()
                print(f'TRIL-Nexus (NEXUS-029R1, min_conf={a.min_confidence}): Ask me in English. Type quit to finish.', flush=True)
                try:
                    deadline = time.monotonic() + 600
                    while time.monotonic() < deadline:
                        try:
                            text = input('You: ').strip()
                        except EOFError:
                            break
                        if not text:
                            continue
                        if text.lower() in ('quit', 'exit', 'q'):
                            break
                        with redirect_stdout(log):
                            result = session.turn(text=text)
                        msg = format_message_029r1(result)
                        print(f'TRIL-Nexus: {msg}', flush=True)
                        with (a.run / 'turns.jsonl').open('a', encoding='utf-8') as f:
                            f.write(json.dumps({'text': text, 'message': msg, 'trace': result}, ensure_ascii=False) + '\n')
                finally:
                    session.save(a.run)
                if report['status'] == 'BLOCKED':
                    report['status'] = 'SESSION_COMPLETE'

            after = {name: old.b.tensor_hash(m) for name, m in frozen.items()}
            report['gates']['frozen_weights'] = (before == after)
    except KeyboardInterrupt:
        report['status'] = 'INTERRUPTED'
    except Exception as exc:
        report.update(status='ERROR', error=str(exc), traceback=traceback.format_exc())
        print(f'Run stopped: {exc}', flush=True)
    finally:
        report['seconds'] = round(time.monotonic() - start, 2)
        old.b.write(a.run / 'summary.json', report)
        print(report['status'], a.run / 'summary.json', flush=True)
    return int(report['status'] not in ('EXAM_RECORDED', 'SESSION_COMPLETE') or report['gates']['frozen_weights'] is False)


if __name__ == '__main__':
    raise SystemExit(main())
