"""NEXUS-031R1: Typo-resilient Multi-Provider Research + Multi-Turn Dialogue Memory.

Upgrades NEXUS-031 without modifying any prior version:
- Auto-cleans adjacent-key typos ('fatest' -> 'fastest', 'p[recious' -> 'precious') before both
  formal translation and open-domain research.
- Filters off-topic web snippets strictly by domain relevance.
- Preserves last_research across turns so follow-ups ('taking into consideration the previous
  question can you enumerate them?') enumerate attributed points from the previous turn's sources.
"""

import argparse
from contextlib import redirect_stdout
import json
import os
from pathlib import Path
import time
import traceback

import nexus028 as old
import nexus028r1 as parent
import nexus028r13_model as r13_model
import nexus028r14 as r14
import nexus028r14_model as r14_model
import nexus030 as r30
import nexus030_contract as contract
import nexus031 as r31
import nexus031_research as r31_res
import nexus031r1_research as r31r1_res


NAME = 'NEXUS-031R1-TYPO-RELEVANCE-CONTEXT'
DEFAULT_CANDIDATE = r31.DEFAULT_CANDIDATE


class Session031R1(r31.Session031):
    """NEXUS-031 session with typo compensation, relevance filtering, and multi-turn research context."""

    def __init__(self, *args, journal_path, **kwargs):
        super().__init__(*args, journal_path=journal_path, **kwargs)
        self.open_researcher = r31r1_res.OpenEpistemicInvestigatorR1(
            journal_path, allow_online=not self.a.offline
        )
        self.last_research = None

    def turn(self, text='', evidence=None):
        if evidence is None and isinstance(text, str) and text.strip():
            cleaned = r31r1_res.clean_user_text(text.strip())

            # 1. Multi-turn follow-up on previous research (e.g. "enumerate them", "previous question")
            if self.last_research is not None and r31r1_res.FOLLOWUP_RE.search(cleaned):
                self.turn_count += 1
                enum_text = r31r1_res.enumerate_from_research(self.last_research)
                reply = {
                    'status': 'RESEARCH_FOLLOWUP',
                    'path': 'open_epistemic_followup',
                    'cleaned_text': cleaned,
                    'enumeration': enum_text,
                    'based_on_queries': self.last_research.get('sub_queries', []),
                }
                self.dialogue.put(f'031r1/turn/{self.turn_count}', {'text': text, 'reply': reply})
                return reply

            # 2. Run standard 031 turn on typo-cleaned text
            reply = super().turn(text=cleaned, evidence=None)
            if reply.get('path') == 'open_epistemic_research' and reply.get('research'):
                if reply['research'].get('total_evidence', 0) > 0:
                    self.last_research = reply['research']
            reply['cleaned_text'] = cleaned
            return reply

        return super().turn(text=text, evidence=evidence)


def format_message_031r1(result):
    if result.get('path') == 'open_epistemic_followup':
        return result.get('enumeration', 'No previous research points available.')
    return r31.format_message_031(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, default=DEFAULT_CANDIDATE)
    parser.add_argument('--interactive', action='store_true')
    parser.add_argument('--offline', action='store_true')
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
        'gates': {'frozen_weights': None},
    }
    start = time.monotonic()
    print('Loading frozen TRIL-Nexus core + NEXUS-030R1 + spaCy + Typo-Resilient Researcher...', flush=True)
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

            journal_path = a.run / 'open_epistemic_journal.jsonl'
            session = Session031R1(
                x, a, model, vocab, semantic, parent_dir, evidence_report,
                beam_size=a.beam, min_confidence=a.min_confidence, journal_path=journal_path,
            )
            mode = 'OFFLINE' if a.offline else 'ONLINE multi-provider + typo fix + context'
            print(f'TRIL-Nexus (NEXUS-031R1, {mode}): Ask me in English. Type quit to finish.', flush=True)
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
                    msg = format_message_031r1(result)
                    print(f'TRIL-Nexus: {msg}', flush=True)
                    with (a.run / 'turns.jsonl').open('a', encoding='utf-8') as f:
                        f.write(json.dumps({'text': text, 'message': msg, 'trace': result}, ensure_ascii=False) + '\n')
            finally:
                session.save(a.run)

            after = {name: old.b.tensor_hash(m) for name, m in frozen.items()}
            report['gates']['frozen_weights'] = (before == after)
            report['status'] = 'SESSION_COMPLETE'
    except KeyboardInterrupt:
        report['status'] = 'INTERRUPTED'
    except Exception as exc:
        report.update(status='ERROR', error=str(exc), traceback=traceback.format_exc())
        print(f'Run stopped: {exc}', flush=True)
    finally:
        report['seconds'] = round(time.monotonic() - start, 2)
        old.b.write(a.run / 'summary.json', report)
        print(report['status'], a.run / 'summary.json', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
