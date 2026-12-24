"""NEXUS-028R11: Frozen-core bilingual Conv-Transformer with R6 Latent Soft Feedback & Academy Lessons.

Combines the two verified TRIL methodologies (TRAINING_METHODOLOGY_v2.md):
1. Genuine R6 Latent Soft Feedback inside the decoder (Pass 1 soft expected embedding ->
   corrupt_prob=0.25 -> Pass 2 refinement re-attending to encoder memory), with R6 stress test.
2. Sequential Academy lesson-by-lesson mastery with per-lesson floors, early mastery exit,
   and immediate rollback + LR halving on regression.
3. Frozen post-math core (015IR3 + 021R1 + 027R3 + Academy A1), 0 core weight updates.
"""

import argparse
from contextlib import redirect_stdout
import json
import os
from pathlib import Path
import random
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
import nexus028r8 as r8
import nexus028r11_curriculum as curriculum
import nexus028r11_model as r11_model


NAME = 'NEXUS-028R11-LATENT-SOFT-ACADEMY'
SOURCES = ('nexus028r11.py', 'nexus028r11_model.py', 'nexus028r11_curriculum.py')
INDEPENDENT_EXAM = Path('nexus028r8_independent_exam.json')


class Session(typed.Session):
    """Advisory bilingual session using R6 Latent Soft Feedback (Pass 1 -> Pass 2)."""

    def __init__(self, x, a, model, vocab, semantic, parent_dir, evidence_report,
                 beam_size=4, use_coarse=False):
        super().__init__(x, a, model, vocab, semantic, parent_dir, evidence_report)
        self.beam_size = beam_size
        self.use_coarse = use_coarse

    def propose(self, text):
        decoded = None
        try:
            row = old.row('@forward', text, [], 'interactive')
            source = row['source']
            ac, _ = old.academy_features(self.semantic, [row], self.x.device)
            decoded = r11_model.beam_decode_r11(
                self.model, self.vocab, source, ac, self.x.device,
                constrained_forward=True, beam_size=self.beam_size,
                use_coarse=self.use_coarse,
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
            decoded = r11_model.beam_decode_r11(
                self.model, self.vocab, source, ac, self.x.device,
                constrained_forward=False, beam_size=3, use_coarse=self.use_coarse,
            )
            text = contract.checked_english(decoded, native)
            return {**decoded, 'text': text, 'copy_conserved': text is not None}
        except (ValueError, RuntimeError, IndexError) as exc:
            return {'text': None, 'copy_conserved': False, 'error': str(exc)}


@torch.no_grad()
def latent_corrupt_stress(model, vocab, semantic, dev_rows, device):
    """R6-style stress test: compare clean Pass-2 vs corrupt_prob=1.0 Pass-2 on held-out dev."""
    fwd_dev = [r for r in dev_rows if r['mode'] == '@forward' and r['target'] and r['target'][0] in ('@quantity', '@class')]
    rng = random.Random(curriculum.SEED + 777)
    sample = rng.sample(fwd_dev, min(64, len(fwd_dev)))
    if not sample:
        return {'total': 0, 'clean': 0, 'stress_corrupt_100': 0, 'retention_under_stress': 0.0}
    ac, _ = old.academy_features(semantic, sample, device)
    clean_ok = stress_ok = 0
    for idx, row in enumerate(sample):
        d_clean = r11_model.beam_decode_r11(
            model, vocab, row['source'], ac[idx:idx + 1], device,
            constrained_forward=True, beam_size=4, corrupt_prob=0.0
        )
        d_stress = r11_model.beam_decode_r11(
            model, vocab, row['source'], ac[idx:idx + 1], device,
            constrained_forward=True, beam_size=4, corrupt_prob=1.0
        )
        clean_ok += int(old.seq_correct(d_clean, row))
        stress_ok += int(old.seq_correct(d_stress, row))
    return {
        'total': len(sample),
        'clean': clean_ok,
        'stress_corrupt_100': stress_ok,
        'clean_rate': round(clean_ok / len(sample), 4),
        'stress_rate': round(stress_ok / len(sample), 4),
    }


def load_saved(path, device):
    """Load and verify a previously frozen NEXUS-028R11 translator.pt checkpoint."""
    summary_path = path.with_name('summary.json')
    prev_report = old.ir.c.read(summary_path)
    old.b.require(
        path.name == 'translator.pt'
        and prev_report['stage'] == NAME
        and prev_report['gates'].get('frozen_weights') is True
        and old.b.sha(path) == prev_report['checkpoint_sha256'],
        'R11 checkpoint identity mismatch'
    )
    state = torch.load(path, map_location='cpu', weights_only=True)
    vocab = old.Vocab([], [])
    vocab.itos = state['vocab']
    vocab.stoi = {tok: i for i, tok in enumerate(vocab.itos)}
    vocab.n = len(vocab.itos)
    model = r11_model.TransducerR11(
        vocab.n,
        dim=state['dim'],
        nhead=state.get('nhead', 4),
        num_layers=state.get('num_layers', 2),
        ff_dim=state.get('ff_dim', state['dim'] * 3),
        dropout=state.get('dropout', 0.20),
    )
    model.load_state_dict(state['model'], strict=True)
    return model.to(device).eval().requires_grad_(False), vocab


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--train', action='store_true')
    action.add_argument('--candidate', type=Path, help='Previously saved R11 translator.pt')
    parser.add_argument('--regression-exam', action='store_true', help='Run fixed 028R4 regression exam (15 cases)')
    parser.add_argument('--independent-exam', action='store_true', help='Run independent unseen exam (24 cases)')
    parser.add_argument('--exam-file', type=Path, help='Run a custom independent exam JSON')
    parser.add_argument('--retention', action='store_true', help='Run archived integrated native retention')
    parser.add_argument('--interactive', action='store_true')
    parser.add_argument('--online', action='store_true', help='Allow live multi-provider @research acquisition in interactive mode')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--dim', type=int, default=128)
    parser.add_argument('--dropout', type=float, default=0.20)
    parser.add_argument('--word-dropout', type=float, default=0.15)
    parser.add_argument('--batch', type=int, default=24)
    parser.add_argument('--lr', type=float, default=7e-4)
    parser.add_argument('--eval-every', type=int, default=150)
    parser.add_argument('--train-seconds', type=int, default=900)
    parser.add_argument('--beam', type=int, default=4)
    a = parser.parse_args()
    if not 4 <= a.batch <= 32 or not 60 <= a.train_seconds <= 1800:
        parser.error('Bounds: batch 4-32, train-seconds 60-1800.')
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
    a.offline, a.network_budget, a.no_formal = (not a.online), 12, False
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
            'latent_stress_recovery_80': None,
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
                print('Building disjoint R11 Academy curriculum...', flush=True)
                with redirect_stdout(log):
                    vocab, train_rows, dev_rows = curriculum.build_datasets(x, a, parent_dir)
                r8.guard_no_leakage(diagnostic.EXAM, train_rows, dev_rows)
                if INDEPENDENT_EXAM.exists():
                    r8.guard_no_leakage(INDEPENDENT_EXAM, train_rows, dev_rows, extra_paths=(diagnostic.EXAM,))
                old.b.write(a.run / 'curriculum_train.json', train_rows)
                old.b.write(a.run / 'curriculum_dev.json', dev_rows)
                print(f'Training TransducerR11 (Academy + R6 Soft Feedback): train={len(train_rows)} dev={len(dev_rows)} vocab={vocab.n}', flush=True)
                model = curriculum.train_academy_soft(a, vocab, semantic, train_rows, dev_rows, x.device, report)
                ckpt = a.run / 'translator.pt'
                with ckpt.open('xb') as f:
                    torch.save({
                        'model': model.state_dict(),
                        'vocab': vocab.itos,
                        'dim': model.dim,
                        'nhead': model.nhead,
                        'num_layers': model.num_layers,
                        'ff_dim': model.ff_dim,
                        'dropout': model.dropout_rate,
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

            # R6-style latent soft_corrupt=1.0 stress test on held-out dev
            stress = latent_corrupt_stress(model, vocab, semantic, dev_rows, x.device)
            report['latent_corrupt_stress'] = stress
            report['gates']['latent_stress_recovery_80'] = bool(stress['total'] and stress['stress_rate'] >= 0.80)
            print('R6 Latent Soft-Corrupt Stress:', json.dumps(stress), flush=True)

            def open_session(use_coarse=False):
                x.select.cache.clear()
                return Session(x, a, model, vocab, semantic, parent_dir, evidence_report,
                               beam_size=a.beam, use_coarse=use_coarse)

            if a.retention:
                print('Running archived integrated native retention...', flush=True)
                with redirect_stdout(log):
                    report['retention'] = legacy_validation.retention(x, a, historical)
                report['gates']['retention'] = bool(report['retention']['passed'])
                print(f"Retention passed: {report['gates']['retention']}", flush=True)

            if a.regression_exam:
                print('Running fixed 028R4 regression exam (15 cases)...', flush=True)
                with redirect_stdout(log):
                    reg = r8.run_exam_suite(diagnostic.EXAM, a.run / 'regression_exam', lambda: open_session(False))
                report['regression_exam'] = reg
                sem = reg['semantic']
                print('Regression exam:', json.dumps({k: sem[k] for k in ('forward', 'reverse', 'typed_reverse', 'native')}), flush=True)

            indep_path = a.exam_file or (INDEPENDENT_EXAM if a.independent_exam else None)
            if indep_path is not None:
                r8.guard_no_leakage(indep_path, train_rows, dev_rows, extra_paths=(diagnostic.EXAM,))
                print(f'Running independent unseen exam ({indep_path.name}, Pass-1 coarse vs Pass-2 soft-refined)...', flush=True)
                with redirect_stdout(log):
                    indep_p1 = r8.run_exam_suite(indep_path, a.run / 'independent_exam_coarse', lambda: open_session(True))
                    indep_p2 = r8.run_exam_suite(indep_path, a.run / 'independent_exam_refined', lambda: open_session(False))
                report['independent_exam_coarse'] = indep_p1
                report['independent_exam'] = indep_p2
                sem1, sem2 = indep_p1['semantic'], indep_p2['semantic']
                fwd, rev = sem2['forward'], sem2['reverse']
                fwd_90 = bool(fwd['total'] and 10 * fwd['correct'] >= 9 * fwd['total'])
                rev_90 = bool(rev['total'] and 10 * rev['correct'] >= 9 * rev['total'])
                grp_90 = bool(all(
                    g in sem2['groups'] and sem2['groups'][g]['total'] > 0
                    and 10 * sem2['groups'][g]['correct'] >= 9 * sem2['groups'][g]['total']
                    for g in previous.GROUPS
                ))
                report['gates']['independent_exam_forward_90'] = fwd_90
                report['gates']['independent_exam_reverse_90'] = rev_90
                report['gates']['independent_exam_all_groups_90'] = grp_90
                report['status'] = 'EXAM_RECORDED'
                print('Independent Pass-1 (coarse):', json.dumps({k: sem1[k] for k in ('forward', 'reverse', 'typed_reverse', 'native')}), flush=True)
                print('Independent Pass-2 (soft-refined):', json.dumps({
                    'forward': fwd, 'reverse': rev, 'typed_reverse': sem2['typed_reverse'],
                    'native': sem2['native'], 'groups': sem2['groups'],
                }), flush=True)

            if a.interactive:
                session = open_session(False)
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
