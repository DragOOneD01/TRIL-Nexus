"""Experimental bidirectional English translator for the frozen TRIL-Nexus core."""

import argparse
from contextlib import redirect_stdout
import json
import os
from pathlib import Path
import re
import sys
import time
import traceback

import torch

import nexus028 as old
import nexus028r1 as parent
import nexus028r1_validation as legacy_validation
from nexus028r2 import request_from_text
import nexus028r3_contract as contract
import nexus028r3_training as training


NAME = 'NEXUS-028R3-ENGLISH-HRL-TRANSLATOR'
QUANTITY_PENDING = '028r3/pending-quantity'
GROUPS = ('quantity', 'roles', 'reverse', 'roundtrip', 'counterfactual', 'missing', 'recovery')


class Session(parent.Session):
    def propose(self, text):
        sequence = None
        try:
            sequence = old.neural(self.model, self.vocab, self.semantic, text, '@forward', self.x.device)
            plan = contract.parse(sequence, self.x)
            if plan['kind'] == 'class' and len(set(plan['queries'])) != len(plan['queries']):
                raise ValueError('The proposal repeats a class query.')
            return {'sequence': sequence, 'plan': plan}
        except (ValueError, RuntimeError) as exc:
            return {'plan': None, 'error': str(exc), 'sequence': sequence}

    def render(self, native):
        if native.get('kind') not in ('quantity', 'math', 'road', 'class') or native['status'] != 'ANSWER':
            return None
        try:
            proposal = old.neural(self.model, self.vocab, self.semantic, contract.reverse_source(native),
                                  '@reverse', self.x.device)
            text = contract.checked_english(proposal, native)
            return {**proposal, 'copy_conserved': text is not None, 'text': text}
        except (ValueError, RuntimeError) as exc:
            return {'copy_conserved': False, 'text': None, 'error': str(exc)}

    def complete_plan(self, plan, path, proposal=None):
        if plan['kind'] != 'quantity':
            return super().complete_plan(plan, path, proposal)
        native = contract.execute_quantity(self.x, self.a, plan)
        if native['status'] == 'MISSING_VALUE':
            self.dialogue.put(QUANTITY_PENDING, plan)
        return {'status': native['status'], 'path': path, 'plan': plan, 'proposal': proposal,
                'native': native, 'realization': self.render(native), 'conditional_on_proposal': True}

    def direct(self, evidence):
        if isinstance(evidence, dict) and evidence.get('kind') == 'quantity':
            if set(evidence) != {'kind', 'steps', 'unit'} or not isinstance(evidence['steps'], list):
                raise ValueError('Typed quantity evidence requires steps and an output unit.')
            return contract.execute_quantity(self.x, self.a, evidence)
        return super().direct(evidence)

    def turn(self, text='', evidence=None):
        pending = self.dialogue.get(QUANTITY_PENDING)
        if pending is None:
            return super().turn(text, evidence)
        self.dialogue.put(QUANTITY_PENDING, None)
        raw = text.strip().removeprefix('value:').strip() if isinstance(text, str) else ''
        followup = isinstance(text, str) and (text.startswith('value:') or re.fullmatch(r'[0-9]+', raw))
        if evidence is not None or not followup:
            return super().turn(text, evidence)
        missing = contract.validate_quantity(pending)
        if not re.fullmatch(r'[0-9]{1,5}', raw):
            self.dialogue.put(QUANTITY_PENDING, pending)
            return {'status': 'MISSING_VALUE', 'path': 'dialogue_operand', 'native': {'missing': missing}}
        steps = [dict(step) for step in pending['steps']]
        steps[missing[0]['index']]['value'] = int(raw)
        result = self.complete_plan({**pending, 'steps': steps}, 'dialogue_operand')
        self.turn_count += 1
        self.dialogue.put(f'028r1/turn/{self.turn_count}', {'text': text, 'reply': result})
        return result


