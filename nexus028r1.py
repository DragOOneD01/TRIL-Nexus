"""Frozen TRIL-Nexus language interface with an independent evidence channel."""

import argparse
import json
import os
import re
import sys
import time
import traceback
from pathlib import Path
from types import SimpleNamespace

import torch

import nexus021r1 as composition
import nexus027r3 as acquisition
import nexus028 as old
from agent_handoff.version_guard_v1 import digest, files_for


ROOT = Path(__file__).resolve().parent
NAME = 'NEXUS-028R1-ADVISORY-LANGUAGE'
CHECKPOINT = Path('runs/NEXUS-028-NATIVE-NEURAL-LINGUISTIC/1797511376089154000/selected_interface.pt')
CHECKPOINT_SHA = '29fa39c598d916ddeeb9d75d92f7732a60d66039f249b51c9365ccd3da13125d'
SUMMARY_SHA = '55f755c11731cd39f650611b465e257ea61742f31cb971236ca363d6425c7845'
SOURCE_SHA = '89fcb804e6393e8d04d44a8f190bfbac270ded2d0cf713dfe154dfdd7ff3ecfa'
COMPOSER_SHA = '551d77208c0f7b049f3e7a43ae0b14f741f7e2eec7a94899b1c08a31d6188c41'
PENDING = '028r1/pending-operand'
b, ir = old.b, old.ir


