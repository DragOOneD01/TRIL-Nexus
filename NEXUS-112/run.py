"""NEXUS-112 evaluation-only capability and semantic-contract audit."""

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
    'NEXUS-112', 'NEXUS-111R1', 'NEXUS-111', 'NEXUS-110', 'NEXUS-109R1',
    'NEXUS-109', 'NEXUS-108R1', 'NEXUS-108', 'NEXUS-107R2', 'NEXUS-107R1',
    'NEXUS-107', 'NEXUS-106', 'NEXUS-105R1', 'NEXUS-105', 'NEXUS-100R1',
    'NEXUS-100', 'NEXUS-099', 'NEXUS-098', 'NEXUS-097R1', 'NEXUS-097',
    'NEXUS-096R1', 'NEXUS-096', 'NEXUS-095R1', 'NEXUS-095', 'NEXUS-094R2',
    'NEXUS-094R1', 'NEXUS-094', 'NEXUS-093', 'NEXUS-092R1', 'NEXUS-092',
    'NEXUS-091R4', 'NEXUS-091R3', 'NEXUS-091R2', 'NEXUS-081R1', 'NEXUS-081',
    'NEXUS-090R1', 'NEXUS-090R2', 'NEXUS-090R3', 'NEXUS-087', 'NEXUS-086R2',
    'NEXUS-085', 'NEXUS-080-C-R3', '')]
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


def _parse_table(lines, title, metrics):
    lines += ['', f'## {title}', '',
              '| Metric | Value | Total |', '|---|---:|---:|',
              f"| Parse exact | {metrics['parse_exact']} | {metrics['total']} |",
              f"| Novel-combo parse exact | {metrics['novel_parse_exact']} | {metrics['novel_total']} |",
              f"| Seen-combo parse exact | {metrics['seen_parse_exact']} | {metrics['seen_total']} |",
              f"| Intent | {metrics['intent']} | {metrics['total']} |",
              f"| Relation | {metrics['relation']} | {metrics['total']} |",
              f"| Structure | {metrics['structure']} | {metrics['total']} |",
              f"| Polarity | {metrics['polarity']} | {metrics['total']} |",
              f"| Arguments bound | {metrics['arguments']} | {metrics['total']} |"]


def _realization_table(lines, title, result):
    lines += ['', f'## {title}', '',
              '| Variant | Seen | Seen total | Novel | Novel total | Overall rate |',
              '|---|---:|---:|---:|---:|---:|']
    for name in ('greedy', 'beam_top_reverse', 'beam_verified', 'beam_oracle'):
        item = result['realization'][name]
        lines.append(
            f"| {name} | {item['seen']} | {item['seen_total']} | "
            f"{item['novel']} | {item['novel_total']} | {item['rate']:.4f} |")


