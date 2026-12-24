"""NEXUS-028R13: spaCy morpho-syntactic bilingual transducer with extended native TRIL contract & epistemic fallback.

Pure open-source non-LLM Option A:
- spaCy en_core_web_sm (MIT, CPU-only) provides POS, DEP, and lemma features to TransducerR13.
- Extended native contract: @attr (multi-valued HLR reachability), @calc:sub (native VM subtraction),
  and shared missing-variable binding in dialogue (e.g. missing distance 'd' in d/90 - d/100).
- Automatic epistemic fallback: when --online is active (or in memory offline) and an entity/concept
  query has no facts in the prompt, invokes TRIL's multi-provider epistemic investigator.
"""

import argparse
from contextlib import redirect_stdout
from copy import deepcopy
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
import nexus028r4_diagnostic as diagnostic
import nexus028r5 as typed
import nexus028r8 as r8
import nexus028r13_contract as contract
import nexus028r13_curriculum as curriculum
import nexus028r13_model as r13_model


NAME = 'NEXUS-028R13-SPACY-CONTRACT-EPISTEMIC'
SOURCES = (
    'nexus028r13.py', 'nexus028r13_contract.py',
    'nexus028r13_model.py', 'nexus028r13_curriculum.py',
)
INDEPENDENT_EXAM = Path('nexus028r8_independent_exam.json')
OPEN_EXAM = Path('nexus028r13_open_exam.json')