def describe_expression(plan):
    parts = []
    for step in plan['steps']:
        if 'op' not in step:
            parts.append(f'{step["value"]} {contract.UNITS[step["unit"]][3]}')
        else:
            right, left = parts.pop(), parts.pop()
            operator = {'add': 'plus', 'mul': 'times', 'div': 'divided by'}[step['op']]
            parts.append(f'({left} {operator} {right})')
    return parts[0]


def message(reply):
    native = reply.get('native') or {}
    status = reply['status']
    if status == 'MISSING_VALUE':
        missing = native.get('missing')
        if missing:
            return f'What value should I use in {contract.UNITS[missing[0]["unit"]][3]}?'
        return 'What value should I use?'
    if reply.get('path') == 'attributed_sources':
        source = (reply.get('source_result') or {}).get('recommended') or {}
        if source.get('text') and source.get('source_url'):
            return f'One sourced definition is “{source["text"]}”. Source: {source["source_url"]}'
        return 'I do not have enough attributed evidence for a reliable definition.'
    if status == 'ANSWER':
        rendered = (reply.get('realization') or {}).get('text')
        if rendered and reply.get('conditional_on_proposal'):
            plan = reply['plan']
            if plan['kind'] == 'quantity':
                interpretation = describe_expression(plan)
                return f'I interpreted your request as {interpretation}. {rendered}'
            if plan['kind'] == 'class':
                premises = '; '.join(f'{who} is {role}' for who, role in plan['facts'])
                return f'Using the premises I extracted ({premises}): {rendered}'
            return f'Under the interpretation I extracted: {rendered}'
        if rendered:
            return rendered
        if native.get('kind') == 'road' and native.get('route_state') == 'unreachable':
            return 'The supplied directed graph has no route between those endpoints.'
        if reply.get('path') in ('formal', 'independent_evidence') and type(native.get('answer')) is int:
            unit = contract.UNITS[native['unit']][3] if native.get('kind') == 'quantity' else ''
            return f'Native result: {native["answer"]}{(" " + unit) if unit else ""}.'
        return 'I reached a native result but could not express it reliably. Could you clarify the request?'
    if status == 'OK' and native.get('skills'):
        return 'Available native procedures: ' + ', '.join(sorted(native['skills'])) + '.'
    if native.get('reason') == 'non_integral_result':
        return 'This interface can report whole-number results. This result is not a whole number in the requested unit.'
    return 'I cannot answer that reliably yet. Could you state the facts and the question separately?'


def console(session, log, deadline):
    print('TRIL-Nexus: Ask me in English. Type quit to finish.', flush=True)
    with (session.a.run / 'turns.jsonl').open('x', encoding='utf-8') as turns:
        while time.monotonic() < deadline:
            try:
                text = input('You: ').strip()
            except EOFError:
                return
            if text.casefold() == 'quit' or time.monotonic() >= deadline:
                return
            if not text:
                continue
            try:
                with redirect_stdout(log):
                    result = session.turn(**request_from_text(text))
                reply = message(result)
            except (TypeError, ValueError, RuntimeError) as exc:
                result = {'status': 'ERROR', 'error': str(exc)}
                reply = 'I could not process that request. Could you restate it?'
            print(json.dumps({'text': text, 'message': reply, 'trace': result}, ensure_ascii=False),
                  file=turns, flush=True)
            print(f'TRIL-Nexus: {reply}', flush=True)


