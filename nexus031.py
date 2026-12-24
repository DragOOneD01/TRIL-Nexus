"""NEXUS-031: Autonomous Multi-Provider Open-Domain Research integrated with Frozen TRIL-Nexus Core.

Zero retraining, zero edits to prior versions:
- Reuses frozen NEXUS-030R1 translator (67/68 across 5 exams) + frozen core (015IR3+021R1+027R3).
- Adds real multi-provider open-domain epistemic investigation (Wikipedia + Wikidata + OpenAlex +
  DuckDuckGo) with sub-query decomposition, persistent JSONL journaling, and explicit uncertainty.
- Supports --verify-controls (offline control, live multi-provider test, persistence reload test,
  and frozen-weight SHA-256 verification) and --interactive console.
"""

import argparse
from contextlib import redirect_stdout
import json
import os
from pathlib import Path
import re
import sys
import time
import traceback

import nexus028 as old
import nexus028r1 as parent
import nexus028r13_model as r13_model
import nexus028r14 as r14
import nexus028r14_model as r14_model
import nexus030 as r30
import nexus030_contract as contract
import nexus031_research as research


NAME = 'NEXUS-031-OPEN-EPISTEMIC-RESEARCH'
DEFAULT_CANDIDATE = Path('runs/NEXUS-030R1-CAUSAL-CONSEQUENCE/1797532540500017000/translator.pt')
RESEARCH_INTENT_RE = re.compile(r'^(?:research|search|look up|find out|investigate)\b', re.I)


class Session031(r30.Session030):
    """NEXUS-030R1 session enhanced with real multi-provider open-domain research & persistent journal."""

    def __init__(self, *args, journal_path, **kwargs):
        super().__init__(*args, **kwargs)
        self.open_researcher = research.OpenEpistemicInvestigator(
            journal_path, allow_online=not self.a.offline
        )

    def turn(self, text='', evidence=None):
        # 1. Explicit open-domain research intent (e.g. "research internet in aerodynamics ...")
        if evidence is None and isinstance(text, str) and RESEARCH_INTENT_RE.match(text.strip()):
            self.turn_count += 1
            res = self.open_researcher.research(text.strip())
            reply = {
                'status': res['status'],
                'path': 'open_epistemic_research',
                'research': res,
                'original_text': text.strip(),
            }
            self.dialogue.put(f'031/turn/{self.turn_count}', {'text': text, 'reply': reply})
            return reply

        # 2. Try native formal / neural proposal first
        reply = super().turn(text=text, evidence=evidence)
        prop = reply.get('proposal') or {}
        plan = reply.get('plan')
        reason = prop.get('reason')

        # 3. Trigger open-domain multi-provider research on @research plans OR low-confidence / unresolved
        #    (excluding explicit social greetings 'learned_abstention')
        needs_research = (
            evidence is None and isinstance(text, str) and text.strip()
            and (
                (isinstance(plan, dict) and plan.get('kind') == 'research')
                or (reply.get('status') in ('UNRESOLVED_LANGUAGE', 'ABSTAIN', 'UNKNOWN') and reason != 'learned_abstention')
            )
        )
        if needs_research:
            res = self.open_researcher.research(text.strip())
            return {
                **reply,
                'status': res['status'],
                'path': 'open_epistemic_research',
                'research': res,
                'original_text': text.strip(),
            }
        return reply


def format_message_031(result):
    if result.get('path') == 'open_epistemic_research':
        return research.format_research_report(result['research'], result.get('original_text', ''))
    return r30.format_message_030(result)


