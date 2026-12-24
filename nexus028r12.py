"""NEXUS-028R12: Frozen-core bilingual Conv-Transformer combining R11 Latent Soft Feedback with stable R10 training.

Reuses nexus028r11_model.py (TransducerR11) and nexus028r11_curriculum.py (disjoint datasets)
without modifying any prior version.
"""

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
import nexus028r4_diagnostic as diagnostic
import nexus028r8 as r8
import nexus028r11 as r11
import nexus028r11_curriculum as r11_cur
import nexus028r11_model as r11_model
import nexus028r12_training as training


NAME = 'NEXUS-028R12-STABLE-LATENT-SOFT'
SOURCES = ('nexus028r12.py', 'nexus028r12_training.py', 'nexus028r11_model.py', 'nexus028r11_curriculum.py')
INDEPENDENT_EXAM = Path('nexus028r8_independent_exam.json')


def load_saved(path, device):
    """Load and verify a previously frozen NEXUS-028R12 translator.pt checkpoint."""
    summary_path = path.with_name('summary.json')
    prev_report = old.ir.c.read(summary_path)
    old.b.require(
        path.name == 'translator.pt'
        and prev_report['stage'] == NAME
        and prev_report['gates'].get('frozen_weights') is True
        and old.b.sha(path) == prev_report['checkpoint_sha256'],
        'R12 checkpoint identity mismatch'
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
    action.add_argument('--candidate', type=Path, help='Previously saved R12 translator.pt')
    parser.add_argument('--regression-exam', action='store_true', help='Run fixed 028R4 regression exam (15 cases)')
    parser.add_argument('--independent-exam', action='store_true', help='Run independent unseen exam (24 cases)')
    parser.add_argument('--exam-file', type=Path, help='Run a custom independent exam JSON')
    parser.add_argument('--retention', action='store_true', help='Run archived integrated native retention')
    parser.add_argument('--interactive', action='store_true')
    parser.add_argument('--online', action='store_true', help='Allow live multi-provider @research acquisition in interactive mode')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--dim', type=int, default=128)
    parser.add_argument('--dropout', type=float, default=0.20)
    parser.add_argument('--word-dropout', type=float, default=0.16)
    parser.add_argument('--corrupt-prob', type=float, default=0.25)
    parser.add_argument('--updates', type=int, default=4200)
    parser.add_argument('--batch', type=int, default=24)
    parser.add_argument('--lr', type=float, default=6e-4)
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
                print('Building disjoint R12 curriculum (reusing R11 datasets)...', flush=True)
                with redirect_stdout(log):
                    vocab, train_rows, dev_rows = r11_cur.build_datasets(x, a, parent_dir)
                r8.guard_no_leakage(diagnostic.EXAM, train_rows, dev_rows)
                if INDEPENDENT_EXAM.exists():
                    r8.guard_no_leakage(INDEPENDENT_EXAM, train_rows, dev_rows, extra_paths=(diagnostic.EXAM,))
                old.b.write(a.run / 'curriculum_train.json', train_rows)
                old.b.write(a.run / 'curriculum_dev.json', dev_rows)
                print(f'Training TransducerR11 (R12 stable soft_corrupt={a.corrupt_prob}): train={len(train_rows)} dev={len(dev_rows)} vocab={vocab.n}', flush=True)
                model = training.train_stable_soft(a, vocab, semantic, train_rows, dev_rows, x.device, report)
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

            stress = r11.latent_corrupt_stress(model, vocab, semantic, dev_rows, x.device)
            report['latent_corrupt_stress'] = stress
            report['gates']['latent_stress_recovery_80'] = bool(stress['total'] and stress['stress_rate'] >= 0.80)
            print('R6 Latent Soft-Corrupt Stress:', json.dumps(stress), flush=True)

            def open_session(use_coarse=False):
                x.select.cache.clear()
                return r11.Session(x, a, model, vocab, semantic, parent_dir, evidence_report,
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
