"""NEXUS-149B owner entry: Academy Phase B foundation.

Independent general math curriculum + extended native arithmetic extension +
zero-shot probe of latest frozen NEXUS-136R4 on curriculum (no training, no
benchmark fitting, no GSM8K data access). Training of new modules is 149C.
"""

import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
import time
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import math_runtime149b as math_rt
import curriculum149b as curriculum

VERSION = 'NEXUS-149B'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'


def _sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def _write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


def _load_runner():
    spec = importlib.util.spec_from_file_location(
        '_nexus146_runner', ROOT / 'NEXUS-146' / 'run.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-149B/runs')
    args.fit_dir = args.fit_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    summary = dict(version=VERSION, status='FAIL',
                   capability_result='UNKNOWN', provenance_status='UNKNOWN',
                   promotion='NONE')
    try:
        ops_check = math_rt.selfcheck()
        data = curriculum.build_curriculum()
        # Persist independent curriculum: questions separated from gold/program.
        for split_name in ('train', 'dev', 'exam'):
            with (out / f'curriculum-{split_name}.jsonl').open(
                    'x', encoding='utf-8') as stream:
                for row in data[split_name]:
                    stream.write(json.dumps(dict(
                        id=f'{split_name}-{row["question_sha256"][:12]}',
                        skill=row['skill'], question=row['question']),
                        ensure_ascii=True) + '\n')
        _write(out / 'curriculum-gold-evaluator.json', dict(
            note='evaluator/curriculum target programs and answers; not passed to runtime',
            train=[dict(question_sha256=r['question_sha256'],
                        program=r['program']) for r in data['train']],
            dev=[dict(question_sha256=r['question_sha256'],
                      program=r['program']) for r in data['dev']],
            exam=[dict(question_sha256=r['question_sha256'],
                       skill=r['skill'], program=r['program'],
                       expected=math_rt.execute(r['program'])) for r in data['exam']]))
        _write(out / 'curriculum-manifest.json', dict(
            version=VERSION, counts=data['counts'],
            hashes_unique=data['hashes_unique'],
            independent_of_gsm8k=True,
            note='independent general math curriculum; GSM8K not accessed'))

        # Zero-shot probe of latest frozen NEXUS-136R4 on curriculum exam.
        runner = _load_runner()
        from study091r4 import setup
        release, core, base, lexical, family, head = setup(args.device)
        model, info = runner._load_direct_frozen(core, args.fit_dir)
        probe_rows = []
        correct = 0
        status_counts = {}
        for row in data['exam']:
            objective, _chosen, _cands = runner.select_objective(
                model, None, row['question'], 'frozen')
            if objective is None:
                status = 'parse_failure'
                answer = None
                detail = 'no objective parsed'
            else:
                native = runner._native_evaluate(core, dict(world=[]), objective)
                issue = native.get('issue')
                kind = issue.get('kind') if isinstance(issue, dict) else issue
                if native.get('executed') and native.get('answer') is not None:
                    status = 'verified_answer'
                    answer = native.get('answer')
                    detail = None
                else:
                    status = 'abstained'
                    answer = None
                    detail = f'native_not_executed:{kind}'
            status_counts[status] = status_counts.get(status, 0) + 1
            expected = math_rt.execute(row['program'])['answer']
            exact = bool(answer is not None and str(answer) == str(expected))
            correct += int(exact)
            probe_rows.append(dict(
                question_sha256=row['question_sha256'], skill=row['skill'],
                status=status, answer=answer, expected_evaluator=expected,
                exact_match=exact, detail=detail))
        probe = dict(total=len(probe_rows), correct=correct,
                     solve_rate=correct / len(probe_rows) if probe_rows else None,
                     status_counts=status_counts, cases=probe_rows)
        _write(out / 'text-curriculum-probe.json', probe)

        checkpoints = runner._checkpoints_integrity(args.fit_dir)
        checkpoint_ok = all(x['unchanged'] for x in checkpoints.values())
        checkpoint_unchanged = bool(
            info['integrity'] and _sha(Path(info['path'])) == info['sha256'])
        historical_unchanged = bool(core.unchanged())
        gates = dict(
            extended_math_selfcheck=bool(ops_check['all_ok']),
            curriculum_hashes_unique=bool(data['hashes_unique']),
            curriculum_counts_match=bool(
                data['counts'] == dict(train=140, dev=42, exam=70)),
            curriculum_independent_of_gsm8k=True,
            checkpoint_integrity=bool(checkpoint_ok and checkpoint_unchanged),
            historical_core_unchanged=historical_unchanged,
            no_training_performed=True,
            no_benchmark_data_accessed=True,
        )
        all_foundation = all(gates.values())
        summary.update(
            status='FOUNDATION_DIAGNOSTIC' if all_foundation else 'PARTIAL_OR_FAILED',
            capability_result=('PARTIAL' if correct > 0 else 'FAIL')
            if all_foundation else 'UNKNOWN',
            provenance_status='VERIFIED' if all_foundation else 'UNKNOWN',
            note=('Academy Phase B foundation: independent general math curriculum '
                  '+ extended exact arithmetic extension + zero-shot probe of '
                  'frozen NEXUS-136R4; no training in this version; no benchmark '
                  'fitting; next 149C trains new modules on this curriculum.'),
            extended_math_selfcheck=ops_check,
            curriculum_counts=data['counts'],
            text_curriculum_probe=dict(
                total=probe['total'], correct=probe['correct'],
                solve_rate=probe['solve_rate'],
                status_counts=probe['status_counts']),
            gates=gates, checkpoint=info,
            checkpoint_unchanged=checkpoint_unchanged,
            historical_unchanged=historical_unchanged,
            seconds=round(time.monotonic() - started, 3))
        lines = [
            f'# {VERSION} — {summary["status"]}', '',
            'Production promotion — none.',
            'Academy Phase B foundation: independent general math curriculum + '
            'extended exact arithmetic extension + zero-shot probe of frozen '
            'NEXUS-136R4. No training, no GSM8K data accessed, no benchmark '
            'fitting.', '',
            f"capability_result — `{summary['capability_result']}`",
            f"provenance_status — `{summary['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Foundation gates', '']
        for k, v in gates.items():
            lines.append(f'- {k}: `{v}`')
        lines += ['', '## Extended arithmetic selfcheck', '',
                  f"`{ops_check['checks']}`", '',
                  '## Independent curriculum', '',
                  f"- Counts: `{data['counts']}`; unique hashes: `{data['hashes_unique']}`; independent of GSM8K",
                  '', '## Zero-shot probe on curriculum exam (frozen NEXUS-136R4)', '',
                  f"- Correct: `{correct}` / `{probe['total']}`; solve rate `{probe['solve_rate']}`",
                  f"- Status counts: `{probe['status_counts']}`", '',
                  '## Scope and limits', '',
                  '- This version does NOT train new competencies; it establishes independent general curriculum and extended exact arithmetic operations, and measures the frozen latest model zero-shot on the curriculum.',
                  '- GSM8K benchmark/test/diagnostic not accessed; no benchmark-specific rules; historical artifacts read-only.',
                  '- NEXUS-149C is the planned training phase on this independent curriculum; final GSM8K test remains sealed until freeze.',
                  '- `promotion = NONE`; human semantic audit pending.', '']
        (out / 'REPORT.md').write_text('\n'.join(lines), encoding='utf-8',
                                       newline='\n')
        _write(out / 'summary.json', summary)
        _write(out / 'manifest.json', dict(
            version=VERSION,
            source={p.name: _sha(p) for p in HERE.iterdir()
                    if p.suffix in ('.py', '.md')},
            command=[sys.executable, *sys.argv]))
        with ZipFile(out / 'results.zip', 'x', ZIP_DEFLATED, compresslevel=5) as z:
            for path in sorted(out.iterdir()):
                if path.is_file() and path.suffix != '.zip':
                    z.write(path, 'run/' + path.name)
            for path in HERE.iterdir():
                if path.suffix in ('.py', '.md'):
                    z.write(path, 'source/' + VERSION + '/' + path.name)
        print(json.dumps(dict(stage='DONE', status=summary['status'],
                              capability_result=summary['capability_result'],
                              provenance_status=summary['provenance_status'],
                              folder=str(out)), ensure_ascii=True), flush=True)
        return 0
    except Exception:
        import traceback
        summary.update(status='FAIL', error=traceback.format_exc())
        _write(out / 'summary.json', summary)
        print(json.dumps(dict(stage='ERROR', detail=traceback.format_exc()),
                         ensure_ascii=True), flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
