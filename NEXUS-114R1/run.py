"""NEXUS-114R1 evaluation-only layered epistemic-status audit."""

import argparse
import gc
import json
import os
from pathlib import Path
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[1:1] = [str(ROOT / name) for name in (
    'NEXUS-114R1', 'NEXUS-114', 'NEXUS-113R1', 'NEXUS-113', 'NEXUS-112',
    'NEXUS-111R1', 'NEXUS-111', 'NEXUS-110', 'NEXUS-109R1', 'NEXUS-109',
    'NEXUS-108R1', 'NEXUS-108', 'NEXUS-107R2', 'NEXUS-107R1', 'NEXUS-107',
    'NEXUS-106', 'NEXUS-105R1', 'NEXUS-105', 'NEXUS-100R1', 'NEXUS-100',
    'NEXUS-099', 'NEXUS-098', 'NEXUS-097R1', 'NEXUS-097', 'NEXUS-096R1',
    'NEXUS-096', 'NEXUS-095R1', 'NEXUS-095', 'NEXUS-094R2', 'NEXUS-094R1',
    'NEXUS-094', 'NEXUS-093', 'NEXUS-092R1', 'NEXUS-092', 'NEXUS-091R4',
    'NEXUS-091R3', 'NEXUS-091R2', 'NEXUS-081R1', 'NEXUS-081', 'NEXUS-090R4',
    'NEXUS-090R3', 'NEXUS-090R2', 'NEXUS-090R1', 'NEXUS-090', 'NEXUS-088',
    'NEXUS-087', 'NEXUS-086R2', 'NEXUS-086R1', 'NEXUS-086', 'NEXUS-085',
    'NEXUS-083R2-E', 'NEXUS-080-C-R3', '')]
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
from cognition094 import PARENT_SHA, inventory
from corpus091r3 import load, sha, write


