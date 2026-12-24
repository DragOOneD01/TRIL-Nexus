"""Train and compare a frozen-core bidirectional Frontier translator."""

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
import nexus028r3_contract as contract
import nexus028r4_diagnostic as diagnostic
import nexus028r5 as typed
import nexus028r6_frontier as prior
import nexus028r7_curriculum as curriculum
import nexus028r7_language as language


NAME = 'NEXUS-028R7-BIDIRECTIONAL-FRONTIER'
SOURCES = ('nexus028r7.py', 'nexus028r7_language.py', 'nexus028r7_curriculum.py')


class Session(typed.Session):
    def __init__(self, *args, frontier_enabled):
        super().__init__(*args)
        self.router = language.StepRouter(self.x, self.a) if frontier_enabled else None

    def propose(self, text):
        decoded = None
        try:
            decoded = language.decode(self, old.row('@forward', text, [], 'interactive')['source'])
            if decoded['tokens'] == ['@reject', '@end'] and decoded['terminated']:
                return {'plan': None, 'sequence': decoded, 'reason': 'learned_abstention'}
            return {'plan': prior.parse_candidate(decoded['tokens'], self) if decoded['terminated'] else None,
                    'sequence': decoded, 'reason': decoded.get('reason')}
        except (ValueError, RuntimeError, IndexError) as exc:
            return {'plan': None, 'sequence': decoded, 'error': str(exc)}

    def render(self, native):
        if native.get('kind') not in ('quantity', 'math', 'road', 'class') or native['status'] != 'ANSWER':
            return None
        try:
            source = ['@reverse', *contract.reverse_source(native)]
            decoded = language.decode(self, source, native=native)
            text = language.checked_english(decoded, native)
            return {**decoded, 'text': text, 'copy_conserved': text is not None}
        except (ValueError, RuntimeError, IndexError) as exc:
            return {'text': None, 'copy_conserved': False, 'error': str(exc)}


def scoring(path, exam_path):
    """Score plans and the binding to the real native result separately."""
    forward_total = forward_correct = reverse_total = reverse_correct = 0
    native_total = native_correct = 0
    forward_calls = reverse_calls = typed_reverse_total = typed_reverse_correct = 0
    cases = {case['id']: case for case in json.loads(exam_path.read_text(encoding='utf-8-sig'))}
    groups = {case['group']: {'total': 0, 'correct': 0} for case in cases.values()}
    for case in cases.values():
        groups[case['group']]['total'] += 1
    rows = {}
    with path.open(encoding='utf-8') as file:
        for case in map(json.loads, file):
            case_checks = []
            for idx, turn in enumerate(case['turns']):
                actual, expected = turn['actual'], turn['expected']
                out = {}
                if isinstance(expected.get('plan'), dict):
                    forward_total += 1
                    same_plan = prior.canonical(actual.get('plan')) == prior.canonical(expected['plan'])
                    forward_correct += same_plan
                    out['plan_correct'] = same_plan
                if 'native' in expected:
                    native_total += 1
                    good_native = legacy_validation.compare(actual.get('native'), expected['native'])
                    native_correct += good_native
                    out['native_correct'] = good_native
                if 'realization' in expected:
                    reverse_total += 1
                    # The grammar validates the generated sentence against the
                    # native record. Requiring the independent expected record
                    # here prevents a fluent paraphrase of a wrong answer passing.
                    realised = bool(out.get('native_correct') and (actual.get('realization') or {}).get('text'))
                    reverse_correct += realised
                    out['reverse_correct'] = realised
                    if turn['request'].get('evidence') is not None:
                        typed_reverse_total += 1
                        typed_reverse_correct += realised
                sequence = (actual.get('proposal') or {}).get('sequence') or {}
                render = actual.get('realization') or {}
                forward_calls += sum(step['controller_calls'] for step in sequence.get('frontier', []))
                reverse_calls += sum(step['controller_calls'] for step in render.get('frontier', []))
                if out:
                    rows[f'{case["id"]}/{idx + 1}'] = out
                auxiliary = {key: value for key, value in expected.items() if key not in ('plan', 'native', 'realization')}
                case_checks.append(all(out.values()) and legacy_validation.compare(actual, auxiliary))
            if len(case_checks) == len(cases[case['id']]['turns']) and all(case_checks):
                groups[cases[case['id']]['group']]['correct'] += 1
    return {'forward': {'correct': forward_correct, 'total': forward_total, 'controller_calls': forward_calls},
            'reverse': {'correct': reverse_correct, 'total': reverse_total, 'controller_calls': reverse_calls},
            'typed_reverse': {'correct': typed_reverse_correct, 'total': typed_reverse_total},
            'native': {'correct': native_correct, 'total': native_total}, 'groups': groups, 'turns': rows}


