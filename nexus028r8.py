"""NEXUS-028R8: Frozen-core bilingual neural transducer with char n-gram morphology.

Reuses the validated post-math TRIL-Nexus core (015IR3 + 021R1 + 027R3 + Academy A1)
with zero modifications to core weights or previous artifacts.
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

import torch

import nexus028 as old
import nexus028r1 as parent
import nexus028r1_validation as legacy_validation
import nexus028r3 as previous
import nexus028r3_contract as contract
import nexus028r4_diagnostic as diagnostic
import nexus028r5 as typed
import nexus028r6_frontier as prior
import nexus028r7 as r7
import nexus028r8_curriculum as curriculum
import nexus028r8_model as r8_model


NAME = 'NEXUS-028R8-BILINGUAL-TRANSDUCER'
SOURCES = ('nexus028r8.py', 'nexus028r8_model.py', 'nexus028r8_curriculum.py')
INDEPENDENT_EXAM = Path('nexus028r8_independent_exam.json')


class Session(typed.Session):
    """Advisory bilingual neural session backed by frozen TRIL-Nexus core."""

    def __init__(self, x, a, model, vocab, semantic, parent_dir, evidence_report, beam_size=4):
        super().__init__(x, a, model, vocab, semantic, parent_dir, evidence_report)
        self.beam_size = beam_size

    def propose(self, text):
        decoded = None
        try:
            row = old.row('@forward', text, [], 'interactive')
            source = row['source']
            ac, _ = old.academy_features(self.semantic, [row], self.x.device)
            decoded = r8_model.beam_decode(
                self.model, self.vocab, source, ac, self.x.device,
                constrained_forward=True, beam_size=self.beam_size
            )
            if decoded['tokens'] == ['@reject', '@end'] and decoded['terminated']:
                return {'plan': None, 'sequence': decoded, 'reason': 'learned_abstention'}
            if not decoded['terminated']:
                return {'plan': None, 'sequence': decoded, 'reason': decoded.get('reason')}
            plan = contract.parse(decoded, self.x)
            if plan['kind'] == 'class' and len(set(plan['queries'])) != len(plan['queries']):
                raise ValueError('The proposal repeats a class query.')
            if plan['kind'] == 'research' and not re.fullmatch(r'[A-Za-z]+(?:[ -][A-Za-z]+){0,5}', plan['term']):
                raise ValueError('The proposed search term has an unsupported form.')
            return {'plan': plan, 'sequence': decoded, 'reason': None}
        except (ValueError, RuntimeError, IndexError) as exc:
            return {'plan': None, 'sequence': decoded, 'error': str(exc)}

    def render(self, native):
        if native.get('kind') not in ('quantity', 'math', 'road', 'class') or native['status'] != 'ANSWER':
            return None
        try:
            source = ['@reverse', *contract.reverse_source(native)]
            ac = torch.zeros(1, 96, dtype=torch.float32, device=self.x.device)
            decoded = r8_model.beam_decode(
                self.model, self.vocab, source, ac, self.x.device,
                constrained_forward=False, beam_size=3
            )
            text = contract.checked_english(decoded, native)
            return {**decoded, 'text': text, 'copy_conserved': text is not None}
        except (ValueError, RuntimeError, IndexError) as exc:
            return {'text': None, 'copy_conserved': False, 'error': str(exc)}


def load_saved(path, device):
    """Load and verify a previously frozen NEXUS-028R8 translator.pt checkpoint."""
    summary_path = path.with_name('summary.json')
    prev_report = old.ir.c.read(summary_path)
    old.b.require(
        path.name == 'translator.pt'
        and prev_report['stage'] == NAME
        and prev_report['gates'].get('frozen_weights') is True
        and old.b.sha(path) == prev_report['checkpoint_sha256'],
        'R8 checkpoint identity mismatch'
    )
    state = torch.load(path, map_location='cpu', weights_only=True)
    vocab = old.Vocab([], [])
    vocab.itos = state['vocab']
    vocab.stoi = {tok: i for i, tok in enumerate(vocab.itos)}
    vocab.n = len(vocab.itos)
    model = r8_model.TransducerR8(
        vocab.n,
        dim=state['dim'],
        nhead=state.get('nhead', 6),
        num_layers=state.get('num_layers', 3),
        ff_dim=state.get('ff_dim', 512),
    )
    model.load_state_dict(state['model'], strict=True)
    return model.to(device).eval().requires_grad_(False), vocab


def guard_no_leakage(exam_path, train_rows, dev_rows, extra_paths=()):
    """Verify zero prompt overlap between an exam and train/dev (plus any other exams)."""
    exam_prompts = r7.exam_prompts(exam_path)
    seen = set()
    for row in train_rows + dev_rows:
        if row['mode'] == '@forward':
            seen.add(tuple(tok.casefold() for tok in row['source'][1:]))
    for extra in extra_paths:
        if extra and extra.exists() and extra.resolve() != exam_path.resolve():
            seen |= r7.exam_prompts(extra)
    overlap = exam_prompts & seen
    old.b.require(not overlap, f'Prompt leakage detected ({len(overlap)} overlapping prompts) for {exam_path.name}.')


def run_exam_suite(exam_path, out_dir, factory):
    """Execute an exam JSON file and return both strict and semantic scorecards."""
    out_dir.mkdir(exist_ok=False)
    strict = previous.exam(exam_path, factory, out_dir, time.monotonic() + 600)
    semantic = r7.scoring(out_dir / 'exam.jsonl', exam_path)
    return {'strict': strict, 'semantic': semantic}


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--train', action='store_true')
    action.add_argument('--candidate', type=Path, help='Previously saved R8 translator.pt')
    parser.add_argument('--regression-exam', action='store_true', help='Run fixed 028R4 regression exam (15 cases)')
    parser.add_argument('--independent-exam', action='store_true', help='Run independent unseen R8 exam (24 cases)')
    parser.add_argument('--exam-file', type=Path, help='Run a custom independent exam JSON')
    parser.add_argument('--retention', action='store_true', help='Run archived integrated native retention')
    parser.add_argument('--interactive', action='store_true')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--dim', type=int, default=192)
    parser.add_argument('--updates', type=int, default=3600)
    parser.add_argument('--batch', type=int, default=24)
    parser.add_argument('--lr', type=float, default=1e-3)
    parser.add_argument('--eval-every', type=int, default=300)
    parser.add_argument('--train-seconds', type=int, default=900)
    parser.add_argument('--beam', type=int, default=4)
    a = parser.parse_args()
    if not 1 <= a.updates <= 6000 or not 4 <= a.batch <= 32 or not 60 <= a.train_seconds <= 1800:
        parser.error('Bounds: updates 1-6000, batch 4-32, train-seconds 60-1800.')
    a.candidate = a.candidate.resolve() if a.candidate else None
    a.exam_file = a.exam_file.resolve() if a.exam_file else None
    return a


def main():
    a = options()
    os.chdir(parent.ROOT)
    a.previous, a.checkpoints, a.parent = old.b.IR2, Path('runs'), old.R3RUN
    a.threads, a.eval_batch, a.history_cases = 4, 12, 8
    a.steps, a.seconds_per_item, a.r2_report = 4_000_000, 15.0, None
    a.term_budget, a.docs_per_provider, a.study_budget = 9, 1, 16
    a.offline, a.network_budget, a.no_formal = True, 12, False
    a.run = Path('runs') / NAME / str(time.time_ns())
    a.run.mkdir(parents=True, exist_ok=False)

    report = {
        'stage': NAME,
        'status': 'BLOCKED',
        'run_id': a.run.name,
        'argv': sys.argv,
        'configuration': {k: str(v) if isinstance(v, Path) else v for k, v in vars(a).items()},
        'source_sha256': {f: old.b.sha(Path(f)) for f in SOURCES},
        'core_weight_updates': 0,
        'promotion': {'approved': False},
        'gates': {
            'retention': None,
            'independent_exam_forward_90': None,
            'independent_exam_reverse_90': None,
            'independent_exam_all_groups_90': None,
            'frozen_weights': None,
        },
    }

    start = time.monotonic()
    print('Loading frozen TRIL-Nexus core (015IR3 + 021R1 + 027R3 + Academy A1)...', flush=True)
    try:
        if a.device == 'cuda':
            total = torch.cuda.get_device_properties(0).total_memory
            torch.cuda.set_per_process_memory_fraction(min(1.0, 4 * 1024**3 / total), 0)

        with (a.run / 'diagnostics.log').open('x', encoding='utf-8') as log:
            with redirect_stdout(log):
                x, historical, (_, _, original, _, semantic, parent_dir, evidence_report) = parent.load(a, report)
            report['load_seconds'] = round(time.monotonic() - start, 2)
            report['parents'] = {
                'IR2_summary_sha256': old.b.sha(old.b.IR2 / 'summary.json'),
                'IR3_summary_sha256': old.b.sha(old.b.IR3 / 'summary.json'),
                '027R3_summary_sha256': old.R3HASH,
                '021R1_source_sha256': parent.COMPOSER_SHA,
            }
            frozen = {
                **x.models,
                'investigator': x.inv,
                'premise': x.ver,
                'evidence': x.ev,
                'academy': semantic.model,
                '028_interface': original,
            }
            before = {name: old.b.tensor_hash(m) for name, m in frozen.items()}
            report['native_tensor_sha256_before'] = before

            train_rows, dev_rows = [], []
            if a.train:
                print('Building disjoint R8 bilingual curriculum...', flush=True)
                with redirect_stdout(log):
                    vocab, train_rows, dev_rows = curriculum.build_datasets(x, a, parent_dir)
                # Guard against leakage into regression and independent exams BEFORE training!
                guard_no_leakage(diagnostic.EXAM, train_rows, dev_rows)
                if INDEPENDENT_EXAM.exists():
                    guard_no_leakage(INDEPENDENT_EXAM, train_rows, dev_rows, extra_paths=(diagnostic.EXAM,))
                old.b.write(a.run / 'curriculum_train.json', train_rows)
                old.b.write(a.run / 'curriculum_dev.json', dev_rows)
                print(f'Training TransducerR8: train={len(train_rows)} dev={len(dev_rows)} vocab={vocab.n}', flush=True)
                model = curriculum.train_model(a, vocab, semantic, train_rows, dev_rows, x.device, report)
                ckpt = a.run / 'translator.pt'
                with ckpt.open('xb') as f:
                    torch.save({
                        'model': model.state_dict(),
                        'vocab': vocab.itos,
                        'dim': model.dim,
                        'nhead': model.nhead,
                        'num_layers': model.num_layers,
                        'ff_dim': model.ff_dim,
                        'parents': report['parents'],
                    }, f)
                report['checkpoint_sha256'] = old.b.sha(ckpt)
                report['status'] = 'TRAINED_UNPROMOTED'
            else:
                model, vocab = load_saved(a.candidate, x.device)
                report['candidate_sha256'] = old.b.sha(a.candidate)
                train_rows = old.ir.c.read(a.candidate.parent / 'curriculum_train.json')
                dev_rows = old.ir.c.read(a.candidate.parent / 'curriculum_dev.json')
                report['status'] = 'CANDIDATE_LOADED'

            translator_before = old.b.tensor_hash(model)

            def open_session():
                x.select.cache.clear()
                return Session(x, a, model, vocab, semantic, parent_dir, evidence_report, beam_size=a.beam)

            if a.retention:
                print('Running archived integrated native retention...', flush=True)
                with redirect_stdout(log):
                    report['retention'] = legacy_validation.retention(x, a, historical)
                report['gates']['retention'] = bool(report['retention']['passed'])
                print(f"Retention passed: {report['gates']['retention']}", flush=True)

            if a.regression_exam:
                print('Running fixed 028R4 regression exam (15 cases)...', flush=True)
                with redirect_stdout(log):
                    reg = run_exam_suite(diagnostic.EXAM, a.run / 'regression_exam', open_session)
                report['regression_exam'] = reg
                sem = reg['semantic']
                print('Regression exam:', json.dumps({k: sem[k] for k in ('forward', 'reverse', 'typed_reverse', 'native')}), flush=True)

            indep_path = a.exam_file or (INDEPENDENT_EXAM if a.independent_exam else None)
            if indep_path is not None:
                guard_no_leakage(indep_path, train_rows, dev_rows, extra_paths=(diagnostic.EXAM,))
                print(f'Running independent unseen exam ({indep_path.name})...', flush=True)
                with redirect_stdout(log):
                    indep = run_exam_suite(indep_path, a.run / 'independent_exam', open_session)
                report['independent_exam'] = indep
                sem = indep['semantic']
                fwd, rev = sem['forward'], sem['reverse']
                fwd_90 = bool(fwd['total'] and 10 * fwd['correct'] >= 9 * fwd['total'])
                rev_90 = bool(rev['total'] and 10 * rev['correct'] >= 9 * rev['total'])
                grp_90 = bool(all(
                    g in sem['groups'] and sem['groups'][g]['total'] > 0
                    and 10 * sem['groups'][g]['correct'] >= 9 * sem['groups'][g]['total']
                    for g in previous.GROUPS
                ))
                report['gates']['independent_exam_forward_90'] = fwd_90
                report['gates']['independent_exam_reverse_90'] = rev_90
                report['gates']['independent_exam_all_groups_90'] = grp_90
                report['status'] = 'EXAM_RECORDED'
                print('Independent exam:', json.dumps({
                    'forward': fwd, 'reverse': rev, 'typed_reverse': sem['typed_reverse'],
                    'native': sem['native'], 'groups': sem['groups'],
                }), flush=True)

            if a.interactive:
                session = open_session()
                try:
                    previous.console(session, log, time.monotonic() + 600)
                finally:
                    session.save(a.run)

            after = {name: old.b.tensor_hash(m) for name, m in frozen.items()}
            report['native_tensor_sha256_after'] = after
            report['gates']['frozen_weights'] = (before == after and translator_before == old.b.tensor_hash(model))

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

    return int(report['status'] not in ('TRAINED_UNPROMOTED', 'CANDIDATE_LOADED', 'EXAM_RECORDED')
               or report['gates']['frozen_weights'] is False)


if __name__ == '__main__':
    raise SystemExit(main())