class Session(typed.Session):
    """Advisory spaCy + R6 Soft Feedback session with @attr, @calc:sub, shared missing vars, and epistemic fallback."""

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
            decoded = r13_model.beam_decode_r13(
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
            decoded = r13_model.beam_decode_r13(
                self.model, self.vocab, source, ac, self.x.device,
                constrained_forward=False, beam_size=3, use_coarse=self.use_coarse,
            )
            text = contract.checked_english(decoded, native)
            return {**decoded, 'text': text, 'copy_conserved': text is not None}
        except (ValueError, RuntimeError, IndexError) as exc:
            return {'text': None, 'copy_conserved': False, 'error': str(exc)}

    def execute_quantity_plan(self, plan, path, proposal=None):
        native = contract.execute_quantity(self.x, self.a, plan)
        if native['status'] == 'MISSING_VALUE':
            self.dialogue.put(previous.QUANTITY_PENDING, {'plan': plan, 'missing': native['missing']})
            return {
                'status': 'MISSING_VALUE', 'path': path, 'plan': plan,
                'proposal': proposal, 'native': native, 'realization': None,
            }
        self.dialogue.put(previous.QUANTITY_PENDING, None)
        realization = self.render(native) if native['status'] == 'ANSWER' else None
        return {
            'status': native['status'], 'path': path, 'plan': plan,
            'proposal': proposal, 'native': native, 'realization': realization,
        }

    def turn(self, text='', evidence=None):
        # 1. Handle dialogue_operand 'value: N' binding to ALL missing slots of the same unit (shared missing var!)
        if evidence is None and isinstance(text, str):
            stripped = text.strip()
            m = re.fullmatch(r'(?:value\s*:\s*)?([0-9]{1,5})', stripped, re.I)
            pending_q = self.dialogue.get(previous.QUANTITY_PENDING)
            if m and pending_q:
                self.turn_count += 1
                val = int(m.group(1))
                plan = deepcopy(pending_q['plan'])
                missing_list = pending_q['missing']
                target_unit = missing_list[0]['unit']
                # Bind supplied value to all missing slots sharing that unit (e.g., shared distance 'd')
                for slot in missing_list:
                    if slot['unit'] == target_unit:
                        plan['steps'][slot['index']]['value'] = val
                reply = self.execute_quantity_plan(plan, 'dialogue_operand')
                self.dialogue.put(f'028r13/turn/{self.turn_count}', {'text': text, 'reply': reply})
                return reply

        # 2. Handle independent evidence of kind 'quantity' (with @calc:sub) or 'attr'
        if isinstance(evidence, dict) and evidence.get('kind') in ('quantity', 'attr'):
            self.turn_count += 1
            prop = self.propose(text) if isinstance(text, str) and text.strip() else None
            if evidence['kind'] == 'quantity':
                reply = self.execute_quantity_plan(evidence, 'independent_evidence', proposal=prop)
            else:
                native = contract.execute_attr(self.x, self.a, evidence)
                real = self.render(native) if native['status'] == 'ANSWER' else None
                reply = {'status': native['status'], 'path': 'independent_evidence', 'plan': evidence,
                         'proposal': prop, 'native': native, 'realization': real}
            self.dialogue.put(f'028r13/turn/{self.turn_count}', {'text': text, 'reply': reply})
            return reply

        # 3. Handle natural language @attr or @quantity (with @calc:sub) + epistemic fallback on UNKNOWN
        if evidence is None and isinstance(text, str) and text.strip() and not text.strip().startswith('value:'):
            prop = self.propose(text)
            plan = prop.get('plan')
            if isinstance(plan, dict) and plan.get('kind') == 'attr':
                self.turn_count += 1
                native = contract.execute_attr(self.x, self.a, plan)
                # Epistemic fallback: if UNKNOWN on a concept query and --online is enabled, investigate!
                if native['status'] == 'UNKNOWN' and not self.a.offline:
                    research_reply = super().turn(f"what is {plan['query']}?")
                    if research_reply.get('status') == 'ANSWER':
                        research_reply['epistemic_fallback_from'] = 'attr_unknown'
                        return research_reply
                real = self.render(native) if native['status'] == 'ANSWER' else None
                reply = {
                    'status': native['status'], 'path': 'language', 'plan': plan,
                    'proposal': prop, 'native': native, 'realization': real,
                    'conditional_on_proposal': True,
                }
                self.dialogue.put(f'028r13/turn/{self.turn_count}', {'text': text, 'reply': reply})
                return reply
            if isinstance(plan, dict) and plan.get('kind') == 'quantity':
                self.turn_count += 1
                reply = self.execute_quantity_plan(plan, 'language', proposal=prop)
                reply['conditional_on_proposal'] = True
                self.dialogue.put(f'028r13/turn/{self.turn_count}', {'text': text, 'reply': reply})
                return reply

        return super().turn(text, evidence)


@torch.no_grad()
def latent_corrupt_stress_r13(model, vocab, semantic, dev_rows, device):
    fwd_dev = [r for r in dev_rows if r['mode'] == '@forward' and r['target'] and r['target'][0] in ('@quantity', '@class', '@attr')]
    rng = random.Random(curriculum.SEED + 777)
    sample = rng.sample(fwd_dev, min(64, len(fwd_dev)))
    if not sample:
        return {'total': 0, 'clean': 0, 'stress_corrupt_100': 0, 'clean_rate': 0.0, 'stress_rate': 0.0}
    ac, _ = old.academy_features(semantic, sample, device)
    clean_ok = stress_ok = 0
    for idx, row in enumerate(sample):
        d_clean = r13_model.beam_decode_r13(
            model, vocab, row['source'], ac[idx:idx + 1], device,
            constrained_forward=True, beam_size=4, corrupt_prob=0.0
        )
        d_stress = r13_model.beam_decode_r13(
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
    summary_path = path.with_name('summary.json')
    prev_report = old.ir.c.read(summary_path)
    old.b.require(
        path.name == 'translator.pt'
        and prev_report['stage'] == NAME
        and prev_report['gates'].get('frozen_weights') is True
        and old.b.sha(path) == prev_report['checkpoint_sha256'],
        'R13 checkpoint identity mismatch'
    )
    state = torch.load(path, map_location='cpu', weights_only=True)
    vocab = old.Vocab([], [])
    vocab.itos = state['vocab']
    vocab.stoi = {tok: i for i, tok in enumerate(vocab.itos)}
    vocab.n = len(vocab.itos)
    model = r13_model.TransducerR13(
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
    action.add_argument('--candidate', type=Path, help='Previously saved R13 translator.pt')
    parser.add_argument('--regression-exam', action='store_true', help='Run fixed 028R4 regression exam (15 cases)')
    parser.add_argument('--independent-exam', action='store_true', help='Run independent unseen exam (24 cases)')
    parser.add_argument('--open-exam', action='store_true', help='Run open-domain R13 exam (9 cases)')
    parser.add_argument('--exam-file', type=Path, help='Run a custom independent exam JSON')
    parser.add_argument('--retention', action='store_true', help='Run archived integrated native retention')
    parser.add_argument('--interactive', action='store_true')
    parser.add_argument('--online', action='store_true', help='Allow live multi-provider epistemic acquisition')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--dim', type=int, default=128)
    parser.add_argument('--dropout', type=float, default=0.20)
    parser.add_argument('--word-dropout', type=float, default=0.16)
    parser.add_argument('--corrupt-prob', type=float, default=0.25)
    parser.add_argument('--updates', type=int, default=4800)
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
            'open_exam_90': None,
            'frozen_weights': None,
        },
    }

    start = time.monotonic()
    print('Loading frozen TRIL-Nexus core + spaCy en_core_web_sm...', flush=True)
    try:
        r13_model.get_nlp()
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
                print('Building disjoint R13 curriculum + pre-warming spaCy POS/DEP/lemma cache...', flush=True)
                with redirect_stdout(log):
                    vocab, train_rows, dev_rows = curriculum.build_datasets(x, a, parent_dir)
                r8.guard_no_leakage(diagnostic.EXAM, train_rows, dev_rows)
                if INDEPENDENT_EXAM.exists():
                    r8.guard_no_leakage(INDEPENDENT_EXAM, train_rows, dev_rows, extra_paths=(diagnostic.EXAM,))
                if OPEN_EXAM.exists():
                    r8.guard_no_leakage(OPEN_EXAM, train_rows, dev_rows, extra_paths=(diagnostic.EXAM, INDEPENDENT_EXAM))
                old.b.write(a.run / 'curriculum_train.json', train_rows)
                old.b.write(a.run / 'curriculum_dev.json', dev_rows)
                print(f'Training TransducerR13: train={len(train_rows)} dev={len(dev_rows)} vocab={vocab.n}', flush=True)
                model = curriculum.train_r13(a, vocab, semantic, train_rows, dev_rows, x.device, report)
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

            stress = latent_corrupt_stress_r13(model, vocab, semantic, dev_rows, x.device)
            report['latent_corrupt_stress'] = stress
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
                print(f'Running independent unseen exam ({indep_path.name})...', flush=True)
                with redirect_stdout(log):
                    indep = r8.run_exam_suite(indep_path, a.run / 'independent_exam', lambda: open_session(False))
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

            if a.open_exam and OPEN_EXAM.exists():
                r8.guard_no_leakage(OPEN_EXAM, train_rows, dev_rows, extra_paths=(diagnostic.EXAM, INDEPENDENT_EXAM))
                print(f'Running open-domain R13 exam ({OPEN_EXAM.name})...', flush=True)
                with redirect_stdout(log):
                    open_res = r8.run_exam_suite(OPEN_EXAM, a.run / 'open_exam', lambda: open_session(False))
                report['open_exam'] = open_res
                g = open_res['strict']['groups']
                tot = sum(v['total'] for v in g.values())
                cor = sum(v['correct'] for v in g.values())
                report['gates']['open_exam_90'] = bool(tot and 10 * cor >= 9 * tot)
                report['status'] = 'EXAM_RECORDED'
                print(f'Open-domain exam: {cor}/{tot} groups={g}', flush=True)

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