def report(folder, data):
    lines = [f"# NEXUS-112 — {data['status']}", '',
             'Production promotion — none.',
             'Evaluation-only audit of the frozen NEXUS-111R1-recovered checkpoint; no training or parameter updates.',
             f"Source — `{data.get('source_fit_dir')}`"]
    selection_parse = data.get('selection_parse') or {}
    selection_reverse = data.get('selection_reverse') or {}
    lines += [f"Parse checkpoint — step {selection_parse.get('step')}, sha256 `{selection_parse.get('sha256')}`.",
              f"Reverse checkpoint — step {selection_reverse.get('step')}, sha256 `{selection_reverse.get('sha256')}`."]
    suites = data.get('suites', {})
    lexical = suites.get('lexical_unseen')
    if lexical:
        _parse_table(lines, 'Lexical unseen audit — active model parse', lexical['parse_active'])
        _parse_table(lines, 'Lexical unseen audit — frozen Stage-A parser', lexical['parse_teacher'])
        _realization_table(lines, 'Lexical unseen realization', lexical)
        lines += ['', 'This suite uses fresh unseen owner/container/item/quantity words and includes the held-out combination (4 novel rows).']
    contract = suites.get('contract')
    if contract:
        lines += ['', '## Semantic contract audit', '',
                  '| Pair | Expected schema distinct | Observed schema distinct | Left parse | Right parse | Fidelity token | Fidelity preserved |',
                  '|---|---:|---:|---:|---:|---|---:|']
        for record in contract['records']:
            lines.append(
                f"| {record['label']} | {record['expected_schema_distinct']} | "
                f"{record['observed_schema_distinct']} | "
                f"{record['left_parse_exact_teacher']} | {record['right_parse_exact_teacher']} | "
                f"{record['fidelity_token']} | {record['fidelity_preserved']} |")
        lines += ['', f"Contract distinction correct: {contract['schema_distinction_correct']}/{contract['total_pairs']}; "
                      f"realization fidelity tokens preserved: {contract['fidelity_preserved']}/{contract['fidelity_total']}; "
                      f"teacher/active agreement: {contract['teacher_active_agreement']}/{contract['teacher_active_total']}."]
        gap = next((r for r in contract['records'] if r['contrast'] == 'container_type_ask_owner'), None)
        if gap:
            lines += ['', f"**Container-type contract gap:** `{gap['left_text']}` vs `{gap['right_text']}`. "
                          f"Observed schema distinct: {gap['observed_schema_distinct']}; "
                          f"chosen realization: `{gap['chosen_text']}`; "
                          f"fidelity `{gap['fidelity_token']}` preserved: {gap['fidelity_preserved']}. "
                          'The current schema drops the queried container type for @ask_owner.']
    retention = suites.get('retention_in_domain')
    if retention:
        lines += ['', '## In-domain retention audit', '',
                  f"Parse active: {retention['parse_active']['parse_exact']}/{retention['parse_active']['total']}; "
                  f"frozen parser: {retention['parse_teacher']['parse_exact']}/{retention['parse_teacher']['total']}; "
                  f"beam_verified: {retention['realization']['beam_verified']['rate']:.4f}."]
    predicates = suites.get('unseen_predicates')
    if predicates:
        lines += ['', '## Unseen predicate / paraphrase probes', '',
                  f"Parse exact — frozen parser: {predicates['teacher_exact']}/{predicates['total']}; "
                  f"active: {predicates['active_exact']}/{predicates['total']}. "
                  'These probes replace study verbs with unseen predicate words; lexical OOV masking hides them.']
    outside = suites.get('out_of_contract')
    if outside:
        lines += ['', '## Out-of-contract probes (abstention audit)', '',
                  f"Probes: {outside['total']}; abstentions/refusals: {outside['abstentions']}/{outside['total']}; "
                  f"forced predictions: {outside['forced_predictions']}/{outside['total']}; "
                  f"mean minimum factor confidence: {outside['mean_min_confidence']:.4f}; "
                  f"max minimum confidence: {outside['max_min_confidence']:.4f}. "
                  'The current parser has no abstention/unsupported output path.']
    multi = suites.get('multi_frame')
    if multi:
        lines += ['', '## Multi-frame composition audit', '',
                  f"Probes: {multi['total']}; expected frames: {multi['expected_frames']}; "
                  f"max frames returned: {multi['max_frames_returned']}; joint multi-frame capable: {multi['joint_multi_frame_capable']}; "
                  f"oracle-split clause parse exact — frozen parser: {multi['clause_parse_exact_teacher']}/{multi['clause_total']}, "
                  f"active: {multi['clause_parse_exact_active']}/{multi['clause_total']}. "
                  'The current model returns exactly one semantic frame per call.']
    context = suites.get('context')
    if context:
        lines += ['', '## Context / follow-up probes', '',
                  f"Probes: {context['total']}; context interface available: {context['context_interface_available']}; "
                  f"follow-up parse exact — frozen parser: {context['followup_parse_exact_teacher']}/{context['total']}, "
                  f"active: {context['followup_parse_exact_active']}/{context['total']}; "
                  f"context+follow-up parse exact — frozen parser: {context['concatenated_parse_exact_teacher']}/{context['total']}, "
                  f"active: {context['concatenated_parse_exact_active']}/{context['total']}. "
                  'The current model has no multi-turn/anaphora interface; concatenation still yields one frame.']
    verification = data.get('verification', {})
    lines += ['', '## Verification limits', '',
              f"Human audit: {verification.get('human_audit', 'UNAVAILABLE')}. "
              f"External teacher calls: {data.get('teacher_calls', 0)}. "
              f"Internal frozen parser verifier: learned network, not an independent human oracle. "
              f"{verification.get('independence_note', '')}",
              '', 'Promotion remains none; this is a capability-direction audit, not a full legacy-gate evaluation.']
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
                zip.write(path, 'source/NEXUS-112/' + path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--beam', type=int, choices=(4, 8, 16, 32), default=16)
    parser.add_argument('--source-fit-dir', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-112/runs')
    args.out = path
    args.source_fit_dir = args.source_fit_dir.resolve()
    source_training = args.source_fit_dir / 'training.json'
    if not source_training.is_file():
        parser.error(f'Missing source training.json: {source_training}')
    from study091r4 import setup

    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out, True)
    result = dict(version='NEXUS-112', status='EVALUATION_ONLY', promotion='NONE',
                  teacher_calls=0, command=[sys.executable, *sys.argv])
    start = time.monotonic()
    try:
        write(args.out / 'manifest.json',
              dict(version='NEXUS-112', parent_sha256=PARENT_SHA,
                   source={p.name: sha(p) for p in HERE.iterdir()
                           if p.suffix in ('.py', '.md')}))
        write(args.out / 'competencies.json', inventory())
        release, core, base, lexical, family, head = setup(args.device)
        source_run = load(source_training)
        from train111r1 import restore
        selection_parse = source_run['selection_parse']
        selection_reverse = source_run['selection_reverse']
        active, _ = restore(Path(selection_reverse['path']), core,
                            selection_reverse['sha256'])
        teacher, _ = restore(Path(selection_parse['path']), core,
                             selection_parse['sha256'])
        for parameter in teacher.parameters():
            parameter.requires_grad_(False)
        teacher.eval()
        from audit112 import run_audit
        result.update(run_audit(active, teacher, source_run, args.out, args, emit))
        if not core.unchanged():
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
