"""NEXUS-030R2: Autonomous Multi-Provider Online Epistemic Fallback on Frozen NEXUS-030R1.

Zero retraining and zero edits to prior versions:
- Loads the saved NEXUS-030R1 translator.pt (verifying SHA-256).
- When the translator returns low_confidence_proposal or UNRESOLVED_LANGUAGE (excluding
  explicit social greetings 'learned_abstention') and online mode is active, uses spaCy
  noun-phrase extraction to identify candidate concept terms and autonomously invokes
  TRIL's existing multi-provider epistemic acquisition (self.investigate).
- Reports actual retrieved attributed evidence + source URLs alongside honest epistemic
  uncertainty for open/speculative questions.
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


NAME = 'NEXUS-030R2-AUTONOMOUS-ONLINE-FALLBACK'
DEFAULT_CANDIDATE = Path('runs/NEXUS-030R1-CAUSAL-CONSEQUENCE/1797532540500017000/translator.pt')

GENERIC_NOUNS = frozenset({
    'thing', 'things', 'way', 'ways', 'someone', 'somebody', 'person', 'people',
    'end', 'opinion', 'question', 'answer', 'chance', 'chances', 'percentage',
    'percent', 'world', 'time', 'lot', 'part', 'case', 'fact', 'facts',
})


def extract_research_terms(text):
    """Extract 1-3 clean alphabetic concept terms from free-form English using spaCy."""
    nlp = r13_model.get_nlp()
    doc = nlp(text)
    candidates = []

    # 1. Multi-word noun chunks (adjective/compound + noun, cleaned of determiners/pronouns)
    for chunk in doc.noun_chunks:
        words = [t.lemma_.lower() for t in chunk if t.is_alpha and t.pos_ in ('ADJ', 'NOUN', 'PROPN')]
        words = [w for w in words if len(w) > 2]
        if 1 <= len(words) <= 3:
            term = ' '.join(words)
            if term not in GENERIC_NOUNS and not all(w in GENERIC_NOUNS for w in words):
                candidates.append(term)

    # 2. Standalone content nouns/proper nouns
    for tok in doc:
        if tok.is_alpha and tok.pos_ in ('NOUN', 'PROPN') and len(tok.lemma_) > 2:
            lem = tok.lemma_.lower()
            if lem not in GENERIC_NOUNS:
                candidates.append(lem)

    # Deduplicate while prioritizing specific multi-word phrases first, then informative single nouns
    seen = set()
    ordered = []
    for c in sorted(candidates, key=lambda s: (-len(s.split()), -len(s))):
        if c not in seen and re.fullmatch(r'[a-z]+(?: [a-z]+){0,3}', c):
            seen.add(c)
            ordered.append(c)
    return ordered[:3]


class Session030R2(r30.Session030):
    """NEXUS-030R1 session enhanced with autonomous online epistemic fallback on low-confidence turns."""

    def turn(self, text='', evidence=None):
        reply = super().turn(text=text, evidence=evidence)
        prop = reply.get('proposal') or {}
        reason = prop.get('reason')

        # Autonomous epistemic investigation when online and proposal was unresolved/low-confidence
        # (never triggered on explicit greetings/chatter 'learned_abstention')
        if (evidence is None and not self.a.offline and isinstance(text, str) and text.strip()
                and reply.get('status') in ('UNRESOLVED_LANGUAGE', 'ABSTAIN', 'UNKNOWN')
                and reason != 'learned_abstention'):
            terms = extract_research_terms(text)
            investigations = []
            for term in terms:
                try:
                    inv = self.investigate(text, term)
                    investigations.append({'term': term, 'result': inv})
                    rec = (inv.get('source_result') or {}).get('recommended') or {}
                    if rec.get('text') and rec.get('source_url'):
                        return {
                            **reply,
                            'status': 'EPISTEMIC_PARTIAL',
                            'path': 'attributed_sources',
                            'epistemic_fallback': True,
                            'searched_terms': [x['term'] for x in investigations],
                            'source_result': inv.get('source_result'),
                            'all_investigations': investigations,
                        }
                except Exception as exc:
                    investigations.append({'term': term, 'error': str(exc)})
            if investigations:
                reply['epistemic_fallback'] = True
                reply['searched_terms'] = [x['term'] for x in investigations]
                reply['all_investigations'] = investigations
        return reply


def format_message_030r2(result):
    if result.get('epistemic_fallback'):
        searched = ', '.join(f"'{t}'" for t in result.get('searched_terms', []))
        rec = (result.get('source_result') or {}).get('recommended') or {}
        conf = (result.get('proposal') or {}).get('confidence')
        conf_note = f' (formal proposal confidence {conf:.1%})' if isinstance(conf, (int, float)) else ''
        if rec.get('text') and rec.get('source_url'):
            return (
                f'This question is outside my formal/graph operations{conf_note}, so I searched online ({searched}). '
                f'Attributed evidence found: "{rec["text"]}" [Source: {rec["source_url"]}]. '
                'For speculative/future probabilities not stated in premises, I still abstain from guessing a number.'
            )
        return (
            f'This question is outside my formal/graph operations{conf_note}. '
            f'I searched online for {searched}, but did not find sufficient attributed multi-source evidence for a reliable answer.'
        )
    return r30.format_message_030(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, default=DEFAULT_CANDIDATE)
    parser.add_argument('--offline', action='store_true', help='Disable live multi-provider online search')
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
        'min_confidence': a.min_confidence,
        'core_weight_updates': 0,
        'gates': {'frozen_weights': None},
    }
    start = time.monotonic()
    mode_str = 'OFFLINE' if a.offline else 'ONLINE multi-provider'
    print(f'Loading frozen TRIL-Nexus core + NEXUS-030R1 + spaCy ({mode_str})...', flush=True)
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

            session = Session030R2(
                x, a, model, vocab, semantic, parent_dir, evidence_report,
                beam_size=a.beam, min_confidence=a.min_confidence,
            )
            print(f'TRIL-Nexus (NEXUS-030R2, {mode_str}, min_conf={a.min_confidence}): Ask me in English. Type quit to finish.', flush=True)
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
                    msg = format_message_030r2(result)
                    print(f'TRIL-Nexus: {msg}', flush=True)
                    with (a.run / 'turns.jsonl').open('a', encoding='utf-8') as f:
                        f.write(json.dumps({'text': text, 'message': msg, 'trace': result}, ensure_ascii=False) + '\n')
            finally:
                session.save(a.run)

            after = {name: old.b.tensor_hash(m) for name, m in frozen.items()}
            report['gates']['frozen_weights'] = (before == after)
            report['source_report'] = evidence_report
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
