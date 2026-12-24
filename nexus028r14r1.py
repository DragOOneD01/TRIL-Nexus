"""NEXUS-028R14R1: Interactive console for the frozen NEXUS-028R14 DeBERTa translator.

Extends nexus028r3.console formatting without modifying any prior version:
- Adds 'sub': 'minus' to describe_expression()
- Cleanly formats @attr answers and MISSING_VALUE prompts (including shared missing distance).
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
import nexus028r3_contract as base_contract
import nexus028r14 as r14
import nexus028r14_model as r14_model


NAME = 'NEXUS-028R14R1-CONSOLE'
DEFAULT_CANDIDATE = Path('runs/NEXUS-028R14-DEBERTA-TRANSLATOR/1797528966845489500/translator.pt')


def describe_expression_r14(plan):
    stack = []
    for step in plan['steps']:
        if 'op' not in step:
            unit = base_contract.UNITS[step['unit']][3]
            stack.append(f'missing {unit}' if step['value'] is None else f"{step['value']} {unit}")
            continue
        right, left = stack.pop(), stack.pop()
        op = {'add': 'plus', 'sub': 'minus', 'mul': 'times', 'div': 'divided by'}[step['op']]
        stack.append(f'({left} {op} {right})')
    return stack[0]


def format_message(result):
    plan = result.get('plan')
    native = result.get('native') or {}
    real = result.get('realization') or {}
    status = result.get('status')

    if isinstance(plan, dict) and plan.get('kind') == 'attr':
        if status == 'ANSWER' and real.get('text'):
            return real['text']
        if status == 'ANSWER':
            ent = native.get('entity', '')
            attrs = ' and '.join(native.get('attributes', []))
            verb = 'are' if ent.casefold().endswith('s') else 'is'
            return f'{ent} {verb} {attrs}.'
        return 'I do not have enough facts in this prompt to answer that.'

    if isinstance(plan, dict) and plan.get('kind') == 'quantity':
        expr = describe_expression_r14(plan)
        if status == 'MISSING_VALUE':
            units = sorted({base_contract.UNITS[m['unit']][3] for m in native.get('missing', [])})
            u_str = ', '.join(units) or 'value'
            return f'I interpreted your request as {expr}. Missing value in {u_str} — reply with "value: <number>".'
        if status == 'ANSWER' and real.get('text'):
            return f'I interpreted your request as {expr}. {real["text"]}'
        if status == 'ABSTAIN':
            reason = native.get('reason', 'cannot compute')
            return f'I interpreted your request as {expr}, but abstained ({reason}).'

    return previous.message(result)


def run_console(session, log, deadline):
    print('TRIL-Nexus (028R14 DeBERTa + Frozen Core): Ask me in English. Type quit to finish.', flush=True)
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
        msg = format_message(result)
        print(f'TRIL-Nexus: {msg}', flush=True)
        with (session.a.run / 'turns.jsonl').open('a', encoding='utf-8') as f:
            f.write(json.dumps({'text': text, 'message': msg, 'trace': result}, ensure_ascii=False) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, default=DEFAULT_CANDIDATE)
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

    report = {'stage': NAME, 'status': 'BLOCKED', 'run_id': a.run.name, 'candidate': str(a.candidate),
              'core_weight_updates': 0, 'gates': {'frozen_weights': None}}
    start = time.monotonic()
    print('Loading frozen TRIL-Nexus core + saved 028R14 DeBERTa translator...', flush=True)
    try:
        r14_model.get_tokenizer()
        with (a.run / 'diagnostics.log').open('x', encoding='utf-8') as log:
            with redirect_stdout(log):
                x, _, (_, _, original, _, semantic, parent_dir, evidence_report) = parent.load(a, report)
                model, vocab = r14.load_saved(a.candidate, x.device)
            frozen = {**x.models, 'investigator': x.inv, 'premise': x.ver, 'evidence': x.ev,
                      'academy': semantic.model, '028_interface': original, 'r14_translator': model}
            before = {name: old.b.tensor_hash(m) for name, m in frozen.items()}
            session = r14.SessionR14(x, a, model, vocab, semantic, parent_dir, evidence_report, beam_size=a.beam)
            try:
                run_console(session, log, time.monotonic() + 600)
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