class Session:
    def __init__(self, x, a, model, vocab, semantic, parent_dir, parent_report, ask=None):
        self.x, self.a = x, a
        self.model, self.vocab, self.semantic = model, vocab, semantic
        self.lexicon = b.Lexicon(x.mod, x.mod.Journal.restore(parent_dir / 'language_memory_final.jsonl'))
        self.dialogue = old.jr.Dialogue(x.mod, parent_dir / 'dialogue.jsonl')
        self.concepts = x.mod.Journal.restore(parent_dir / 'attributed_concepts.jsonl')
        self.evidence = ir.EvidenceMemory.restore(x.mod, parent_dir / 'epistemic_memory.jsonl')
        self.source_report = {'acquisition': []}
        self.parent_report = parent_report
        self.research = None
        self.turn_count = 0
        self.ask = ask

    def propose(self, text):
        try:
            proposal = old.neural(self.model, self.vocab, self.semantic, text, '@forward', self.x.device)
            return {'sequence': proposal, 'plan': old.parse_plan(proposal, self.x)}
        except (ValueError, RuntimeError) as exc:
            return {'plan': None, 'error': str(exc)}

    def render(self, native):
        # Native result, without the input prompt, is the decoder's sole input.
        if native.get('kind') not in ('math', 'road', 'class') or native['status'] not in ('ANSWER', 'MISSING_VALUE'):
            return None
        if native.get('route_state') == 'unreachable':
            return None
        try:
            return old.realize(self.model, self.vocab, self.semantic, native, self.x.device)
        except (ValueError, RuntimeError) as exc:
            return {'text': None, 'error': str(exc)}

    def formal(self, expression):
        out = ir.command(expression, self.x.mem, self.x.nt, self.x.select,
                         self.a.steps, self.a.seconds_per_item)
        return {**out, 'kind': 'math'}

    def direct(self, evidence):
        if not isinstance(evidence, dict):
            raise ValueError('Provide a typed evidence object')
        kind = evidence.get('kind')
        if kind == 'math':
            expression = evidence.get('expression')
            if not isinstance(expression, str) or not 1 <= len(expression) <= 256:
                raise ValueError('Provide a formal expression of up to 256 characters')
            return self.formal(expression)
        if kind not in ('road', 'english', 'route_cost'):
            raise ValueError('Supported evidence kinds are math, road, english and route_cost')
        if kind == 'english':
            ask = self.ask if self.ask is not None else lambda _: '?'
            out = ir.english_command(json.dumps(evidence), self.x, self.a, ask=ask)
        else:
            out = ir.graph_command(json.dumps(evidence), self.x, self.a)
        if kind != 'route_cost' or out['status'] != 'ANSWER':
            route_state = ('unknown' if out.get('distance') is None else
                           'unreachable' if out['distance'] == self.x.m.r.r7.UNREACH else 'reachable')
            return {**out, 'kind': 'road', 'answer': out.get('distance'), 'route_state': route_state}
        rate = evidence.get('rate')
        if type(rate) is not int or not 0 <= rate <= 1000:
            return {'kind': kind, 'status': 'MISSING_VALUE' if rate is None else 'CLARIFY',
                    'field': 'rate', 'native_graph': out}
        # Invoke the existing 021R1 cost capability using the independently
        # grounded Frontier distance and IR3's acquired formal memory.
        runtime = SimpleNamespace(r9=self.x.m.r.r9, models=self.x.models, d=self.x.device,
                                  a=SimpleNamespace(batch=self.a.eval_batch),
                                  g=ir.g, nt=self.x.nt, mem=self.x.mem, select=self.x.select)
        trace = {}
        try:
            result = composition.Composer(runtime).execute(
                'cost_vm', {'distance': out['distance'], 'rate': rate}, {}, False, trace)
        except composition.Blocked:
            return {'kind': kind, 'status': 'ABSTAIN', 'native_graph': out, 'trace': trace}
        return {'kind': kind, 'status': 'ANSWER', 'answer': result['answer'],
                'route_state': result['state'], 'native_graph': out, 'trace': trace}

    def investigate(self, text, term, math=False):
        if not re.fullmatch(r'[A-Za-z]+(?:[ -][A-Za-z]+){0,5}', term):
            raise ValueError('Provide a public concept term')
        if self.research is None:
            self.research = acquisition.Runtime(
                self.x, self.a, self.semantic, self.lexicon, self.concepts,
                self.evidence, self.dialogue, {'lessons': self.parent_report.get('acquisition', [])},
                self.source_report)
        term = term.casefold()
        if math:
            result = self.research.math(term, allow_online=not self.a.offline)
        else:
            result = self.research.definition(text, term, allow_online=not self.a.offline)
        return {'status': result['status'], 'path': 'attributed_sources', 'source_result': result}

    def complete_plan(self, plan, path, proposal=None):
        native = old.execute_plan(self.x, self.a, plan)
        if plan['kind'] == 'road' and native.get('answer') == self.x.m.r.r7.UNREACH:
            native['route_state'] = 'unreachable'
        if plan['kind'] == 'class' and any(call['native'].get('status') != 'ANSWER'
                                            for call in native.get('native_calls', [])):
            native['status'] = 'PARTIAL' if native.get('answer') else 'ABSTAIN'
        if native['status'] == 'MISSING_VALUE':
            self.dialogue.put(PENDING, plan)
        reply = {'status': native['status'], 'path': path, 'plan': plan, 'proposal': proposal,
                 'native': native, 'realization': self.render(native), 'conditional_on_proposal': True}
        if native['status'] == 'MISSING_VALUE':
            reply.update(field='value', request='Please supply the value for the proposed calculation.')
        return reply

    def turn(self, text='', evidence=None):
        if not isinstance(text, str) or len(text) > 4000:
            raise ValueError('Provide text of up to 4000 characters')
        text = text.strip()
        self.turn_count += 1
        turn = self.turn_count
        pending = self.dialogue.get(PENDING)
        if pending is not None:
            self.dialogue.put(PENDING, None)
        if evidence is not None:
            # Resolve supplied evidence first. The parser cannot suppress or
            # change this result, including when its proposed endpoint differs.
            native = self.direct(evidence)
            reply = {'status': native['status'], 'path': 'independent_evidence', 'native': native,
                     'provenance': 'interlocutor_typed_evidence',
                     'proposal': self.propose(text) if text else None, 'realization': self.render(native)}
        elif pending and (text.startswith('value:') or re.fullmatch(r'[0-9]+', text)):
            value = text.removeprefix('value:').strip()
            if re.fullmatch(r'[0-9]{1,5}', value):
                reply = self.complete_plan({**pending, 'value': int(value)}, 'dialogue_operand')
            else:
                self.dialogue.put(PENDING, pending)
                reply = {'status': 'MISSING_VALUE', 'path': 'dialogue_operand', 'field': 'value'}
        elif not text:
            reply = {'status': 'CLARIFY', 'reason': 'Please supply a request or typed evidence.'}
        elif text.startswith('research:'):
            term = text[9:].strip()
            reply = self.investigate(f'What is {term}?', term)
        elif text.startswith('study:'):
            reply = self.investigate(text, text[6:].strip(), math=True)
        else:
            formal = self.formal(text)
            if formal['status'] in ('ANSWER', 'OK', 'ABSTAIN'):
                reply = {'status': formal['status'], 'path': 'formal', 'native': formal,
                         'realization': self.render(formal)}
            else:
                proposal = self.propose(text)
                plan = proposal['plan']
                if plan is None:
                    reply = {'status': 'UNRESOLVED_LANGUAGE', 'path': 'language', 'proposal': proposal,
                             'reason': 'Please clarify the request or supply independent premises.'}
                elif plan['kind'] == 'research':
                    reply = {**self.investigate(text, plan['term']), 'proposal': proposal, 'plan': plan}
                else:
                    reply = self.complete_plan(plan, 'language', proposal)
        self.dialogue.put(f'028r1/turn/{turn}', {'text': text, 'evidence': evidence, 'reply': reply})
        return reply

    def save(self, folder):
        self.dialogue.save(folder / 'dialogue.jsonl')
        self.lexicon.j.save(folder / 'language_memory.jsonl')
        self.concepts.save(folder / 'attributed_concepts.jsonl')
        self.evidence.save(folder / 'epistemic_memory.jsonl')
        if self.research is not None:
            self.source_report.update(calls=self.research.net.calls, trace=self.research.net.trace,
                                      blocked=self.research.net.blocked, formal=self.research.fd.info)


