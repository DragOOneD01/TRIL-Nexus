"""NEXUS-028R13R2: Open-domain evaluator & interactive runner for the saved NEXUS-028R13R1 translator.

Zero retraining: loads the already-frozen R13R1 translator.pt (verifying checkpoint_sha256),
runs the open-domain exam (supporting custom groups: attr, sub, missing_shared, typo, social),
verifies frozen native tensors before/after, and supports --interactive / --online.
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
import nexus028r13 as r13
import nexus028r13_model as r13_model


NAME = 'NEXUS-028R13R2-OPEN-EVAL'
OPEN_EXAM = Path('nexus028r13r1_open_exam.json')
DEFAULT_CANDIDATE = Path('runs/NEXUS-028R13R1-SPACY-CONTRACT-EPISTEMIC/1797527021100795600/translator.pt')


def load_r13_candidate(path, device):
    """Load saved R13/R13R1 translator.pt and verify its SHA-256 against summary.json."""
    summary_path = path.with_name('summary.json')
    prev_report = old.ir.c.read(summary_path)
    old.b.require(
        path.name == 'translator.pt'
        and prev_report.get('checkpoint_sha256') == old.b.sha(path),
        'R13R1 checkpoint SHA-256 mismatch'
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


def run_open_exam(exam_path, out_dir, factory):
    """Run an open-domain exam JSON with arbitrary group names (no R3 fixed-group restriction)."""
    out_dir.mkdir(exist_ok=False)
    cases = json.loads(exam_path.read_text(encoding='utf-8-sig'))
    groups = {}
    records = []
    for case in cases:
        g = groups.setdefault(case['group'], {'correct': 0, 'attempted': 0, 'total': 0})
        g['total'] += 1
        session = factory()
        turn_logs = []
        case_ok = True
        for turn in case['turns']:
            req = turn['request']
            exp = turn['expect']
            actual = session.turn(text=req.get('text', ''), evidence=req.get('evidence'))
            ok = legacy_validation.compare(actual, exp)
            case_ok = case_ok and ok
            turn_logs.append({'request': req, 'expected': exp, 'actual': actual, 'ok': ok})
        g['attempted'] += 1
        g['correct'] += int(case_ok)
        records.append({'id': case['id'], 'group': case['group'], 'correct': case_ok, 'turns': turn_logs})
    with (out_dir / 'exam.jsonl').open('x', encoding='utf-8') as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    tot = sum(v['total'] for v in groups.values())
    cor = sum(v['correct'] for v in groups.values())
    return {'sha256': old.b.sha(exam_path), 'correct': cor, 'total': tot, 'groups': groups, 'records': records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, default=DEFAULT_CANDIDATE)
    parser.add_argument('--open-exam', action='store_true')
    parser.add_argument('--interactive', action='store_true')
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

    report = {
        'stage': NAME,
        'status': 'BLOCKED',
        'run_id': a.run.name,
        'candidate': str(a.candidate),
        'core_weight_updates': 0,
        'promotion': {'approved': False},
        'gates': {'open_exam_90': None, 'frozen_weights': None},
    }
    start = time.monotonic()
    print('Loading frozen TRIL-Nexus core + saved R13R1 translator + spaCy...', flush=True)
    try:
        r13_model.get_nlp()
        with (a.run / 'diagnostics.log').open('x', encoding='utf-8') as log:
            with redirect_stdout(log):
                x, _, (_, _, original, _, semantic, parent_dir, evidence_report) = parent.load(a, report)
                model, vocab = load_r13_candidate(a.candidate, x.device)
            report['candidate_sha256'] = old.b.sha(a.candidate)
            frozen = {**x.models, 'investigator': x.inv, 'premise': x.ver, 'evidence': x.ev,
                      'academy': semantic.model, '028_interface': original, 'r13r1_translator': model}
            before = {name: old.b.tensor_hash(m) for name, m in frozen.items()}

            def open_session():
                x.select.cache.clear()
                return r13.Session(x, a, model, vocab, semantic, parent_dir, evidence_report, beam_size=a.beam)

            if a.open_exam:
                print(f'Running open-domain exam ({OPEN_EXAM.name})...', flush=True)
                with redirect_stdout(log):
                    res = run_open_exam(OPEN_EXAM, a.run / 'open_exam', open_session)
                report['open_exam'] = {k: v for k, v in res.items() if k != 'records'}
                report['gates']['open_exam_90'] = bool(res['total'] and 10 * res['correct'] >= 9 * res['total'])
                print(f"Open-domain exam: {res['correct']}/{res['total']} | groups={res['groups']}", flush=True)
                for rec in res['records']:
                    mark = 'PASS' if rec['correct'] else 'FAIL'
                    print(f"  [{mark}] {rec['id']} ({rec['group']})", flush=True)
                    if not rec['correct']:
                        for i, t in enumerate(rec['turns']):
                            if not t['ok']:
                                print(f"     T{i+1} actual={t['actual'].get('status')} plan={t['actual'].get('plan')} native={t['actual'].get('native')} real={t['actual'].get('realization')}", flush=True)
                report['status'] = 'EXAM_RECORDED'

            if a.interactive:
                session = open_session()
                try:
                    previous.console(session, log, time.monotonic() + 600)
                finally:
                    session.save(a.run)
                if report['status'] == 'BLOCKED':
                    report['status'] = 'SESSION_COMPLETE'

            after = {name: old.b.tensor_hash(m) for name, m in frozen.items()}
            report['gates']['frozen_weights'] = (before == after)
    except Exception as exc:
        report.update(status='ERROR', error=str(exc), traceback=traceback.format_exc())
        print(f'Run stopped: {exc}', flush=True)
    finally:
        report['seconds'] = round(time.monotonic() - start, 2)
        old.b.write(a.run / 'summary.json', report)
        print(report['status'], a.run / 'summary.json', flush=True)
    return int(report['status'] not in ('EXAM_RECORDED', 'SESSION_COMPLETE') or report['gates']['frozen_weights'] is False)


if __name__ == '__main__':
    raise SystemExit(main())
