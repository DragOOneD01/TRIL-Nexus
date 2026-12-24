"""NEXUS-028R14: Pretrained DeBERTa-v3-small (non-LLM bidirectional encoder) + TRIL frozen core.

Combines:
- microsoft/deberta-v3-small (44M params, MIT, NOT a generative LLM) as contextual English encoder
- R6 Latent Soft Feedback decoder (soft_corrupt=0.25) with multi-occurrence pointer marginalization
- Fixed native 015IR3 gcd-reduced @calc:sub + HLR @attr + shared missing-variable binding
- Differential LR (5e-5 on DeBERTa top 3 layers, 6e-4 on adapter/decoder) bounded for GTX 1060 6GB
"""

import argparse
from collections import defaultdict
from contextlib import redirect_stdout
from itertools import cycle
import json
import math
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
import nexus028r4_diagnostic as diagnostic
import nexus028r8 as r8
import nexus028r9_model as r9_model
import nexus028r11_curriculum as r11_cur
import nexus028r13 as r13
import nexus028r13_contract as contract
import nexus028r13_curriculum as r13_cur
import nexus028r13r2 as r13r2
import nexus028r13r3 as r13r3
import nexus028r13r4 as r13r4
import nexus028r13r5 as r13r5
import nexus028r14_model as r14_model


NAME = 'NEXUS-028R14-DEBERTA-TRANSLATOR'
SOURCES = ('nexus028r14.py', 'nexus028r14_model.py')
INDEPENDENT_EXAM = Path('nexus028r8_independent_exam.json')
OPEN_EXAM = Path('nexus028r13r1_open_exam.json')
SEED = 28144


# Wire fixed native executors
contract.execute_quantity = r13r5.execute_quantity_v5
r13r3.execute_attr_hlr = r13r4.execute_attr_hlr_v4