def load(a, report):
    expected = {CHECKPOINT: CHECKPOINT_SHA, CHECKPOINT.parent / 'summary.json': SUMMARY_SHA,
                Path('nexus028.py'): SOURCE_SHA, Path('nexus021r1.py'): COMPOSER_SHA,
                Path('nexus021.py'): '107318e0b43379e406aa2aad6387521c27639c6418e875d1726db02c019b8710'}
    for path, sha in expected.items():
        b.require(b.sha(path) == sha, f'Parent identity mismatch: {path}')
    old.preflight(a, report)
    x, historical = b.restore(a, report)
    semantic = old.j.Semantic(a, x, report)
    lexicon, _, parent_dir, parent_report = old.parent(a, report, x)
    x.evidence = ir.EvidenceMemory.restore(x.mod, parent_dir / 'epistemic_memory.jsonl')
    state = torch.load(CHECKPOINT, map_location='cpu', weights_only=True)
    pairs = old.lexical(lexicon, x)
    train = old.make_curriculum(x, a, pairs, 'train')
    vocab = old.Vocab(train, sorted({op for _, op in pairs}))
    b.require(state['parent'] == old.R3HASH and state['vocab'] == vocab.itos,
              'Checkpoint parent or vocabulary mismatch')
    model = old.Transducer(vocab.n, dim=state['dim'])
    model.load_state_dict(state['state'], strict=True)
    model.to(x.device).eval().requires_grad_(False)
    return x, historical, (x, a, model, vocab, semantic, parent_dir, parent_report)


def protected_paths(run):
    # Include historical runs, curricula, sources and checksums. Virtualenvs,
    # caches, and the newly allocated run are not historical project state.
    roots = [p.name for p in ROOT.iterdir() if p.is_file()]
    roots.extend(('nexus', 'tests', 'agent_handoff', 'runs'))
    return [p for p in files_for(ROOT, roots)
            if '__pycache__' not in p.parts and run.resolve() not in p.parents]