def exam(path, new_session, folder, deadline):
    raw = path.read_bytes()
    if len(raw) > 2_000_000:
        raise ValueError('Independent exam exceeds the file limit.')
    cases = json.loads(raw.decode('utf-8-sig'))
    if not isinstance(cases, list) or not 1 <= len(cases) <= 256:
        raise ValueError('Independent exam requires a list of 1–256 cases.')
    counts = {key: {'correct': 0, 'attempted': 0, 'total': 0} for key in GROUPS}
    identities = set()
    for case in cases:
        group, turns, identity = case['group'], case['turns'], case['id']
        if group not in counts or identity in identities or not 1 <= len(turns) <= 8:
            raise ValueError('Use unique case IDs, supported groups and one to eight turns.')
        identities.add(identity)
        counts[group]['total'] += 1
        checks = [turn['expect'] for turn in turns]
        for turn, check in zip(turns, checks):
            if set(turn['request']) - {'text', 'evidence'} or 'status' not in check:
                raise ValueError('Only text and evidence enter inference. Each check needs a status.')
            if 'realization' in check and (not isinstance(check['realization'], list) or not check['realization']):
                raise ValueError('Provide a nonempty list of expected English realizations.')
        if group in ('quantity', 'roles', 'roundtrip', 'counterfactual') and not all(
                isinstance(check.get('plan'), dict) and 'answer' in check.get('native', {}) for check in checks):
            raise ValueError('Forward and roundtrip cases must grade the complete plan and native answer.')
        if group in ('reverse', 'roundtrip') and not all('realization' in check for check in checks):
            raise ValueError('Reverse and roundtrip cases must grade English output.')
        if group == 'counterfactual' and (len(checks) != 2 or
                                          checks[0]['native']['answer'] == checks[1]['native']['answer']):
            raise ValueError('A counterfactual pair must grade two different answers.')
        if group == 'missing' and not (len(checks) >= 2 and checks[0]['status'] == 'MISSING_VALUE' and
                                       checks[-1].get('path') == 'dialogue_operand' and
                                       'answer' in checks[-1].get('native', {})):
            raise ValueError('Grade the operand request and the native answer after the follow-up.')
        if group == 'recovery' and not any(turn['request'].get('text') and turn['request'].get('evidence')
                                           and check.get('path') == 'independent_evidence'
                                           and 'plan' in check.get('proposal', {})
                                           and 'answer' in check.get('native', {})
                                           for turn, check in zip(turns, checks)):
            raise ValueError('Recovery must grade the language proposal and the independently grounded answer.')
    with (folder / 'exam.jsonl').open('x', encoding='utf-8') as log:
        for case in cases:
            if time.monotonic() >= deadline:
                break
            session = new_session()
            rows = []
            for turn in case['turns']:
                if time.monotonic() >= deadline:
                    break
                try:
                    actual = session.turn(**turn['request'])
                except (TypeError, ValueError, RuntimeError) as exc:
                    actual = {'status': 'ERROR', 'error': str(exc)}
                expected = turn['expect']
                rows.append({'actual': actual, 'expected': expected, 'request': turn['request'],
                             'match': actual['status'] != 'ERROR' and legacy_validation.compare(actual, expected)})
            attempted = len(rows) == len(case['turns'])
            correct = attempted and all(row['match'] for row in rows)
            group = counts[case['group']]
            group['attempted'] += attempted
            group['correct'] += correct
            print(json.dumps({'id': case['id'], 'correct': correct, 'turns': rows}, ensure_ascii=False),
                  file=log, flush=True)
    complete = all(g['attempted'] == g['total'] for g in counts.values())
    return {'sha256': old.digest(raw), 'groups': counts, 'complete': complete,
            'passed': complete and all(g['total'] and 10 * g['correct'] >= 9 * g['total'] for g in counts.values())}


def load_candidate(path, baseline, original_vocab, device):
    report_path = path.parent / 'summary.json'
    summary = old.ir.c.read(report_path)
    old.b.require(summary['stage'] == NAME and summary['gates']['protected_integrity'] is True
                  and summary['gates']['frozen_native'] is True
                  and path.name == 'translator.pt' and b_sha(path) == summary['checkpoint_sha256'],
                  'Candidate lineage or integrity could not be verified.')
    for source, digest in summary['implementation_sha256'].items():
        old.b.require(b_sha(parent.ROOT / source) == digest, f'Candidate source mismatch: {source}')
    state = torch.load(path, map_location='cpu', weights_only=True)
    words = state['vocab']
    old.b.require(state['parent'] == parent.CHECKPOINT_SHA and state['dim'] == baseline.dim
                  and words[:original_vocab.n] == original_vocab.itos and len(set(words)) == len(words),
                  'Candidate vocabulary or parent mismatch.')
    vocab = old.Vocab([], [])
    vocab.itos = words
    vocab.stoi = {word: i for i, word in enumerate(words)}
    vocab.n = len(words)
    model = old.Transducer(vocab.n, dim=state['dim'])
    model.load_state_dict(state['model'], strict=True)
    return model.to(device).eval().requires_grad_(False), vocab