def compare_arms(path, folder, factory, report):
    output = {}
    report['comparison'] = output
    for mode, enabled in (('frontier_on', True), ('frontier_off', False)):
        arm = folder / mode
        arm.mkdir(exist_ok=False)
        exam = previous.exam(path, lambda: factory(enabled), arm, time.monotonic() + 600)
        output[mode] = {'exam': exam, 'semantic': scoring(arm / 'exam.jsonl', path)}
    left = output['frontier_on']['semantic']['turns']
    right = output['frontier_off']['semantic']['turns']
    for field in ('plan_correct', 'reverse_correct', 'native_correct'):
        comparable = [key for key in left.keys() & right.keys() if field in left[key] and field in right[key]]
        output[field] = {'paired_turns': len(comparable),
                         'only_frontier_on': sum(left[key][field] and not right[key][field] for key in comparable),
                         'only_frontier_off': sum(right[key][field] and not left[key][field] for key in comparable)}
    return output


def load_saved(path, donor, donor_vocab, device):
    previous_report = old.ir.c.read(path.with_name('summary.json'))
    old.b.require(path.name == 'translator.pt' and previous_report['stage'] == NAME
                  and previous_report['gates']['frozen_weights'] is True
                  and old.b.sha(path) == previous_report['checkpoint_sha256'], 'R7 checkpoint identity mismatch')
    for filename in SOURCES:
        old.b.require(old.b.sha(parent.ROOT / filename) == previous_report['source_sha256'][filename],
                      f'R7 source identity mismatch: {filename}')
    state = torch.load(path, map_location='cpu', weights_only=True)
    vocab = old.Vocab([], [])
    vocab.itos = state['vocab']
    old.b.require(state['parent'] == old.b.sha(donor) and vocab.itos[:donor_vocab.n] == donor_vocab.itos
                  and len(set(vocab.itos)) == len(vocab.itos), 'R7 vocabulary or translator donor mismatch')
    vocab.stoi = {word: i for i, word in enumerate(vocab.itos)}
    vocab.n = len(vocab.itos)
    model = old.Transducer(vocab.n, dim=state['dim'])
    model.load_state_dict(state['model'], strict=True)
    return model.to(device).eval().requires_grad_(False), vocab


def exam_prompts(path):
    cases = json.loads(path.read_text(encoding='utf-8-sig'))
    prompts = set()
    for case in cases:
        for turn in case['turns']:
            request = turn['request']
            raw = request.get('text')
            text = raw.strip() if isinstance(raw, str) else ''
            if text and request.get('evidence') is None and not text.startswith('value:') and not text.isdecimal():
                prompts.add(tuple(token.casefold() for token in old.tokens(text)))
    return prompts


def guard_independent(path, curriculum_folder):
    prompts = exam_prompts(path)
    seen = exam_prompts(diagnostic.EXAM)
    for name in ('curriculum_train.json', 'curriculum_dev.json'):
        for row in old.ir.c.read(curriculum_folder / name):
            if row['mode'] == '@forward':
                seen.add(tuple(token.casefold() for token in row['original_source'][1:]))
    old.b.require(not (prompts & seen), 'Independent exam repeats a training, development or fixed regression prompt.')


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--train', action='store_true')
    action.add_argument('--candidate', type=Path, help='Previously saved R7 translator.pt')
    exam = parser.add_mutually_exclusive_group()
    exam.add_argument('--exam', action='store_true', help='Repeat the fixed R4 regression probes on both arms')
    exam.add_argument('--exam-file', type=Path, help='Run an owner-supplied independent exam on both arms')
    parser.add_argument('--interactive', action='store_true')
    parser.add_argument('--retention', action='store_true')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--updates', type=int, default=600)
    parser.add_argument('--train-seconds', type=int, default=1200)
    parser.add_argument('--batch', type=int, default=8)
    a = parser.parse_args()
    if not 1 <= a.updates <= 800 or not 4 <= a.batch <= 12 or not 60 <= a.train_seconds <= 1200:
        parser.error('Bounds are 1–800 updates, batch 4–12, and 60–1200 training seconds.')
    a.candidate = a.candidate.resolve() if a.candidate else None
    a.exam_file = a.exam_file.resolve() if a.exam_file else None
    return a


