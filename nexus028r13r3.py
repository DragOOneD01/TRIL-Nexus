"""NEXUS-028R13R3: Open-domain evaluator & interactive runner using old.native_graph for @attr HLR.

Zero retraining and zero edits to prior versions: loads the saved R13R1 translator.pt,
executes @attr through old.native_graph(x, a) (native HLR reachability), runs the open-domain
exam, and supports --interactive / --online.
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
import nexus028r3 as previous
import nexus028r13 as r13
import nexus028r13_contract as contract
import nexus028r13_model as r13_model
import nexus028r13r2 as r13r2


NAME = 'NEXUS-028R13R3-OPEN-EVAL'
OPEN_EXAM = Path('nexus028r13r1_open_exam.json')
DEFAULT_CANDIDATE = r13r2.DEFAULT_CANDIDATE


def execute_attr_hlr(x, a, plan):
    """Execute @attr natively via old.native_graph(x, a) (same HLR path as @class)."""
    facts = plan['facts']
    query_raw = plan['query']
    q_cf = query_raw.casefold()

    ents = []
    props = []
    for e, p in facts:
        if e.casefold() not in [u.casefold() for u in ents]:
            ents.append(e)
        if p.casefold() not in [v.casefold() for v in props]:
            props.append(p)

    matched = next((e for e in ents if e.casefold() == q_cf), None)
    if matched is None:
        return {
            'status': 'UNKNOWN', 'kind': 'attr', 'entity': query_raw, 'attributes': [],
            'plan': plan, 'scope': 'Conditional on interlocutor-provided facts; no world-fact promotion.',
        }
    if len(ents) + len(props) > 16:
        return {'status': 'UNKNOWN', 'kind': 'attr', 'entity': matched, 'attributes': [], 'reason': 'native graph limit', 'plan': plan}

    em = {u.casefold(): f'E{k}' for k, u in enumerate(ents)}
    pm = {v.casefold(): f'P{k}' for k, v in enumerate(props)}
    edges = [list(q) for q in sorted({(em[e.casefold()], pm[p.casefold()]) for e, p in facts})]
    runner = old.native_graph(x, a)

    found = []
    trace = []
    for p in props:
        try:
            res = runner({'edges': edges, 'start': em[matched.casefold()], 'goal': pm[p.casefold()]})
        except Exception as exc:
            res = {'status': 'UNKNOWN', 'reason': str(exc)}
        trace.append({'entity': matched, 'attribute': p, 'native': res})
        if res.get('status') == 'ANSWER' and res.get('distance') == 1:
            found.append(p)

    return {
        'status': 'ANSWER' if found else 'UNKNOWN',
        'kind': 'attr',
        'entity': matched,
        'attributes': found,
        'native_calls': trace,
        'plan': plan,
        'scope': 'Conditional on interlocutor-provided facts; no world-fact promotion.',
    }


class SessionR13R3(r13.Session):
    """Overrides only @attr execution to use execute_attr_hlr(x, a, plan)."""

    def turn(self, text='', evidence=None):
        if isinstance(evidence, dict) and evidence.get('kind') == 'attr':
            self.turn_count += 1
            prop = self.propose(text) if isinstance(text, str) and text.strip() else None
            native = execute_attr_hlr(self.x, self.a, evidence)
            real = self.render(native) if native['status'] == 'ANSWER' else None
            reply = {'status': native['status'], 'path': 'independent_evidence', 'plan': evidence,
                     'proposal': prop, 'native': native, 'realization': real}
            self.dialogue.put(f'028r13r3/turn/{self.turn_count}', {'text': text, 'reply': reply})
            return reply

        if evidence is None and isinstance(text, str) and text.strip() and not text.strip().startswith('value:'):
            prop = self.propose(text)
            plan = prop.get('plan')
            if isinstance(plan, dict) and plan.get('kind') == 'attr':
                self.turn_count += 1
                native = execute_attr_hlr(self.x, self.a, plan)
                if native['status'] == 'UNKNOWN' and not self.a.offline:
                    research_reply = super(r13.Session, self).turn(f"what is {plan['query']}?")
                    if research_reply.get('status') == 'ANSWER':
                        research_reply['epistemic_fallback_from'] = 'attr_unknown'
                        return research_reply
                real = self.render(native) if native['status'] == 'ANSWER' else None
                reply = {
                    'status': native['status'], 'path': 'language', 'plan': plan,
                    'proposal': prop, 'native': native, 'realization': real,
                    'conditional_on_proposal': True,
                }
                self.dialogue.put(f'028r13r3/turn/{self.turn_count}', {'text': text, 'reply': reply})
                return reply
        return super().turn(text, evidence)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, default=DEFAULT_CANDIDATE)
    parser.add_argument('--open-exam', action='store_true')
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
        'core_weight_updates': 0,
        'promotion': {'approved': False},
        'gates': {'open_exam_90': None, 'frozen_weights': None},
    }
    start = time.monotonic()
    print('Loading frozen TRIL-Nexus core + saved R13R1 translator + spaCy...', flush=True)
    try:
        r13_model.get_nlp()
        with (a.run / 'diagnostics.log').open('x', encoding='utf-8') as log:
            with redirect_stdout(log):
                x, _, (_, _, original, _, semantic, parent_dir, evidence_report) = parent.load(a, report)
                model, vocab = r13r2.load_r13_candidate(a.candidate, x.device)
            report['candidate_sha256'] = old.b.sha(a.candidate)
            frozen = {**x.models, 'investigator': x.inv, 'premise': x.ver, 'evidence': x.ev,
                      'academy': semantic.model, '028_interface': original, 'r13r1_translator': model}
            before = {name: old.b.tensor_hash(m) for name, m in frozen.items()}

            def open_session():
                x.select.cache.clear()
                return SessionR13R3(x, a, model, vocab, semantic, parent_dir, evidence_report, beam_size=a.beam)

            if a.open_exam:
                print(f'Running open-domain exam ({OPEN_EXAM.name})...', flush=True)
                with redirect_stdout(log):
                    res = r13r2.run_open_exam(OPEN_EXAM, a.run / 'open_exam', open_session)
                report['open_exam'] = {k: v for k, v in res.items() if k != 'records'}
                report['gates']['open_exam_90'] = bool(res['total'] and 10 * res['correct'] >= 9 * res['total'])
                print(f"Open-domain exam: {res['correct']}/{res['total']} | groups={res['groups']}", flush=True)
                for rec in res['records']:
                    mark = 'PASS' if rec['correct'] else 'FAIL'
                    print(f"  [{mark}] {rec['id']} ({rec['group']})", flush=True)
                    if not rec['correct']:
                        for i, t in enumerate(rec['turns']):
                            if not t['ok']:
                                print(f"     T{i+1} actual={t['actual'].get('status')} plan={t['actual'].get('plan')} real={t['actual'].get('realization')}", flush=True)
                report['status'] = 'EXAM_RECORDED'

            if a.interactive:
                session = open_session()
                try:
                    previous.console(session, log, time.monotonic() + 600)
                finally:
                    session.save(a.run)
                if report['status'] == 'BLOCKED':
                    report['status'] = 'SESSION_COMPLETE'

            after = {name: old.b.tensor_hash(m) for name, m in frozen.items()}
            report['gates']['frozen_weights'] = (before == after)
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