def run_controls(run_dir):
    """Run offline control, live multi-provider acquisition, and persistence reload controls."""
    journal_path = run_dir / 'open_epistemic_journal.jsonl'
    probe = 'research internet in aerodynamics to find out if we can beat the fastest car in the world'

    # 1. Offline control: must refuse to fabricate and report OFFLINE_NO_LIVE_NETWORK
    off = research.OpenEpistemicInvestigator(journal_path, allow_online=False)
    off_res = off.research(probe)
    offline_ok = (off_res['status'] == 'OFFLINE_NO_LIVE_NETWORK' and off_res['total_evidence'] == 0)

    # 2. Live multi-provider acquisition
    live = research.OpenEpistemicInvestigator(journal_path, allow_online=True)
    live_res = live.research(probe)
    live_ok = (
        live_res['status'] == 'RESEARCH_EVIDENCE'
        and len(live_res['providers_used']) >= 2
        and live_res['total_evidence'] >= 2
    )

    # 3. Persistence reload control (new offline instance reads saved journal!)
    reloaded = research.OpenEpistemicInvestigator(journal_path, allow_online=False)
    rel_res = reloaded.research(probe)
    persist_ok = (
        rel_res['status'] == 'RESEARCH_EVIDENCE'
        and all(f['provenance'] == 'persisted_journal' for f in rel_res['findings'] if f['evidence'])
    )

    return {
        'probe': probe,
        'offline_control': {'passed': offline_ok, 'status': off_res['status'], 'sub_queries': off_res['sub_queries']},
        'live_multi_provider': {
            'passed': live_ok,
            'status': live_res['status'],
            'providers_used': live_res['providers_used'],
            'total_evidence': live_res['total_evidence'],
            'formatted_preview': research.format_research_report(live_res, probe),
        },
        'persistence_reload': {
            'passed': persist_ok,
            'status': rel_res['status'],
            'total_evidence': rel_res['total_evidence'],
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, default=DEFAULT_CANDIDATE)
    parser.add_argument('--verify-controls', action='store_true', help='Run offline, live multi-provider, and persistence controls')
    parser.add_argument('--interactive', action='store_true')
    parser.add_argument('--offline', action='store_true', help='Disable live internet queries in interactive mode')
    parser.add_argument('--min-confidence', type=float, default=0.75)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--beam', type=int, default=4)
    a = parser.parse_args()
    a.candidate = a.candidate.resolve()

    os.chdir(parent.ROOT)
    a.previous, a.checkpoints, a.parent = old.b.IR2, Path('runs'), old.R3RUN
    a.threads, a.eval_batch, a.history_cases = 4, 12, 8
    a.steps, a.seconds_per_item, a.r2_report = 4_000_000, 15.0, None
    a.term_budget, a.docs_per_provider, a.study_budget = 9, 1, 16
    a.network_budget, a.no_formal = 12, False
    a.run = Path('runs') / NAME / str(time.time_ns())
    a.run.mkdir(parents=True, exist_ok=False)

    report = {
        'stage': NAME,
        'status': 'BLOCKED',
        'run_id': a.run.name,
        'candidate': str(a.candidate),
        'offline': a.offline,
        'core_weight_updates': 0,
        'promotion': {'approved': False},
        'gates': {
            'offline_control': None,
            'live_multi_provider': None,
            'persistence_reload': None,
            'frozen_weights': None,
        },
    }
    start = time.monotonic()
    print('Loading frozen TRIL-Nexus core + NEXUS-030R1 + spaCy + Multi-Provider Researcher...', flush=True)
    try:
        r14_model.get_tokenizer()
        r13_model.get_nlp()
        contract.load_causal_kb()
        with (a.run / 'diagnostics.log').open('x', encoding='utf-8') as log:
            with redirect_stdout(log):
                x, _, (_, _, original, _, semantic, parent_dir, evidence_report) = parent.load(a, report)
                model, vocab = r14.load_saved(a.candidate, x.device)
            report['candidate_sha256'] = old.b.sha(a.candidate)
            frozen = {**x.models, 'investigator': x.inv, 'premise': x.ver, 'evidence': x.ev,
                      'academy': semantic.model, '028_interface': original, '030r1_translator': model}
            before = {name: old.b.tensor_hash(m) for name, m in frozen.items()}

            if a.verify_controls:
                print('Running NEXUS-031 controls (offline + live multi-provider + persistence)...', flush=True)
                ctrl = run_controls(a.run)
                report['controls'] = ctrl
                report['gates']['offline_control'] = ctrl['offline_control']['passed']
                report['gates']['live_multi_provider'] = ctrl['live_multi_provider']['passed']
                report['gates']['persistence_reload'] = ctrl['persistence_reload']['passed']
                print('Controls:', json.dumps({
                    'offline': ctrl['offline_control']['passed'],
                    'live_multi_provider': ctrl['live_multi_provider']['passed'],
                    'providers': ctrl['live_multi_provider']['providers_used'],
                    'persistence_reload': ctrl['persistence_reload']['passed'],
                }), flush=True)
                print('\n--- LIVE RESEARCH PREVIEW ---\n' + ctrl['live_multi_provider']['formatted_preview'] + '\n', flush=True)
                report['status'] = 'CONTROLS_RECORDED'

            if a.interactive:
                journal_path = a.run / 'open_epistemic_journal.jsonl'
                session = Session031(
                    x, a, model, vocab, semantic, parent_dir, evidence_report,
                    beam_size=a.beam, min_confidence=a.min_confidence, journal_path=journal_path,
                )
                mode = 'OFFLINE' if a.offline else 'ONLINE multi-provider (Wikipedia+Wikidata+OpenAlex+DDG)'
                print(f'TRIL-Nexus (NEXUS-031, {mode}): Ask me in English. Type quit to finish.', flush=True)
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
                        msg = format_message_031(result)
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
    return int(report['status'] not in ('CONTROLS_RECORDED', 'SESSION_COMPLETE') or report['gates']['frozen_weights'] is False)


if __name__ == '__main__':
    raise SystemExit(main())