def main():
    a = options()
    os.chdir(parent.ROOT)
    exam_file = a.exam_file or (diagnostic.EXAM if a.exam else None)
    a.previous, a.checkpoints, a.parent = old.b.IR2, Path('runs'), old.R3RUN
    a.threads, a.eval_batch, a.history_cases = 4, 12, 8
    a.steps, a.seconds_per_item, a.r2_report = 4_000_000, 15.0, None
    a.term_budget, a.docs_per_provider, a.study_budget = 9, 1, 16
    a.offline, a.network_budget, a.no_formal = True, 12, False
    a.run = Path('runs') / NAME / str(time.time_ns())
    a.run.mkdir(parents=True, exist_ok=False)
    report = {'stage': NAME, 'status': 'BLOCKED', 'run_id': a.run.name, 'argv': sys.argv,
              'configuration': {key: str(value) if isinstance(value, Path) else value for key, value in vars(a).items()},
              'source_sha256': {filename: old.b.sha(Path(filename)) for filename in SOURCES},
              'core_weight_updates': 0, 'promotion': {'approved': False},
              'integrity_scope': 'pinned runtime inputs and frozen tensors',
              'gates': {'retention': None, 'independent_exam': None}}
    start = time.monotonic()
    print('Loading the frozen TRIL-Nexus core and translator lineage.', flush=True)
    try:
        if a.device == 'cuda':
            total = torch.cuda.get_device_properties(0).total_memory
            torch.cuda.set_per_process_memory_fraction(min(1.0, 2 * 1024**3 / total), 0)
        with (a.run / 'diagnostics.log').open('x', encoding='utf-8') as log:
            with redirect_stdout(log):
                x, historical, (_, _, original, original_vocab, semantic, parent_dir, evidence_report) = parent.load(a, report)
                donor, donor_vocab = previous.load_candidate(diagnostic.CANDIDATE, original, original_vocab, x.device)
            report['load_seconds'] = round(time.monotonic() - start, 2)
            report['parents'] = {'IR3_summary_sha256': old.b.sha(old.b.IR3 / 'summary.json'),
                                 '027R3_summary_sha256': old.R3HASH, '028_interface_sha256': parent.CHECKPOINT_SHA,
                                 '028R3_donor_sha256': old.b.sha(diagnostic.CANDIDATE),
                                 '021R1_source_sha256': parent.COMPOSER_SHA}
            frozen = {**x.models, 'investigator': x.inv, 'premise': x.ver, 'evidence': x.ev,
                      'academy': semantic.model, '028_interface': original, '028R3_donor': donor}
            before = {name: old.b.tensor_hash(model) for name, model in frozen.items()}
            report['native_tensor_sha256_before'] = before
            if a.train:
                vocab, train, dev = curriculum.rows(x, a, donor_vocab, parent_dir)
                old.b.write(a.run / 'curriculum_train.json', train)
                old.b.write(a.run / 'curriculum_dev.json', dev)
                model = curriculum.optimize(a, donor, vocab, semantic, train, dev, report)
                checkpoint = a.run / 'translator.pt'
                with checkpoint.open('xb') as file:
                    torch.save({'model': model.state_dict(), 'vocab': vocab.itos, 'dim': model.dim,
                                'parent': report['parents']['028R3_donor_sha256']}, file)
                report['checkpoint_sha256'] = old.b.sha(checkpoint)
                report['status'] = 'TRAINED_UNPROMOTED'
                curriculum_folder = a.run
            else:
                model, vocab = load_saved(a.candidate, diagnostic.CANDIDATE, donor_vocab, x.device)
                report['candidate_sha256'] = old.b.sha(a.candidate)
                report['status'] = 'CANDIDATE_LOADED'
                curriculum_folder = a.candidate.parent

            def open_session(enabled):
                x.select.cache.clear()
                return Session(x, a, model, vocab, semantic, parent_dir, evidence_report, frontier_enabled=enabled)

            translator_before = old.b.tensor_hash(model)
            if a.retention or a.exam_file:
                print('Replaying archived integrated retention.', flush=True)
                with redirect_stdout(log):
                    report['retention'] = legacy_validation.retention(x, a, historical)
                report['gates']['retention'] = report['retention']['passed']
            if exam_file:
                if a.exam_file:
                    guard_independent(exam_file, curriculum_folder)
                print('Comparing Frontier on/off with identical translator weights.', flush=True)
                with redirect_stdout(log):
                    comparison = compare_arms(exam_file, a.run, open_session, report)
                semantic_on = comparison['frontier_on']['semantic']
                report['status'] = 'COMPARISON_RECORDED'
                if a.exam_file:
                    forward, reverse = semantic_on['forward'], semantic_on['reverse']
                    report['gates']['independent_exam'] = bool(
                        comparison['frontier_on']['exam']['complete'] and comparison['frontier_off']['exam']['complete']
                        and forward['total'] and reverse['total'] and 10 * forward['correct'] >= 9 * forward['total']
                        and 10 * reverse['correct'] >= 9 * reverse['total']
                        and all(group in semantic_on['groups'] and
                                10 * semantic_on['groups'][group]['correct'] >= 9 * semantic_on['groups'][group]['total']
                                for group in previous.GROUPS))
                for mode in ('frontier_on', 'frontier_off'):
                    result = comparison[mode]['semantic']
                    print(mode, json.dumps({key: result[key] for key in ('forward', 'reverse', 'typed_reverse', 'native')}), flush=True)
            if a.interactive:
                session = open_session(True)
                try:
                    previous.console(session, log, time.monotonic() + 600)
                finally:
                    session.save(a.run)
            after = {name: old.b.tensor_hash(model) for name, model in frozen.items()}
            report['native_tensor_sha256_after'] = after
            report['gates']['frozen_weights'] = before == after and translator_before == old.b.tensor_hash(model)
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
    return int(report['status'] not in ('TRAINED_UNPROMOTED', 'CANDIDATE_LOADED', 'COMPARISON_RECORDED')
               or any(value is False for value in report['gates'].values()))


if __name__ == '__main__':
    raise SystemExit(main())
