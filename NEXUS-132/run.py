"""NEXUS-132 owner entry: Semantic Contract v3 fine-grained relations.

Fresh contract-v3 model (128x2 factorized transducer, trained from scratch)
with eight explicitly represented relations.  Staged parse -> reverse
training; sealed cold exam; independent relation contrast probes; human audit
CSV is produced with pending labels.  Loss/gradient are optimization telemetry
only, never competence evidence.  No external LLM; frozen historical core is
checked unchanged; promotion remains NONE.
"""

import argparse
import gc
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[1:1] = [str(ROOT / name) for name in (
    'NEXUS-132', 'NEXUS-118R1', 'NEXUS-118', 'NEXUS-117R2', 'NEXUS-117R1',
    'NEXUS-117', 'NEXUS-116R1', 'NEXUS-116', 'NEXUS-115', 'NEXUS-114R1',
    'NEXUS-114', 'NEXUS-113R1', 'NEXUS-113', 'NEXUS-112', 'NEXUS-111R1',
    'NEXUS-111', 'NEXUS-110', 'NEXUS-109R1', 'NEXUS-109', 'NEXUS-108R1',
    'NEXUS-108', 'NEXUS-107R2', 'NEXUS-107R1', 'NEXUS-107', 'NEXUS-106',
    'NEXUS-105R1', 'NEXUS-105', 'NEXUS-100R1', 'NEXUS-100', 'NEXUS-099',
    'NEXUS-098', 'NEXUS-097R1', 'NEXUS-097', 'NEXUS-096R1', 'NEXUS-096',
    'NEXUS-095R1', 'NEXUS-095', 'NEXUS-094R2', 'NEXUS-094R1', 'NEXUS-094',
    'NEXUS-093', 'NEXUS-092R1', 'NEXUS-092', 'NEXUS-091R4', 'NEXUS-091R3',
    'NEXUS-091R2', 'NEXUS-081R1', 'NEXUS-081', 'NEXUS-090R4', 'NEXUS-090R3',
    'NEXUS-090R2', 'NEXUS-090R1', 'NEXUS-090', 'NEXUS-088', 'NEXUS-087',
    'NEXUS-086R2', 'NEXUS-086R1', 'NEXUS-086', 'NEXUS-085', 'NEXUS-083R2-E',
    'NEXUS-080-C-R3', '')]
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

from cognition094 import PARENT_SHA, inventory
from corpus091r3 import load, sha, write


VERSION = 'NEXUS-132'
REUSED_FILES = (
    ROOT / 'NEXUS-110/model110.py',
    ROOT / 'NEXUS-110/corpus110.py',
    ROOT / 'NEXUS-093/language093.py',
    ROOT / 'NEXUS-091R4/study091r4.py',
    ROOT / 'NEXUS-094/cognition094.py',
)


