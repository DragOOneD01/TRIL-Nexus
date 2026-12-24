"""NEXUS-031R2: Non-Hardcoded Multi-Provider Research + DeBERTa Contextual Ranking + UD Negation.

Zero retraining, zero hardcoded domain synonym maps, zero edits to prior versions.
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
import nexus030_contract as contract
import nexus031 as r31
import nexus031r1 as r31r1
import nexus031r2_research as r31r2_res


NAME = 'NEXUS-031R2-CONTEXTUAL-MULTI-PROVIDER'
DEFAULT_CANDIDATE = r31.DEFAULT_CANDIDATE


class Session031R2(r31r1.Session031R1):
    """NEXUS-031R1 session upgraded with OOV-only spellcheck, UD negation, and DeBERTa contextual ranking."""

    def __init__(self, *args, journal_path, **kwargs):
        super().__init__(*args, journal_path=journal_path, **kwargs)
        self.open_researcher = r31r2_res.OpenEpistemicInvestigatorR2(
            journal_path,
            allow_online=not self.a.offline,
            deberta_encoder=self.model.deberta,
            device=self.x.device,
        )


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
    print('Loading frozen TRIL-Nexus core + NEXUS-030R1 + DeBERTa Contextual Multi-Provider Researcher...', flush=True)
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
            session = Session031R2(
                x, a, model, vocab, semantic, parent_dir, evidence_report,
                beam_size=a.beam, min_confidence=a.min_confidence, journal_path=journal_path,
            )
            mode = 'OFFLINE' if a.offline else 'ONLINE 4-provider + DeBERTa ranking + UD negation'
            print(f'TRIL-Nexus (NEXUS-031R2, {mode}): Ask me in English. Type quit to finish.', flush=True)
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
                    msg = r31r1.format_message_031r1(result)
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