def log(folder, display):
    def emit(stage, **fields):
        line = json.dumps(dict(stage=stage, **fields), ensure_ascii=True, allow_nan=False)
        with (folder / 'diagnostics.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(line + '\n')
        if display:
            print(line, flush=True)
    return emit


def _pred_text(pred):
    if not pred:
        return '-'
    parts = [str(pred.get(key)) for key in
             ('intent', 'relation', 'structure', 'polarity')]
    parts.extend(str(pred.get(key)) for key in ('owner', 'item', 'quantity'))
    constraints = pred.get('constraints') or {}
    parts.extend(f"{key}={value}" for key, value in constraints.items() if value is not None)
    return ' '.join(parts)


def report(folder, data):
    lines = [f"# NEXUS-114R1 — {data['status']}", '',
             'Production promotion — none.',
             'Evaluation-only layered epistemic audit; no training or parameter updates.',
             'Translator hypotheses, native HRL/Frontier evidence, verifier and realizer statuses are reported separately.',
             f"Split translator source — `{data.get('split_fit_dir')}`",
             f"Adversarial verifier source — `{data.get('adversarial_fit_dir')}`",
             f"Core unchanged — `{data.get('core_unchanged')}`; external teacher calls — {data.get('teacher_calls', 0)}."]
    policy = data.get('policy', {})
    if policy:
        lines += ['', f"Interface safety policy — translator_frame_mismatch_max={policy.get('translator_frame_mismatch_max')}, "
                      f"realizer_frame_mismatch_max={policy.get('realizer_frame_mismatch_max')}, "
                      f"verification_gap_max={policy.get('verification_gap_max')}. "
                      f"{policy.get('note', '')}"]
    suites = data.get('suites', {})
    unparsed = suites.get('unparsed')
    if unparsed:
        lines += ['', '## State 1 — translator unresolved / out-of-contract', '',
                  f"Flagged unresolved: {unparsed['flagged_unresolved']}/{unparsed['total']}.", '',
                  '| Probe | Text | Status | Frame mismatch | Active / teacher agree |',
                  '|---|---|---|---:|---:|']
        for item in unparsed['results']:
            lines.append(
                f"| {item['id']} | {item['text']} | {item['status']} | "
                f"{item['frame_mismatch']} | {item['hypotheses']['agree']} |")
    evidence = suites.get('evidence')
    if evidence:
        lines += ['', '## State 2 — translator understands, HRL/Frontier evidence status', '',
                  f"Matched layered state: {evidence['matched']}/{evidence['total']}; "
                  f"native Frontier calls: {sum(1 for item in evidence['results'] if item['evidence'].get('frontier'))}.", '',
                  '| Probe | Translator status | Evidence status | Native status | Answer | Layered state | World unchanged |',
                  '|---|---|---|---:|---:|---|---:|']
        for item in evidence['results']:
            ev = item['evidence']
            lines.append(
                f"| {item['id']} | {item['translator_support']['status']} | "
                f"{ev.get('evidence_status')} | {ev.get('native_status')} | "
                f"{ev.get('answer')} | {item['layered_status']} | {ev.get('world_unchanged')} |")
    ambiguity = suites.get('ambiguity')
    if ambiguity:
        lines += ['', '## State 3 — multiple competing hypotheses', '',
                  f"Multiple-hypothesis detections: {ambiguity['multiple']}/{ambiguity['total']}.", '',
                  '| Probe | Text | Status | Active parser | Frozen teacher parser |',
                  '|---|---|---|---|---|']
        for item in ambiguity['results']:
            lines.append(
                f"| {item['id']} | {item['text']} | {item['status']} | "
                f"{_pred_text(item['active_prediction'])} | "
                f"{_pred_text(item['teacher_prediction'])} |")
    realizer = suites.get('realizer_failure')
    if realizer:
        lines += ['', '## State 4 — knowledge/parse available but realizer cannot express', '',
                  f"Active parse exact: {realizer['active_exact']}/{realizer['total']}; "
                  f"realizer_failed: {realizer['realizer_failed']}/{realizer['total']}; "
                  f"flagged: {realizer['flagged']}/{realizer['total']}.", '',
                  '| Probe | Active parse exact | Realizer status | Greedy | Top reverse | Verified |',
                  '|---|---:|---|---|---|---|']
        for item in realizer['results']:
            r = item['realization']
            lines.append(
                f"| {item['id']} | {item['active_parse_exact']} | {r['status']} | "
                f"{r['greedy']['text']} | "
                f"{(r['top_reverse'] or {}).get('text', '-')} | "
                f"{(r['verified'] or {}).get('text', '-')} |")
    conflict = suites.get('verifier_conflict')
    if conflict:
        lines += ['', '## Verifier exploit detection (NEXUS-113R1 verifier arm)', '',
                  f"Flagged as conflict/unfaithful: {conflict['flagged']}/{conflict['total']}; "
                  f"explicit verification conflicts: {conflict['conflicts']}/{conflict['total']}.", '',
                  '| Probe | Status | Score gap | Frame mismatch (verified) | Top reverse | Verified/selected |',
                  '|---|---|---:|---:|---|---|']
        for item in conflict['results']:
            r = item['realization']
            verified = r.get('verified') or {}
            top = r.get('top_reverse') or {}
            selected = r.get('selected') or {}
            lines.append(
                f"| {item['id']} | {r['status']} | {r['verification_gap']} | "
                f"{verified.get('frame_mismatch')} | {top.get('text', '-')} | "
                f"{selected.get('text', '-')} |")
    verification = data.get('verification', {})
    lines += ['', '## Verification limits', '',
              f"Human audit: {verification.get('human_audit', 'UNAVAILABLE')}. "
              f"Evidence port: {verification.get('evidence_port')}. "
              f"Parser verifier: {verification.get('parser_verifier')}. "
              f"{verification.get('independence_note', '')}",
              '', 'Promotion remains none; this is a layered epistemic diagnostic, not a full legacy-gate evaluation.']
    if data.get('error'):
        lines += ['', 'See summary.json for the blocking error.']
    with (folder / 'REPORT.md').open('x', encoding='utf-8') as stream:
        stream.write('\n'.join(lines) + '\n')


def archive(folder):
    with ZipFile(folder / 'results.zip', 'x', ZIP_DEFLATED, compresslevel=5) as zip:
        for path in sorted(folder.rglob('*')):
            if path.is_file() and path.suffix != '.zip':
                zip.write(path, 'run/' + path.relative_to(folder).as_posix(),
                          compress_type=ZIP_STORED if path.suffix == '.pt' else ZIP_DEFLATED)
        for path in HERE.iterdir():
            if path.suffix in ('.py', '.md'):
                zip.write(path, 'source/NEXUS-114R1/' + path.name)


def _load_models(fit_dir, core):
    from train113r1 import restore
    run = load(Path(fit_dir) / 'training.json')
    selection_parse = run['selection_parse']
    selection_reverse = run['selection_reverse']
    teacher, _ = restore(Path(selection_parse['path']), core,
                         selection_parse['sha256'])
    active, _ = restore(Path(selection_reverse['path']), core,
                        selection_reverse['sha256'])
    for parameter in teacher.parameters():
        parameter.requires_grad_(False)
    teacher.eval()
    active.eval()
    return active, teacher, selection_parse, selection_reverse


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--beam', type=int, choices=(4, 8, 16, 32), default=16)
    parser.add_argument('--split-fit-dir', type=Path, required=True)
    parser.add_argument('--adversarial-fit-dir', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-114R1/runs')
    args.out = path
    args.split_fit_dir = args.split_fit_dir.resolve()
    args.adversarial_fit_dir = args.adversarial_fit_dir.resolve()
    for label in ('split_fit_dir', 'adversarial_fit_dir'):
        if not (getattr(args, label) / 'training.json').is_file():
            parser.error(f'Missing training.json in {getattr(args, label)}')
    from study091r4 import setup

    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out, True)
    result = dict(version='NEXUS-114R1', status='FAIL', promotion='NONE',
                  teacher_calls=0, command=[sys.executable, *sys.argv],
                  split_fit_dir=str(args.split_fit_dir),
                  adversarial_fit_dir=str(args.adversarial_fit_dir))
    start = time.monotonic()
    try:
        write(args.out / 'manifest.json',
              dict(version='NEXUS-114R1', parent_sha256=PARENT_SHA,
                   source={p.name: sha(p) for p in HERE.iterdir()
                           if p.suffix in ('.py', '.md')}))
        write(args.out / 'competencies.json', inventory())
        release, core, base, lexical, family, head = setup(args.device)
        active, teacher, selection_parse, selection_reverse = _load_models(
            args.split_fit_dir, core)
        adversarial_active, _, adv_parse, adv_reverse = _load_models(
            args.adversarial_fit_dir, core)
        result.update(selection_parse_split=selection_parse,
                      selection_reverse_split=selection_reverse,
                      selection_parse_adversarial=adv_parse,
                      selection_reverse_adversarial=adv_reverse)
        from epistemic114r1 import run_audit
        result.update(run_audit(active, teacher, adversarial_active, core,
                                args.out, args, emit))
        unchanged = core.unchanged()
        result['core_unchanged'] = unchanged
        if not unchanged:
            raise ValueError('Frozen historical cognition changed')
        del release, core, base, lexical, family, head
        gc.collect()
        import torch
        if args.device == 'cuda':
            torch.cuda.empty_cache()
    except Exception:
        result.update(status='FAIL', error=traceback.format_exc())
        emit('ERROR', detail=result['error'])
    result['seconds'] = time.monotonic() - start
    write(args.out / 'summary.json', result)
    report(args.out, result)
    emit('DONE', status=result['status'], folder=str(args.out))
    archive(args.out)
    return int('error' in result)


if __name__ == '__main__':
    raise SystemExit(main())
