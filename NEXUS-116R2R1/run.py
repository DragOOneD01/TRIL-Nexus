"""NEXUS-116R2R1 evaluation-only strict/schema/human audit (fixed)."""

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
    'NEXUS-116R2R1', 'NEXUS-116R2', 'NEXUS-116R1', 'NEXUS-116', 'NEXUS-115',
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


def report(folder, data):
    lines = [f"# NEXUS-116R2R1 — {data['status']}", '',
             'Production promotion — none.',
             'Evaluation-only audit of the frozen NEXUS-116R1 checkpoint; zero neural updates; strict metric preserved unchanged.',
             f"Source fit dir — `{data.get('source_fit_dir')}`.",
             f"Core unchanged — `{data.get('core_unchanged')}`; external teacher calls — {data.get('teacher_calls', 0)}.",
             'Human audit — **PENDING** (`human-audit.json` / `human-audit.csv`).']
    audit = data.get('audit') or {}
    strict = audit.get('strict_metric_unchanged') or {}
    schema = audit.get('schema_oracle_metric') or {}
    if strict:
        lines += ['', '## Strict metric (original, unchanged)', '',
                  '| Bucket | Strict faithful | Total | Rate |',
                  '|---|---:|---:|---:|',
                  f"| Seen | {strict.get('seen')} | {strict.get('seen_total')} | {strict.get('seen_rate'):.4f} |",
                  f"| Novel | {strict.get('novel')} | {strict.get('novel_total')} | {strict.get('novel_rate'):.4f} |",
                  f"| Overall | {strict.get('seen', 0) + strict.get('novel', 0)} | {strict.get('total')} | {strict.get('rate'):.4f} |"]
    if schema:
        lines += ['', '## Independent schema-oracle metric (evaluation-only)', '',
                  '| Bucket | Schema faithful | Total | Rate |',
                  '|---|---:|---:|---:|',
                  f"| Seen | {schema.get('seen')} | {schema.get('seen_total')} | {schema.get('seen_rate'):.4f} |",
                  f"| Novel | {schema.get('novel')} | {schema.get('novel_total')} | {schema.get('novel_rate'):.4f} |",
                  f"| Overall | {schema.get('seen', 0) + schema.get('novel', 0)} | {schema.get('total')} | {schema.get('rate'):.4f} |"]
    rejected_ok = audit.get('strict_rejected_but_schema_ok') or {}
    if rejected_ok:
        lines += ['', f"Strict-rejected but schema-ok: seen {rejected_ok.get('seen')}, novel {rejected_ok.get('novel')}. "
                      'The strict metric is **not** replaced by this oracle.']
    contrast = audit.get('contrast_suite') or {}
    if contrast:
        lines += ['', '## Semantic contrast suite', '',
                  f"Passed: {contrast.get('passed')}/{contrast.get('total')}; failed: {contrast.get('failed')}."]
        if contrast.get('failed'):
            lines += ['', '| Failed contrast | Candidate | Expected | Observed |', '|---|---|---:|---:|']
            for item in contrast.get('results', []):
                if not item['passed']:
                    lines.append(
                        f"| {item['id']} | {item['candidate']} | {item['expected']} | {item['observed']} |")
    counts = audit.get('counts') or {}
    if counts:
        lines += ['', '## Audit sheet', '',
                  f"Items prepared: {counts.get('total_audit_items')} "
                  f"(novel {counts.get('novel')}, seen rejected by strict {counts.get('seen_rejected')}, "
                  f"novel failures {counts.get('novel_failures')})."]
    novel_items = audit.get('novel_items') or []
    if novel_items:
        lines += ['', '### Novel candidates (all 8)', '',
                  '| ID | Gold | Selected candidate | Strict | Schema | Frame mismatch |',
                  '|---|---|---|---:|---:|---:|']
        for item in novel_items:
            lines.append(
                f"| {item['audit_id']} | {item['gold_text']} | {item['candidate_text']} | "
                f"{item['strict_faithful']} | {item['schema_faithful']} | {item['frame_mismatch']} |")
    seen_rejected = audit.get('seen_rejected_items') or []
    if seen_rejected:
        lines += ['', f'### Seen rows rejected by strict metric ({len(seen_rejected)})', '',
                  '| ID | Gold | Candidate | Frame mismatch | Schema oracle |',
                  '|---|---|---|---:|---:|']
        for item in seen_rejected:
            lines.append(
                f"| {item['audit_id']} | {item['gold_text']} | {item['candidate_text']} | "
                f"{item['frame_mismatch']} | {item['schema_faithful']} |")
    failures = audit.get('novel_failure_details') or []
    if failures:
        lines += ['', '### Novel failure analysis', '']
        for failure in failures:
            item = failure['item']
            lines.append(f"- **{item['audit_id']}**: gold `{item['gold_text']}`, selected `{item['candidate_text']}` (strict={item['strict_faithful']}, schema={item['schema_faithful']}).")
            for cand in failure['candidates'][:8]:
                lines.append(
                    f"  - score={cand['score']:.4f}, exact={cand['exact']}, "
                    f"frame_mismatch={cand['frame_mismatch']}, path={cand['path']}: `{cand['text']}`")
    lines += ['', '## Human audit', '',
              'Human review is pending on all 8 novel candidates and all 49 seen rows rejected by the strict metric. '
              'Fill `human_label` with ACCEPT/REJECT and `human_notes` in `human-audit.json` or edit `human-audit.csv`. '
              'The authored schema oracle is an evaluation-only test oracle for this synthetic corpus, not human adjudication.',
              '', 'Promotion remains none.']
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
                zip.write(path, 'source/NEXUS-116R2R1/' + path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--beam', type=int, choices=(4, 8, 16, 32), default=16)
    parser.add_argument('--source-fit-dir', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-116R2R1/runs')
    args.out = path
    args.source_fit_dir = args.source_fit_dir.resolve()
    source_training = args.source_fit_dir / 'training.json'
    if not source_training.is_file():
        parser.error(f'Missing source training.json: {source_training}')
    from study091r4 import setup

    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out, True)
    result = dict(version='NEXUS-116R2R1', status='FAIL', promotion='NONE',
                  teacher_calls=0, source_fit_dir=str(args.source_fit_dir),
                  command=[sys.executable, *sys.argv])
    start = time.monotonic()
    try:
        write(args.out / 'manifest.json',
              dict(version='NEXUS-116R2R1', parent_sha256=PARENT_SHA,
                   source={p.name: sha(p) for p in HERE.iterdir()
                           if p.suffix in ('.py', '.md')}))
        write(args.out / 'competencies.json', inventory())
        release, core, base, lexical, family, head = setup(args.device)
        source_run = load(source_training)
        prepared = args.source_fit_dir / 'prepared'
        exam_file = prepared / 'exam.json'
        if sha(exam_file) != source_run.get('exam'):
            raise ValueError('Source exam hash mismatch')
        rows = load(exam_file)
        study_combos = {tuple(item) for item in source_run['study_combos']}
        selection = source_run['selection']
        from train116r1 import restore
        model, _ = restore(Path(selection['path']), core, selection['sha256'])
        model.eval()
        emit('AUDIT_START', rows=len(rows), selection_step=selection['step'],
             selection_sha256=selection['sha256'])
        from audit116r2r1 import run_audit
        audit = run_audit(model, rows, study_combos, source_run, args.beam, args.out)
        emit('AUDIT_STRICT', strict=audit['strict_metric_unchanged'],
             expected=audit.get('expected_from_source'))
        emit('AUDIT_SCHEMA', schema=audit['schema_oracle_metric'],
             rejected_schema_ok=audit['strict_rejected_but_schema_ok'])
        emit('AUDIT_CONTRAST', passed=audit['contrast_suite']['passed'],
             total=audit['contrast_suite']['total'],
             failed=audit['contrast_suite']['failed'])
        emit('AUDIT_COUNTS', **audit['counts'])
        result.update(
            status='EVALUATION_ONLY', audit=audit,
            strict_metric=audit['strict_metric_unchanged'],
            schema_oracle_metric=audit['schema_oracle_metric'],
            contrast_suite=audit['contrast_suite'],
            audit_counts=audit['counts'],
            selection=selection,
            human_audit='PENDING')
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
