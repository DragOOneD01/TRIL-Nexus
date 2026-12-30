"""NEXUS-148B owner entry: GSM8K zero-shot diagnostic baseline.

No training, no external LLM, no benchmark-specific solver, no test split
opened. Train split is read/downloaded with provenance; deterministic
hash-selected diagnostic subset goes to existing TRIL routes; evaluator gold
stays in separate file; results published honestly as development stage.
"""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.request import Request, urlopen
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import data148b


VERSION = 'NEXUS-148B'


def _write_json(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


def _get_train(args, out):
    meta = dict(source_url=data148b.TRAIN_URL, test_split_accessed=False)
    if args.data:
        data = Path(args.data).resolve().read_bytes()
        meta.update(mode='local_file', local_path=str(args.data), bytes=len(data),
                    sha256=data148b.sha256_bytes(data),
                    fetched_at=None)
        return data, meta
    if not args.allow_download:
        raise ValueError('provide --data or --allow-download')
    target = out / 'data'
    target.mkdir(parents=True, exist_ok=False)
    request = Request(data148b.TRAIN_URL, headers={
        'User-Agent': 'TRIL-Nexus/0.148B (benchmark baseline research)',
        'Accept': 'application/jsonl, text/plain'})
    started = time.monotonic()
    with urlopen(request, timeout=30) as response:
        data = response.read(20 * 1024 * 1024 + 1)
    if len(data) > 20 * 1024 * 1024:
        raise ValueError('train file too large')
    (target / 'train.jsonl').write_bytes(data)
    meta.update(mode='download', bytes=len(data),
                sha256=data148b.sha256_bytes(data),
                fetched_at=datetime.now(timezone.utc).isoformat(),
                seconds=round(time.monotonic() - started, 3))
    return data, meta


def _score_route(answers, selected):
    by_id = {row['id']: row for row in answers}
    gold_by_id = {row['id']: data148b.parse_gold(row['gold_raw'])
                  for row in selected}
    cases = []
    for row in selected:
        ans = by_id.get(row['id']) or dict(
            id=row['id'], status='route_error', answer=None,
            detail='missing answer row', latency_seconds=None,
            peak_ram_bytes=None, peak_vram_bytes=None)
        gold = gold_by_id[row['id']]
        route_answer = data148b.normalize_answer(ans.get('answer'))
        exact = bool(gold is not None and route_answer is not None
                     and route_answer == gold)
        cases.append(dict(
            id=row['id'], question_sha256=row['question_sha256'],
            status=ans.get('status'), detail=ans.get('detail'),
            route_answer=route_answer,
            evaluator_gold=gold,
            exact_match=exact,
            latency_seconds=ans.get('latency_seconds'),
            peak_ram_bytes=ans.get('peak_ram_bytes'),
            peak_vram_bytes=ans.get('peak_vram_bytes')))
    total = len(cases)
    correct = sum(1 for c in cases if c['exact_match'])
    answered = sum(1 for c in cases if c['status'] == 'verified_answer')
    status_counts = {}
    for case in cases:
        status_counts[case['status']] = status_counts.get(case['status'], 0) + 1
    latencies = [c['latency_seconds'] for c in cases
                 if c['latency_seconds'] is not None]
    ram = [c['peak_ram_bytes'] for c in cases if c['peak_ram_bytes'] is not None]
    vram = [c['peak_vram_bytes'] for c in cases if c['peak_vram_bytes'] is not None]
    return dict(
        total=total, correct=correct, solve_rate=(correct / total if total else None),
        wilson_95=data148b.wilson(correct, total),
        answered=answered,
        abstained=status_counts.get('abstained', 0),
        parse_failure=status_counts.get('parse_failure', 0),
        route_error=status_counts.get('route_error', 0),
        abstention_rate=((total - answered) / total if total else None),
        status_counts=status_counts,
        latency_seconds=dict(
            total=round(sum(latencies), 3) if latencies else None,
            mean=round(sum(latencies) / len(latencies), 4) if latencies else None,
            max=max(latencies) if latencies else None),
        peak_ram_bytes=max(ram) if ram else None,
        peak_vram_bytes=max(vram) if vram else None,
        cases=cases)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--data', type=Path,
                        help='local official GSM8K train.jsonl')
    parser.add_argument('--allow-download', action='store_true',
                        help='allow one fixed HTTPS GET of official GSM8K train.jsonl')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--fit-dir', type=Path,
                        default=ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1')
    parser.add_argument('--routes', default='nexus136r4,nexus090r4')
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-148B/runs')
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    try:
        raw, data_meta = _get_train(args, out)
        rows = data148b.parse_rows(raw)
        if len(rows) != data148b.EXPECTED_TRAIN_ROWS:
            raise ValueError(
                f'expected {data148b.EXPECTED_TRAIN_ROWS} train rows, got {len(rows)}')
        selected = data148b.select_diagnostic(rows)
        # Runtime questions file: ONLY id/question (no gold/answer).
        with (out / 'questions.jsonl').open('x', encoding='utf-8') as stream:
            for row in selected:
                stream.write(json.dumps(dict(
                    id=row['id'], question=row['question']),
                    ensure_ascii=True) + '\n')
        _write_json(out / 'evaluator-gold.json', dict(
            note='EVALUATOR-ONLY: never passed to runtime routes',
            cases=[dict(id=r['id'], question_sha256=r['question_sha256'],
                        gold_raw=r['gold_raw'],
                        gold=data148b.parse_gold(r['gold_raw']))
                   for r in selected]))
        _write_json(out / 'diagnostic-manifest.json', dict(
            version=VERSION, selection_rule=(
                'official train split; sort by sha256(question); first '
                f'{data148b.DIAGNOSTIC_COUNT} rows; excluded from future training'),
            train_rows=len(rows), diagnostic_count=len(selected),
            selected_question_sha256=[r['question_sha256'] for r in selected],
            test_split_accessed=False))
        # Verify runtime questions file has no gold/answer keys.
        question_keys = set()
        with (out / 'questions.jsonl').open(encoding='utf-8') as stream:
            for line in stream:
                question_keys.update(json.loads(line).keys())
        no_gold_in_questions = question_keys <= {'id', 'question'}
        routes_requested = [r.strip() for r in args.routes.split(',') if r.strip()]
        route_results = {}
        route_metas = {}
        for route in routes_requested:
            route_dir = out / 'routes' / route
            command = [
                sys.executable, '-u', '-B', str(HERE / 'route148b.py'),
                '--route', route,
                '--questions', str(out / 'questions.jsonl'),
                '--out', str(route_dir),
                '--device', args.device,
                '--fit-dir', str(args.fit_dir.resolve()),
            ]
            proc = subprocess.run(command, cwd=ROOT, check=False)
            answers = []
            if (route_dir / 'answers.jsonl').is_file():
                with (route_dir / 'answers.jsonl').open(encoding='utf-8') as stream:
                    answers = [json.loads(line) for line in stream if line.strip()]
            meta_path = route_dir / 'route-meta.json'
            meta = json.loads(meta_path.read_text(encoding='utf-8')) if meta_path.is_file() else dict(status='route_error')
            meta['returncode'] = proc.returncode
            route_metas[route] = meta
            route_results[route] = _score_route(answers, selected)
            _write_json(out / f'results-{route}.json', route_results[route])
            print(json.dumps(dict(
                stage='ROUTE', route=route, meta=meta,
                correct=route_results[route]['correct'],
                total=route_results[route]['total'],
                solve_rate=route_results[route]['solve_rate'],
                abstention_rate=route_results[route]['abstention_rate']),
                ensure_ascii=True), flush=True)
        gates = dict(
            train_rows_exact=bool(len(rows) == data148b.EXPECTED_TRAIN_ROWS),
            dataset_sha_recorded=bool(data_meta.get('sha256')),
            diagnostic_count_exact=bool(len(selected) == data148b.DIAGNOSTIC_COUNT),
            no_gold_in_runtime_questions=bool(no_gold_in_questions),
            test_split_not_accessed=bool(data_meta.get('test_split_accessed') is False),
            all_routes_attempted=bool(set(route_results) == set(routes_requested)
                                      and route_results),
            no_training_performed=True,
            no_external_llm=True,
        )
        all_completed = all(
            (route_metas.get(r) or {}).get('status') == 'completed'
            for r in routes_requested)
        any_correct = any(row['correct'] > 0 for row in route_results.values())
        capability_result = ('PARTIAL' if any_correct else 'FAIL') if all_completed else 'BLOCKED'
        provenance_ok = bool(
            data_meta.get('sha256') and len(rows) == data148b.EXPECTED_TRAIN_ROWS
            and len(selected) == data148b.DIAGNOSTIC_COUNT
            and no_gold_in_questions)
        summary = dict(
            version=VERSION, status='BASELINE_DIAGNOSTIC',
            capability_result=capability_result,
            provenance_status='VERIFIED' if provenance_ok else 'UNKNOWN',
            promotion='NONE',
            note=('Zero-shot GSM8K diagnostic baseline; no training; no test '
                  'split; results are a development-stage snapshot, not a '
                  'promotion claim. Low/zero scores are valid findings.'),
            dataset=data_meta, diagnostic_count=len(selected),
            gates=gates, route_metas=route_metas,
            routes={route: {k: v for k, v in result.items() if k != 'cases'}
                    for route, result in route_results.items()},
            route_case_files={route: f'results-{route}.json'
                              for route in route_results},
            seconds=round(time.monotonic() - started, 3))
        _write_json(out / 'diagnostic-results.json', route_results)
        _write_json(out / 'summary.json', summary)
        lines = [
            f'# {VERSION} — BASELINE_DIAGNOSTIC', '',
            'Production promotion — none.',
            'GSM8K zero-shot diagnostic baseline (official train subset; test '
            'split untouched; no training; no external LLM; no internet at '
            'evaluation; no benchmark-specific solver).', '',
            f"capability_result — `{capability_result}`",
            f"provenance_status — `{summary['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Dataset and split', '',
            f"- Mode: `{data_meta.get('mode')}`; SHA-256: `{data_meta.get('sha256')}`",
            f"- Train rows: `{len(rows)}`; diagnostic rows: `{len(selected)}`; "
            f"selection: `{data148b.DIAGNOSTIC_COUNT}` hash-first from official train; test split accessed: `False`",
            '', '## Routes', '']
        for route in routes_requested:
            result = route_results.get(route) or {}
            meta = route_metas.get(route) or {}
            lines += [f'### {route}', '',
                      f"- Route status: `{meta.get('status')}`; return code `{meta.get('returncode')}`",
                      f"- Correct: `{result.get('correct')}` / `{result.get('total')}`; solve rate `{result.get('solve_rate')}`; Wilson 95% `{result.get('wilson_95')}`",
                      f"- Answered: `{result.get('answered')}`; abstained/parse failures/route errors: `{result.get('status_counts')}`",
                      f"- Latency: `{result.get('latency_seconds')}`; peak RAM: `{result.get('peak_ram_bytes')}`; peak VRAM: `{result.get('peak_vram_bytes')}`", '']
        lines += ['## Interpretation', '',
                  '- These are development-stage zero-shot baseline numbers, not a promotion threshold or final capability verdict.',
                  '- TRIL currently has no integrated general GSM8K solver; the value of this run is the authentic starting point and the failure taxonomy (parse/abstention/unsupported), not a high percentage.',
                  '- Academy must train general competencies from independent material, not GSM8K test answers and not benchmark-specific rules; the diagnosis subset is excluded from future training.',
                  '- GSM8K official license: verify upstream LICENSE (reported MIT) and preserve attribution; no dataset is redistributed by this script beyond the owner-run cache.',
                  '', '## Gates', '']
        for key, value in gates.items():
            lines.append(f'- {key}: `{value}`')
        lines.append('')
        (out / 'REPORT.md').write_text('\n'.join(lines), encoding='utf-8',
                                       newline='\n')
        _write_json(out / 'manifest.json', dict(
            version=VERSION,
            source={p.name: data148b.sha256_bytes(p.read_bytes())
                    for p in HERE.iterdir() if p.suffix in ('.py', '.md')},
            command=[sys.executable, *sys.argv]))
        with ZipFile(out / 'results.zip', 'x', ZIP_DEFLATED, compresslevel=5) as z:
            for path in sorted(out.rglob('*')):
                if path.is_file() and path.suffix != '.zip':
                    z.write(path, 'run/' + path.relative_to(out).as_posix())
            for path in HERE.iterdir():
                if path.suffix in ('.py', '.md'):
                    z.write(path, 'source/' + VERSION + '/' + path.name)
        print(json.dumps(dict(stage='DONE', status=summary['status'],
                              capability_result=capability_result,
                              provenance_status=summary['provenance_status'],
                              folder=str(out)), ensure_ascii=True), flush=True)
        return 0
    except Exception as exc:
        import traceback
        summary = dict(version=VERSION, status='FAIL',
                       capability_result='BLOCKED', provenance_status='UNKNOWN',
                       promotion='NONE', error=traceback.format_exc())
        _write_json(out / 'summary.json', summary)
        print(json.dumps(dict(stage='ERROR', detail=str(exc)), ensure_ascii=True),
              flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