def log(folder, display):
    def emit(stage, **fields):
        line = json.dumps(dict(stage=stage, **fields), ensure_ascii=True,
                          allow_nan=False)
        with (folder / 'diagnostics.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(line + '\n')
        if display:
            print(line, flush=True)
    return emit


def _parse_table(lines, title, metrics):
    if not metrics:
        return
    lines += ['', f'## {title}', '',
              f"Encoder: `{metrics.get('encoder')}`.", '',
              '| Metric | Value | Total |', '|---|---:|---:|',
              f"| Parse exact | {metrics['parse_exact']} | {metrics['total']} |",
              f"| Novel-combo parse exact | {metrics['novel_parse_exact']} | {metrics['novel_total']} |",
              f"| Seen-combo parse exact | {metrics['seen_parse_exact']} | {metrics['seen_total']} |",
              f"| Intent | {metrics['intent']} | {metrics['total']} |",
              f"| Relation | {metrics['relation']} | {metrics['total']} |",
              f"| Structure | {metrics['structure']} | {metrics['total']} |",
              f"| Polarity | {metrics['polarity']} | {metrics['total']} |",
              f"| Constraints exact | {metrics['constraints_exact']} | {metrics['total']} |",
              f"| Arguments bound | {metrics['arguments']} | {metrics['total']} |"]
    by_relation = metrics.get('by_relation') or {}
    if by_relation:
        lines += ['', f'### {title} by relation', '',
                  '| Relation | Parse exact | Total | Relation label correct |',
                  '|---|---:|---:|---:|']
        for relation, item in sorted(by_relation.items()):
            lines.append(
                f"| {relation} | {item['parse_exact']} | {item['total']} | "
                f"{item['relation_correct']} |")


def _realization_table(lines, title, buckets, verifier=None):
    if not buckets:
        return
    lines += ['', f'## {title}', '',
              '| Variant | Seen | Seen total | Novel | Novel total | Overall rate |',
              '|---|---:|---:|---:|---:|---:|']
    for name in ('greedy', 'greedy_lexeme', 'greedy_exact_text',
                 'beam_top_reverse', 'beam_verified',
                 'beam_lexeme_verified', 'beam_oracle'):
        item = buckets.get(name)
        if not item:
            continue
        lines.append(
            f"| {name} | {item['seen']} | {item['seen_total']} | "
            f"{item['novel']} | {item['novel_total']} | {item['rate']:.4f} |")
    if verifier:
        lines += ['', f'Parser verifier for composition: `{verifier}`.']


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Semantic Contract v3 fresh transducer: eight explicit fine-grained relations; '
             'new corpus and model trained from scratch; no v2 weights loaded.',
             'Loss/gradient are optimization telemetry only; behavior, relation preservation, '
             'lexeme preservation, composition and causal controls are the evidence.',
             f"Teacher calls — {data.get('teacher_calls', 0)}; promotion — `{data.get('promotion', 'NONE')}`.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    lines += ['## Contract v3 scope', '',
              '- Relations: `@ownership`, `@keeping`, `@contact`, `@holding`, '
              '`@containment`, `@storage`, `@housing`, `@enclosure`.',
              '- Every template expresses the relation through the predicate verb; v2 verbless templates are absent.',
              '- Held-out combination: `(@ask_owner, @enclosure, @which_entity, @negative)`.',
              '- Structured parser input mask hides open-class arguments/constraints and preserves function words and the predicate verb.',
              '- Fresh dev/exam role, constraint and quantity vocabularies; no overlap with study surfaces.',
              '- Human semantic audit labels are pending in `semantic-preservation-human-audit.csv`.', '']
    selection_parse = data.get('selection_parse') or {}
    selection_reverse = data.get('selection_reverse') or {}
    if selection_parse or selection_reverse:
        lines += ['## Selected checkpoints (behavioral dev selection)',
                  f"- Parse selection step: `{selection_parse.get('step')}`.",
                  f"- Reverse selection step: `{selection_reverse.get('step')}`.",
                  '- Selection does not use loss/gradient.', '']
    _parse_table(lines, 'Active parse (structural mask, primary)', data.get('parse_active'))
    _parse_table(lines, 'Active parse (study-entity mask diagnostic)', data.get('parse_active_entity'))
    _parse_table(lines, 'Frozen Stage-A parse anchor', data.get('parse_anchor'))
    _realization_table(lines, 'Sealed exam realization (frozen anchor verifier)',
                       data.get('realization'), data.get('realization_verifier'))
    contrast = data.get('contrast') or {}
    if contrast:
        lines += ['', '## Relation contrast probes', '',
                  f"- Probes: `{contrast['total']}`; relation pairs: `{contrast['pair_total']}`.",
                  f"- Parser exact (active/anchor): `{contrast['active_parser_exact']}` / `{contrast['anchor_parser_exact']}`.",
                  f"- Greedy parse exact (active/anchor): `{contrast['greedy_active_parse_exact']}` / `{contrast['greedy_anchor_parse_exact']}`.",
                  f"- Greedy lexeme preserved: `{contrast['greedy_lexeme_preserved']}`; greedy exact text: `{contrast['greedy_exact_text']}`.",
                  f"- Beam lexeme-verified any: `{contrast['beam_lexeme_verified_any']}`.",
                  f"- Pairs: active parser both exact `{contrast['pairs_active_both_exact']}`; anchor parser both exact `{contrast['pairs_anchor_both_exact']}`; "
                  f"active distinct `{contrast['pairs_active_distinct']}`; anchor distinct `{contrast['pairs_anchor_distinct']}`; "
                  f"greedy both lexeme `{contrast['pairs_greedy_both_lexeme']}`; beam both lexeme `{contrast['pairs_beam_both_lexeme']}`.",
                  '', '| Pair | Left/right relation | Parser both exact (anchor) | Parser distinct (anchor) | Greedy left | Greedy right | Greedy both lexeme |',
                  '|---|---|---:|---:|---|---|---:|']
        for pair in data.get('contrast_pairs') or []:
            lines.append(
                f"| {pair['label']} | {pair['left_relation']}/{pair['right_relation']} | "
                f"{pair['anchor_parser_both_exact']} | {pair['parser_anchor_distinct']} | "
                f"`{pair['greedy_left_text']}` | `{pair['greedy_right_text']}` | "
                f"{pair['greedy_both_lexeme_preserved']} |")
    if data.get('human_audit_file'):
        lines += ['', '## Human audit', '',
                  f"- Sheet: `{data['human_audit_file']}`; independent human labels remain pending.", '']
    if data.get('gates'):
        lines += ['', '## Diagnostic gates', '', f"`{data['gates']}`", '']
    lines += ['## Scope and limits', '',
              '- Synthetic contract-v3 domain; not general language.',
              '- This is a new contract-version diagnostic, not promotion; old NEXUS-115/116R1 artifacts remain frozen read-only.',
              '- No external LLM, no phrase-to-answer lookup, no hidden symbolic solver replacing the learned transducer.',
              '- Loss/gradient are not used as competence evidence or selection criteria.',
              '- HRL Frontier authority is untouched; this component experiment does not substitute for HRL evidence access.',
              '- Human semantic audit labels are not yet available; promotion remains `NONE`.', '']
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
                zip.write(path, 'source/' + VERSION + '/' + path.name)
        for path in REUSED_FILES:
            if path.is_file():
                zip.write(path, 'source/' + VERSION + '/reused/' + path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('all', 'exam'), default='all')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--updates', type=int, choices=(128, 256, 512, 1024),
                        default=512)
    parser.add_argument('--beam', type=int, choices=(4, 8, 16, 32), default=16)
    parser.add_argument('--seed', type=int, default=132031)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--prepared', type=Path)
    parser.add_argument('--fit-dir', type=Path)
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-132/runs')
    args.out = path
    for key in ('prepared', 'fit_dir'):
        item = getattr(args, key)
        if item is not None:
            setattr(args, key, item.resolve())
    if args.mode == 'exam' and (args.fit_dir is None or args.prepared is None):
        parser.error('exam mode requires --fit-dir and --prepared')
    from study091r4 import setup

    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out, True)
    result = dict(version=VERSION, status='FAIL', promotion='NONE',
                  teacher_calls=0, command=[sys.executable, *sys.argv])
    start = time.monotonic()
    try:
        write(args.out / 'manifest.json',
              dict(version=VERSION, parent_sha256=PARENT_SHA,
                   source={p.name: sha(p) for p in HERE.iterdir()
                           if p.suffix in ('.py', '.md')},
                   reused_source={str(p.relative_to(ROOT)): sha(p)
                                  for p in REUSED_FILES if p.is_file()}))
        release, core, base, lexical, family, head = setup(args.device)
        if args.mode == 'all':
            write(args.out / 'competencies.json', inventory())
            prepared = args.prepared or (args.out / 'prepared')
            if not args.prepared:
                from lessons132 import prepare
                prepare(prepared)
            from train132 import fit
            result.update(fit(core, args.out, prepared, args, emit))
            write(args.out / 'training.json', result)
            del release, core, base, lexical, family, head
            gc.collect()
            import torch
            if args.device == 'cuda':
                torch.cuda.empty_cache()
            cold = args.out / 'cold-exam'
            command = [
                sys.executable, '-u', '-B', str(HERE / 'run.py'),
                '--mode', 'exam', '--device', args.device,
                '--beam', str(args.beam), '--fit-dir', str(args.out),
                '--prepared', str(prepared), '--out', str(cold), '--child',
            ]
            proc = subprocess.run(command, cwd=ROOT, check=False)
            if (cold / 'summary.json').is_file():
                result.update({key: value for key, value
                               in load(cold / 'summary.json').items()
                               if key != 'command'})
            result['cold_command'] = command
            if proc.returncode:
                raise RuntimeError(f'Cold examination failed. See {cold}')
        else:
            from exam132 import examine
            result.update(examine(release, core, base, lexical, family, head,
                                  args.out, args.fit_dir, args.prepared, emit,
                                  args.beam))
    except Exception:
        result.update(status='FAIL', error=traceback.format_exc())
        emit('ERROR', detail=result['error'])
    result['seconds'] = time.monotonic() - start
    write(args.out / 'summary.json', result)
    report(args.out, result)
    emit('DONE', status=result['status'], folder=str(args.out))
    if not args.child:
        archive(args.out)
    return int('error' in result)


if __name__ == '__main__':
    raise SystemExit(main())