class SessionR14(r13r3.SessionR13R3):
    """Advisory bilingual session using DeBERTa-v3-small + R6 Soft Feedback decoder."""

    def propose(self, text):
        decoded = None
        try:
            row = old.row('@forward', text, [], 'interactive')
            source = row['source']
            ac, _ = old.academy_features(self.semantic, [row], self.x.device)
            decoded = r14_model.beam_decode_r14(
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
        if native.get('kind') not in ('quantity', 'attr', 'math', 'road', 'class') or native['status'] != 'ANSWER':
            return None
        try:
            source = ['@reverse', *contract.reverse_source(native)]
            ac = torch.zeros(1, 96, dtype=torch.float32, device=self.x.device)
            decoded = r14_model.beam_decode_r14(
                self.model, self.vocab, source, ac, self.x.device,
                constrained_forward=False, beam_size=3, use_coarse=self.use_coarse,
            )
            text = contract.checked_english(decoded, native)
            return {**decoded, 'text': text, 'copy_conserved': text is not None}
        except (ValueError, RuntimeError, IndexError) as exc:
            return {'text': None, 'copy_conserved': False, 'error': str(exc)}


def build_datasets_r14(x, a, parent_dir):
    """Build disjoint train/dev datasets (same R13 curriculum without spaCy cache warm-up)."""
    vocab, base_train, base_dev = r11_cur.build_datasets(x, a, parent_dir)
    splits = {'train': list(base_train), 'dev': list(base_dev)}
    for split in ('train', 'dev'):
        extra = r13_cur.build_attr_rows(split) + r13_cur.build_subtraction_rows(split)
        unique = {tuple(r['source']): r for r in splits[split]}
        for row in extra:
            if len(row['source']) > r14_model.LIMIT or len(row['target']) + 1 > r14_model.MAX_DECODE_TOKENS:
                continue
            target = [tok.casefold() if isinstance(tok, str) and row['mode'] == '@reverse' else tok
                      for tok in row['target']]
            row = dict(row, target=target)
            unique.setdefault(tuple(row['source']), row)
        splits[split] = list(unique.values())

    train = splits['train']
    train_sources = {tuple(r['source']) for r in train}
    dev = [r for r in splits['dev'] if tuple(r['source']) not in train_sources]

    journal = x.mod.Journal.restore(parent_dir / 'language_memory_final.jsonl')
    pairs = old.lexical(old.b.Lexicon(x.mod, journal), x)
    ops = sorted({proc for _, proc in pairs})
    vocab = old.Vocab(train, ops)
    extra_markers = (
        ['@attr', '@ask_entity', '@quantity', '@lit', '@missing', '@out', '@reject', '@end']
        + [contract.unit_token(u) for u in contract.UNITS]
        + ['@calc:' + op for op in contract.OPERATIONS]
        + ['@basis:stated_rates', '@basis:provided_quantities']
    )
    missing = [m for m in extra_markers if m not in vocab.stoi]
    if missing:
        vocab.itos = vocab.itos + missing
        vocab.stoi = {tok: i for i, tok in enumerate(vocab.itos)}
        vocab.n = len(vocab.itos)
    return vocab, train, dev


def eval_dev_r14(model, vocab, rows, features, device):
    groups = defaultdict(lambda: {'correct': 0, 'total': 0})
    preds = r14_model.greedy_batch_r14(model, vocab, rows, features, device, corrupt_prob=0.0)
    for row, pred in zip(rows, preds):
        native = row.get('meta', {}).get('native')
        if row['mode'] == '@reverse' and native is not None:
            ok = contract.checked_english(pred, native) is not None
        else:
            ok = old.seq_correct(pred, row)
        g = groups[row['group']]
        g['correct'] += int(ok)
        g['total'] += 1
    fwd_s = [v['correct'] / v['total'] for k, v in groups.items() if not ('reverse' in k or '_rev_' in k)]
    rev_s = [v['correct'] / v['total'] for k, v in groups.items() if ('reverse' in k or '_rev_' in k)]
    fwd_m = sum(fwd_s) / max(1, len(fwd_s))
    rev_m = sum(rev_s) / max(1, len(rev_s))
    return 0.65 * fwd_m + 0.35 * rev_m, fwd_m, rev_m, dict(groups)


def train_r14(args, vocab, semantic, train_rows, dev_rows, device, report):
    torch.manual_seed(SEED)
    rng = random.Random(SEED)

    model = r14_model.DebertaTransducerR14(
        vocab.n, dim=args.dim, nhead=6, num_layers=2, ff_dim=512,
        dropout=args.dropout, unfreeze_top_layers=args.unfreeze_layers,
    ).to(device)
    total_params = sum(p.numel() for p in model.parameters())
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)

    deb_params = [p for n, p in model.named_parameters() if p.requires_grad and n.startswith('deberta.')]
    head_params = [p for n, p in model.named_parameters() if p.requires_grad and not n.startswith('deberta.')]

    optimizer = torch.optim.AdamW([
        {'params': deb_params, 'lr': args.deberta_lr, 'weight_decay': 1e-2},
        {'params': head_params, 'lr': args.lr, 'weight_decay': 2e-2},
    ])

    by_group = defaultdict(list)
    for idx, row in enumerate(train_rows):
        by_group[row['group']].append(idx)
    fwd_groups = sorted(k for k in by_group if not ('reverse' in k or '_rev_' in k))
    rev_groups = sorted(k for k in by_group if ('reverse' in k or '_rev_' in k))

    dev_sample = old.sample_balanced(rng.sample(dev_rows, len(dev_rows)), 6)
    train_ac, train_cov = old.academy_features(semantic, train_rows, device)
    dev_ac, dev_cov = old.academy_features(semantic, dev_sample, device)

    warmup = min(200, max(20, args.updates // 12))
    started = time.monotonic()
    deadline = started + args.train_seconds
    log = report['training'] = {
        'seed': SEED,
        'deberta_model': r14_model.DEBERTA_ID,
        'total_parameters': total_params,
        'trainable_parameters': trainable_params,
        'selection': 'dev_only 0.65*forward + 0.35*reverse with DeBERTa-v3-small + R6 soft_corrupt',
        'updates': 0,
        'train_rows': len(train_rows),
        'dev_rows': len(dev_rows),
        'dev_sample_rows': len(dev_sample),
        'vocab_size': vocab.n,
        'dev': [],
    }

    fwd_cycle = cycle(fwd_groups)
    rev_cycle = cycle(rev_groups)
    best_state = None
    best_score = -1.0
    eval_every = max(150, args.eval_every)

    for step in range(1, args.updates + 1):
        if time.monotonic() >= deadline:
            break
        scale = (step / warmup) if step <= warmup else (
            0.08 + 0.92 * 0.5 * (1.0 + math.cos(math.pi * (step - warmup) / max(1, args.updates - warmup)))
        )
        optimizer.param_groups[0]['lr'] = args.deberta_lr * scale
        optimizer.param_groups[1]['lr'] = args.lr * scale

        model.train()
        indices = []
        for slot in range(args.batch):
            grp = next(rev_cycle if slot % 4 == 0 else fwd_cycle)
            indices.append(rng.choice(by_group[grp]))
        chosen = [train_rows[i] for i in indices]
        s, sh, ac, deb_pack, dec_in, gold_v, is_cp, cp_mask = r14_model.pack_batch_r14(
            vocab, chosen, train_ac[indices], device
        )
        logits2, logits1 = model(s, sh, ac, deb_pack, dec_in, corrupt_prob=args.corrupt_prob)
        loss2 = r9_model.pointer_marginal_loss(logits2, vocab.n, gold_v, is_cp, cp_mask, label_smoothing=0.04)
        loss1 = r9_model.pointer_marginal_loss(logits1, vocab.n, gold_v, is_cp, cp_mask, label_smoothing=0.04)
        loss = loss2 + 0.5 * loss1
        old.b.require(torch.isfinite(loss).item(), 'Non-finite loss during R14 training.')

        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(deb_params + head_params, 1.0)
        optimizer.step()
        log['updates'] = step

        if step == 1 or step % eval_every == 0 or step == args.updates:
            score, fwd_m, rev_m, counts = eval_dev_r14(model, vocab, dev_sample, dev_ac, device)
            log['dev'].append({
                'step': step,
                'loss': round(float(loss.item()), 5),
                'combined': round(score, 4),
                'forward_macro': round(fwd_m, 4),
                'reverse_macro': round(rev_m, 4),
                'groups': counts,
            })
            print(
                f'R14 step {step}/{args.updates} | loss={loss.item():.4f} | '
                f'dev fwd={fwd_m:.1%} rev={rev_m:.1%} comb={score:.1%}',
                flush=True,
            )
            if score > best_score:
                best_score = score
                best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()
                              if not k.startswith('deberta.') or model.get_parameter(k).requires_grad}
                log['selected_step'] = step
                log['best_combined'] = round(score, 4)
                log['best_forward_macro'] = round(fwd_m, 4)
                log['best_reverse_macro'] = round(rev_m, 4)

    old.b.require(best_state is not None, 'No R14 checkpoint selected on dev.')
    log['seconds'] = round(time.monotonic() - started, 2)
    log['budget_exhausted'] = log['updates'] < args.updates
    model.load_state_dict(best_state, strict=False)
    return model.eval().requires_grad_(False), best_state


def load_saved(path, device):
    summary_path = path.with_name('summary.json')
    prev_report = old.ir.c.read(summary_path)
    old.b.require(
        path.name == 'translator.pt'
        and prev_report.get('checkpoint_sha256') == old.b.sha(path),
        'R14 checkpoint SHA-256 mismatch'
    )
    state = torch.load(path, map_location='cpu', weights_only=True)
    vocab = old.Vocab([], [])
    vocab.itos = state['vocab']
    vocab.stoi = {tok: i for i, tok in enumerate(vocab.itos)}
    vocab.n = len(vocab.itos)
    model = r14_model.DebertaTransducerR14(
        vocab.n,
        dim=state['dim'],
        nhead=state.get('nhead', 6),
        num_layers=state.get('num_layers', 2),
        ff_dim=state.get('ff_dim', 512),
        dropout=state.get('dropout', 0.20),
        unfreeze_top_layers=state.get('unfreeze_top_layers', 3),
    )
    model.load_state_dict(state['model'], strict=False)
    return model.to(device).eval().requires_grad_(False), vocab


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--train', action='store_true')
    action.add_argument('--candidate', type=Path, help='Previously saved R14 translator.pt')
    parser.add_argument('--regression-exam', action='store_true')
    parser.add_argument('--independent-exam', action='store_true')
    parser.add_argument('--open-exam', action='store_true')
    parser.add_argument('--retention', action='store_true')
    parser.add_argument('--interactive', action='store_true')
    parser.add_argument('--online', action='store_true')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--dim', type=int, default=192)
    parser.add_argument('--dropout', type=float, default=0.20)
    parser.add_argument('--corrupt-prob', type=float, default=0.25)
    parser.add_argument('--unfreeze-layers', type=int, default=3)
    parser.add_argument('--updates', type=int, default=2400)
    parser.add_argument('--batch', type=int, default=16)
    parser.add_argument('--lr', type=float, default=6e-4)
    parser.add_argument('--deberta-lr', type=float, default=5e-5)
    parser.add_argument('--eval-every', type=int, default=300)
    parser.add_argument('--train-seconds', type=int, default=900)
    parser.add_argument('--beam', type=int, default=4)
    a = parser.parse_args()
    a.candidate = a.candidate.resolve() if a.candidate else None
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
            'open_exam_90': None,
            'frozen_weights': None,
        },
    }

    start = time.monotonic()
    print('Loading frozen TRIL-Nexus core + DeBERTa-v3-small tokenizer...', flush=True)
    try:
        r14_model.get_tokenizer()
        if a.device == 'cuda':
            total = torch.cuda.get_device_properties(0).total_memory
            torch.cuda.set_per_process_memory_fraction(min(1.0, 5 * 1024**3 / total), 0)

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
                **x.models, 'investigator': x.inv, 'premise': x.ver, 'evidence': x.ev,
                'academy': semantic.model, '028_interface': original,
            }
            before = {name: old.b.tensor_hash(m) for name, m in frozen.items()}
            report['native_tensor_sha256_before'] = before

            train_rows, dev_rows = [], []
            if a.train:
                print('Building disjoint R14 curriculum...', flush=True)
                with redirect_stdout(log):
                    vocab, train_rows, dev_rows = build_datasets_r14(x, a, parent_dir)
                r8.guard_no_leakage(diagnostic.EXAM, train_rows, dev_rows)
                r8.guard_no_leakage(INDEPENDENT_EXAM, train_rows, dev_rows, extra_paths=(diagnostic.EXAM,))
                r8.guard_no_leakage(OPEN_EXAM, train_rows, dev_rows, extra_paths=(diagnostic.EXAM, INDEPENDENT_EXAM))
                old.b.write(a.run / 'curriculum_train.json', train_rows)
                old.b.write(a.run / 'curriculum_dev.json', dev_rows)
                print(f'Training DebertaTransducerR14: train={len(train_rows)} dev={len(dev_rows)} vocab={vocab.n}', flush=True)
                model, saved_delta = train_r14(a, vocab, semantic, train_rows, dev_rows, x.device, report)
                ckpt = a.run / 'translator.pt'
                with ckpt.open('xb') as f:
                    torch.save({
                        'model': saved_delta,
                        'vocab': vocab.itos,
                        'dim': model.dim,
                        'nhead': model.nhead,
                        'num_layers': model.num_layers,
                        'ff_dim': model.ff_dim,
                        'dropout': model.dropout_rate,
                        'unfreeze_top_layers': model.unfreeze_top_layers,
                        'deberta_id': r14_model.DEBERTA_ID,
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

            def open_session(use_coarse=False):
                x.select.cache.clear()
                return SessionR14(x, a, model, vocab, semantic, parent_dir, evidence_report,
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

            if a.independent_exam:
                print(f'Running independent unseen exam ({INDEPENDENT_EXAM.name})...', flush=True)
                with redirect_stdout(log):
                    indep = r8.run_exam_suite(INDEPENDENT_EXAM, a.run / 'independent_exam', lambda: open_session(False))
                report['independent_exam'] = indep
                sem = indep['semantic']
                fwd, rev = sem['forward'], sem['reverse']
                report['gates']['independent_exam_forward_90'] = bool(fwd['total'] and 10 * fwd['correct'] >= 9 * fwd['total'])
                report['gates']['independent_exam_reverse_90'] = bool(rev['total'] and 10 * rev['correct'] >= 9 * rev['total'])
                report['gates']['independent_exam_all_groups_90'] = bool(all(
                    g in sem['groups'] and sem['groups'][g]['total'] > 0
                    and 10 * sem['groups'][g]['correct'] >= 9 * sem['groups'][g]['total']
                    for g in previous.GROUPS
                ))
                report['status'] = 'EXAM_RECORDED'
                print('Independent exam:', json.dumps({
                    'forward': fwd, 'reverse': rev, 'typed_reverse': sem['typed_reverse'],
                    'native': sem['native'], 'groups': sem['groups'],
                }), flush=True)

            if a.open_exam:
                print(f'Running open-domain exam ({OPEN_EXAM.name})...', flush=True)
                with redirect_stdout(log):
                    res = r13r2.run_open_exam(OPEN_EXAM, a.run / 'open_exam', lambda: open_session(False))
                report['open_exam'] = {k: v for k, v in res.items() if k != 'records'}
                report['gates']['open_exam_90'] = bool(res['total'] and 10 * res['correct'] >= 9 * res['total'])
                report['status'] = 'EXAM_RECORDED'
                print(f"Open-domain exam: {res['correct']}/{res['total']} | groups={res['groups']}", flush=True)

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