def console(session, deadline):
    print('TRIL-Nexus 028R1. Text, native: <expression>, graph <JSON>, english <JSON>, research: <term>, study: <term>, or a JSON request.', flush=True)
    while time.monotonic() < deadline:
        try:
            text = input('You > ').strip()
        except EOFError:
            return
        if text.lower() == 'quit':
            return
        try:
            if text.startswith('{'):
                request = json.loads(text)
            elif text.startswith('graph ') or text.startswith('english '):
                command, payload = text.split(' ', 1)
                request = {'evidence': {**json.loads(payload), 'kind': 'road' if command == 'graph' else 'english'}}
            elif text.startswith('native:'):
                request = {'evidence': {'kind': 'math', 'expression': text[7:].strip()}}
            else:
                request = {'text': text}
            if time.monotonic() >= deadline:
                return
            out = session.turn(**request)
        except (ValueError, TypeError, RuntimeError) as exc:
            out = {'status': 'CLARIFY', 'reason': str(exc)}
        print(json.dumps(out, ensure_ascii=False), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--retention', action='store_true', help='Repeat the archived IR3, 021R1 and 027 retention probes')
    parser.add_argument('--exam', type=Path, help='Owner-supplied independent JSON exam')
    parser.add_argument('--online', action='store_true', help='Allow bounded 027R3 source discovery in the console')
    a = parser.parse_args()
    if a.exam:
        a.exam = a.exam.resolve()
    if a.exam and a.online:
        parser.error('Use a separate console run for live acquisition')
    os.chdir(ROOT)
    a.offline = not a.online
    a.previous, a.checkpoints, a.parent = b.IR2, Path('runs'), old.R3RUN
    a.threads, a.eval_batch, a.history_cases = 4, 12, 8
    a.steps, a.seconds_per_item, a.r2_report = 4_000_000, 15.0, None
    a.term_budget, a.docs_per_provider, a.study_budget = 9, 1, 16
    a.network_budget, a.no_formal = 12, False
    a.run = Path('runs') / NAME / str(time.time_ns())
    a.run.mkdir(parents=True, exist_ok=False)
    report = {'stage': NAME, 'status': 'BLOCKED', 'run_id': a.run.name,
              'argv': sys.argv,
              'configuration': {k: str(v) if isinstance(v, Path) else v for k, v in vars(a).items()},
              'interface_updates': 0, 'core_weight_updates': 0, 'budget_seconds': 600,
              'parents': {'IR3_summary': '093ab8ad77a7c5acb7169c4b1f4344fdf7699f22465c61c2407f9029b12d8fe6',
                          '027R3_summary': old.R3HASH, '028_summary': SUMMARY_SHA,
                          '028_interface': CHECKPOINT_SHA, '021R1_source': COMPOSER_SHA},
              'promotion': {'approved': False}, 'gates': {'retention': None, 'independent_exam': None,
                                                           'live_acquisition': None}}
    protected = {}
    start = time.monotonic()
    try:
        protected = {p.relative_to(ROOT).as_posix(): digest(p) for p in protected_paths(a.run)}
        old.b.write(a.run / 'protected_before.json', {'schema': 1, 'sha256': protected})
        report['snapshot_seconds'] = round(time.monotonic() - start, 2)
        deadline = time.monotonic() + 600
        if a.device == 'cuda':
            total = torch.cuda.get_device_properties(0).total_memory
            torch.cuda.set_per_process_memory_fraction(min(1.0, 2 * 1024**3 / total), 0)
        x, historical, args = load(a, report)
        frozen = {**x.models, 'investigator': x.inv, 'premise': x.ver, 'evidence': x.ev,
                  'academy': args[4].model, 'interface': args[2]}
        hashes = {k: b.tensor_hash(m) for k, m in frozen.items()}
        if a.retention or a.exam:
            import nexus028r1_validation as validation
        if a.retention:
            report['retention'] = validation.retention(x, a, historical)
            report['gates']['retention'] = report['retention']['passed']
        if a.exam:
            report['exam'] = validation.exam(a.exam, lambda: Session(*args), a.run, deadline)
            report['gates']['independent_exam'] = report['exam']['passed']
            if not report['exam']['complete']:
                report['status'] = 'BUDGET_EXHAUSTED'
            elif report['gates']['independent_exam']:
                report['status'] = 'EXAM_TARGET_MET'
            else:
                report['status'] = 'EXAM_PARTIAL_OR_FAIL'
        else:
            session = Session(*args, ask=input)
            try:
                console(session, deadline)
            finally:
                session.save(a.run)
                report['source_acquisition'] = session.source_report
            report['status'] = 'SESSION_COMPLETE'
        report['gates']['frozen_weights'] = hashes == {k: b.tensor_hash(m) for k, m in frozen.items()}
    except KeyboardInterrupt:
        report['status'] = 'INTERRUPTED'
    except Exception as exc:
        report.update(status='ERROR', error=str(exc), traceback=traceback.format_exc())
    finally:
        changed = []
        for path, sha in protected.items():
            try:
                if digest(Path(path)) != sha:
                    changed.append(path)
            except OSError as exc:
                changed.append(path)
                report.setdefault('integrity_read_errors', {})[path] = str(exc)
        report['gates']['protected_integrity'] = (not changed) if protected else None
        report['integrity_failures'] = changed
        report['seconds'] = round(time.monotonic() - start, 2)
        if a.device == 'cuda' and torch.cuda.is_initialized():
            report['cuda_peak_allocated_bytes'] = torch.cuda.max_memory_allocated()
        if changed or report['gates'].get('frozen_weights') is False:
            report['status'] = 'INTEGRITY_FAILURE'
        b.write(a.run / 'summary.json', report)
        print(report['status'], a.run / 'summary.json', flush=True)
    return int(report['status'] not in ('SESSION_COMPLETE', 'EXAM_TARGET_MET')
               or any(value is False for value in report['gates'].values()))


if __name__ == '__main__':
    raise SystemExit(main())