def b_sha(path):
    return old.b.sha(path)


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--train', action='store_true', help='Train only the 028R3 translator')
    source.add_argument('--candidate', type=Path, help='Use a previously saved 028R3 translator.pt')
    parser.add_argument('--interactive', action='store_true')
    parser.add_argument('--exam', type=Path, help='Run an owner-supplied independent exam')
    parser.add_argument('--retention', action='store_true', help='Repeat archived integrated retention')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--online', action='store_true', help='Allow bounded source acquisition in the console')
    parser.add_argument('--updates', type=int, default=600)
    parser.add_argument('--batch', type=int, default=8)
    parser.add_argument('--train-seconds', type=int, default=1200)
    args = parser.parse_args()
    if not 1 <= args.updates <= 800 or not 4 <= args.batch <= 12 or not 60 <= args.train_seconds <= 1200:
        parser.error('Bounds are 1–800 updates, batch 4–12, and 60–1200 training seconds.')
    if args.exam and args.online:
        parser.error('Use a separate console for live acquisition.')
    for key in ('candidate', 'exam'):
        if getattr(args, key):
            setattr(args, key, getattr(args, key).resolve())
    return args


def main():
    a = cli()
    os.chdir(parent.ROOT)
    a.previous, a.checkpoints, a.parent = old.b.IR2, Path('runs'), old.R3RUN
    a.threads, a.eval_batch, a.history_cases = 4, 12, 8
    a.steps, a.seconds_per_item, a.r2_report = 4_000_000, 15.0, None
    a.term_budget, a.docs_per_provider, a.study_budget = 9, 1, 16
    a.network_budget, a.no_formal, a.offline = 12, False, not a.online
    a.run = Path('runs') / NAME / str(time.time_ns())
    a.run.mkdir(parents=True, exist_ok=False)
    report = {'stage': NAME, 'status': 'BLOCKED', 'run_id': a.run.name, 'argv': sys.argv,
              'configuration': {k: str(v) if isinstance(v, Path) else v for k, v in vars(a).items()},
              'parents': {'IR3_summary': '093ab8ad77a7c5acb7169c4b1f4344fdf7699f22465c61c2407f9029b12d8fe6',
                          '027R3_summary': old.R3HASH, '028_interface': parent.CHECKPOINT_SHA},
              'promotion': {'approved': False}, 'core_weight_updates': 0,
              'gates': {'retention': None, 'independent_exam': None, 'live_acquisition': None}}
    start = time.monotonic()
    protected = {}
    print('Verifying historical files and loading the frozen TRIL-Nexus core.', flush=True)
    try:
        protected = {p.relative_to(parent.ROOT).as_posix(): parent.digest(p) for p in parent.protected_paths(a.run)}
        old.b.write(a.run / 'protected_before.json', {'schema': 1, 'sha256': protected})
        report['snapshot_seconds'] = round(time.monotonic() - start, 2)
        report['implementation_sha256'] = {k: v for k, v in protected.items() if k.startswith('nexus028r3')}
        if a.device == 'cuda':
            total = torch.cuda.get_device_properties(0).total_memory
            torch.cuda.set_per_process_memory_fraction(min(1.0, 2 * 1024**3 / total), 0)
        with (a.run / 'diagnostics.log').open('x', encoding='utf-8') as log:
            with redirect_stdout(log):
                x, historical, (_, _, baseline, original_vocab, semantic, parent_dir, evidence_report) = parent.load(a, report)
            native = {**x.models, 'investigator': x.inv, 'premise': x.ver, 'evidence': x.ev,
                      'academy': semantic.model, 'historical_interface': baseline}
            before = {name: old.b.tensor_hash(model) for name, model in native.items()}
            report['native_tensor_sha256_before'] = before
            if a.train:
                vocab, examples, dev = training.build_training_data(x, a, original_vocab, parent_dir)
                old.b.write(a.run / 'curriculum_train.json', examples)
                old.b.write(a.run / 'curriculum_dev.json', dev)
                started_training = time.monotonic()
                model = training.train_translator(a, baseline, vocab, semantic, examples, dev, report)
                report['training']['seconds'] = round(time.monotonic() - started_training, 2)
                with (a.run / 'translator.pt').open('xb') as checkpoint:
                    torch.save({'model': model.state_dict(), 'vocab': vocab.itos, 'dim': model.dim,
                                'parent': parent.CHECKPOINT_SHA}, checkpoint)
                report['checkpoint_sha256'] = b_sha(a.run / 'translator.pt')
                report['status'] = 'TRAINED_UNPROMOTED'
            else:
                model, vocab = load_candidate(a.candidate, baseline, original_vocab, x.device)
                report['loaded_candidate_sha256'] = b_sha(a.candidate)
                report['status'] = 'CANDIDATE_LOADED'

            def open_session():
                return Session(x, a, model, vocab, semantic, parent_dir, evidence_report)

            interface_before = old.b.tensor_hash(model)
            report['selected_tensor_sha256'] = interface_before
            if a.retention or a.exam:
                print('Replaying the integrated HRL, investigation and legacy translator retention checks.', flush=True)
                with redirect_stdout(log):
                    report['retention'] = legacy_validation.retention(x, a, historical)
                report['gates']['retention'] = report['retention']['passed']
            if a.exam:
                with redirect_stdout(log):
                    report['exam'] = exam(a.exam, open_session, a.run, time.monotonic() + 600)
                report['gates']['independent_exam'] = report['exam']['passed']
                report['status'] = ('EXAM_TARGET_MET' if report['exam']['passed'] else 'EXAM_PARTIAL_OR_FAIL')
            if a.interactive:
                session = open_session()
                try:
                    console(session, log, time.monotonic() + 600)
                finally:
                    session.save(a.run)
                    report['source_acquisition'] = session.source_report
            after = {name: old.b.tensor_hash(m) for name, m in native.items()}
            report['native_tensor_sha256_after'] = after
            report['gates']['frozen_native'] = before == after
            report['gates']['frozen_candidate_after_selection'] = interface_before == old.b.tensor_hash(model)
    except KeyboardInterrupt:
        report['status'] = 'INTERRUPTED'
    except Exception as exc:
        report.update(status='ERROR', error=str(exc), traceback=traceback.format_exc())
        print(f'Run stopped: {exc}', flush=True)
    finally:
        changed = []
        for path, digest in protected.items():
            try:
                same = parent.digest(Path(path)) == digest
            except OSError:
                same = False
            if not same:
                changed.append(path)
        report['gates']['protected_integrity'] = (not changed) if protected else None
        report['integrity_failures'] = changed
        report['seconds'] = round(time.monotonic() - start, 2)
        if a.device == 'cuda' and torch.cuda.is_initialized():
            report['cuda_peak_allocated_bytes'] = torch.cuda.max_memory_allocated()
        if changed or any(report['gates'].get(key) is False for key in ('frozen_native', 'frozen_candidate_after_selection')):
            report['status'] = 'INTEGRITY_FAILURE'
        old.b.write(a.run / 'summary.json', report)
        print(report['status'], a.run / 'summary.json', flush=True)
    return int(report['status'] not in ('TRAINED_UNPROMOTED', 'CANDIDATE_LOADED', 'EXAM_TARGET_MET')
               or any(value is False for value in report['gates'].values()))


if __name__ == '__main__':
    raise SystemExit(main())
