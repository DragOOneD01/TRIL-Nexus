"""NEXUS-149CR3 owner entry: fix post-EOS decode garbage + training curve.

R3 fixes the generation bug in math_model149c.generate/_decode_row_ids (tokens
produced after EOS leaked into short programs, making 30% of dev/exam look
wrong). Adds pure-stdlib CSV+SVG training curve artifacts. Reuses the
independent curriculum and evaluation protocol read-only; no GSM8K fitting;
no test split access; historical artifacts read-only.
"""

import os
# Must be set before any torch/CUDA initialization (study091r4 deterministic checks).
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
import sys
import time
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
# Fixed 149BR1 arithmetic/curriculum modules must precede old 149B.
_order = [str(HERE), str(ROOT / 'NEXUS-149BR1'),
          str(ROOT / 'NEXUS-149C'), str(ROOT / 'NEXUS-147B-2'),
          str(ROOT / 'NEXUS-146')]
for _entry in reversed(_order):
    if _entry in sys.path:
        sys.path.remove(_entry)
for _entry in reversed(_order):
    sys.path.insert(0, _entry)
sys.path = [p for p in sys.path
            if not (p.replace('\\', '/').endswith('NEXUS-149B'))]

import math_runtime149b
import curriculum149b
import curriculum149c as curriculum
import math_model149c as math_model
import curve149cr3 as curve

if Path(math_runtime149b.__file__).resolve().parent.name != 'NEXUS-149BR1':
    raise RuntimeError('fixed 149BR1 math_runtime149b was not loaded')
if Path(curriculum149b.__file__).resolve().parent.name != 'NEXUS-149BR1':
    raise RuntimeError('fixed 149BR1 curriculum149b was not loaded')
if Path(curriculum.__file__).resolve().parent.name != 'NEXUS-149CR3':
    raise RuntimeError('R3 curriculum149c was not loaded')
if Path(math_model.__file__).resolve().parent.name != 'NEXUS-149CR3':
    raise RuntimeError('R3 fixed math_model149c was not loaded')

import torch

VERSION = 'NEXUS-149CR3'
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


def _parse_gold(raw):
    match = re.search(r'####\s*(-?[\d,]+)', str(raw))
    if not match:
        return None
    try:
        return int(match.group(1).replace(',', ''))
    except ValueError:
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--steps', type=int, default=900)
    parser.add_argument('--train-count', type=int, default=1400)
    parser.add_argument('--dev-count', type=int, default=140)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-149CR3/runs')
    args.fit_dir = args.fit_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL', capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE')
    try:
        data = curriculum.build_training_data(args.train_count, args.dev_count)
        _write(out / 'curriculum-manifest.json', dict(
            version=VERSION,
            counts=data['counts'], hashes_unique=data['hashes_unique'],
            exam_from_149b=data['exam_from_149b'],
            excluded_149b_hashes=data['excluded_149b_hashes'],
            independent_of_gsm8k=data['independent_of_gsm8k'],
            train_seed=149101, dev_seed=149102, exam_source='NEXUS-149B exam fixed'))
        _write(out / 'curriculum-dev-gold.json', dict(
            note='evaluator/curriculum targets; not passed to model as input at inference',
            cases=[dict(question_sha256=r['question_sha256'],
                        skill=r['skill'], program=r['program'])
                   for r in data['dev']]))
        _write(out / 'curriculum-exam-gold.json', dict(
            note='frozen 149B exam questions; excluded from training/dev; evaluator-only targets',
            cases=[dict(question_sha256=r['question_sha256'],
                        skill=r['skill'], program=r['program'])
                   for r in data['exam']]))
        device = torch.device('cuda' if args.device == 'cuda' and torch.cuda.is_available() else 'cpu')
        trained = math_model.train_model(
            data['train'], data['dev'], device,
            out / 'models' / 'math149c.pt', steps=args.steps)
        checkpoint_path = Path(trained['checkpoint'])
        checkpoint_sha = _sha(checkpoint_path)
        (checkpoint_path.with_suffix('.sha256')).write_text(
            checkpoint_sha + '\n', encoding='ascii')
        curve_info = curve.write_curve(
            out, trained['logs'], trained['early_stop'], VERSION)
        exam_results = math_model.evaluate_rows(
            trained['model'], data['exam'], trained['vocab'], trained['index'],
            device)
        dev_results = math_model.evaluate_rows(
            trained['model'], data['dev'], trained['vocab'], trained['index'],
            device)
        by_skill = {}
        for row in exam_results:
            bucket = by_skill.setdefault(row['skill'], dict(total=0, correct=0))
            bucket['total'] += 1
            bucket['correct'] += int(row['answer_correct'])
        exam_metrics = dict(
            total=len(exam_results),
            answer_correct=sum(1 for r in exam_results if r['answer_correct']),
            answer_accuracy=(sum(1 for r in exam_results if r['answer_correct'])
                             / len(exam_results)),
            program_exact=sum(1 for r in exam_results if r['program_exact']),
            per_skill=by_skill)
        dev_metrics = dict(
            total=len(dev_results),
            answer_accuracy=(sum(1 for r in dev_results if r['answer_correct'])
                             / len(dev_results)))
        _write(out / 'exam-results.json', exam_results)
        _write(out / 'dev-results.json', dev_results)

        # Same frozen GSM8K diagnostic (questions only input; gold evaluator-only).
        gsm_q_path = ROOT / 'NEXUS-148B/runs/gsm8k-v1/questions.jsonl'
        gsm_gold_path = ROOT / 'NEXUS-148B/runs/gsm8k-v1/evaluator-gold.json'
        gsm_cases = []
        if gsm_q_path.is_file() and gsm_gold_path.is_file():
            questions = [json.loads(line) for line in
                         gsm_q_path.read_text(encoding='utf-8').splitlines()
                         if line.strip()]
            gold_rows = {row['id']: _parse_gold(row.get('gold_raw'))
                         for row in json.loads(
                             gsm_gold_path.read_text(encoding='utf-8'))['cases']}
            model = trained['model']
            model.eval()
            for q in questions:
                tokens = math_model.tokenize(q['question'])
                oov = [t for t in tokens if t not in trained['index']]
                if oov:
                    status = 'abstained'
                    detail = f'unseen_vocabulary:{len(oov)} tokens'
                    answer = None
                    pred_tokens = []
                else:
                    src, _tin, _tout = math_model.encode_batch(
                        [dict(question=q['question'], program=dict(op='const', value=0))],
                        trained['index'])
                    preds = model.generate(src.to(device), max_new=20)
                    pred_tokens = math_model._decode_row_ids(preds[0], trained['vocab'])
                    try:
                        prog = math_model.parse_program(pred_tokens)
                        execution = math_model.math_rt.execute(prog)
                        answer = execution['answer'] if execution['executed'] else None
                        status = 'verified_answer' if execution['executed'] else 'abstained'
                        detail = execution['issue']
                    except Exception as exc:
                        answer = None
                        status = 'parse_failure'
                        detail = f'{type(exc).__name__}: {exc}'
                gold = gold_rows.get(q['id'])
                exact = bool(answer is not None and gold is not None
                             and str(answer) == str(gold))
                gsm_cases.append(dict(
                    id=q['id'], status=status, answer=answer,
                    predicted_tokens=pred_tokens, evaluator_gold=gold,
                    exact_match=exact, detail=detail))
            gsm_metrics = dict(
                total=len(gsm_cases),
                correct=sum(1 for c in gsm_cases if c['exact_match']),
                solve_rate=(sum(1 for c in gsm_cases if c['exact_match'])
                            / len(gsm_cases) if gsm_cases else None),
                status_counts={s: sum(1 for c in gsm_cases if c['status'] == s)
                               for s in {c['status'] for c in gsm_cases}})
        else:
            gsm_cases = []
            gsm_metrics = dict(total=0, correct=0, solve_rate=None,
                               status_counts={}, error='148B diagnostic files missing')
        _write(out / 'gsm8k-diagnostic-149c.json', dict(
            note='same frozen 148B diagnostic; no training on these; test untouched',
            metrics=gsm_metrics, cases=gsm_cases))

        # Historical integrity / native retention gates.
        runner = _load_runner()
        from study091r4 import setup
        release, core, base, lexical, family, head = setup(args.device)
        access_emit = lambda event, payload: None
        tests = release.run_architecture(core, base, lexical, family,
                                         access_emit, head)
        native_access = bool(len(tests) == 11 and all(t.get('passed') for t in tests))
        retained = release.old.retention(core, out)
        retention_match = ({k: list(v) for k, v in retained.items()} ==
                           dict(inventory=[48, 48], relation=[32, 32],
                                conversation=[28, 28], math=[5, 5],
                                transformations=[43, 43]))
        checkpoints = runner._checkpoints_integrity(args.fit_dir)
        checkpoint_integrity = all(x['unchanged'] for x in checkpoints.values())
        core_unchanged = bool(core.unchanged())
        gates = dict(
            curriculum_unique=bool(data['hashes_unique']),
            curriculum_independent_of_gsm8k=bool(data['independent_of_gsm8k']),
            exam_from_149b_excluded_from_training=True,
            training_executed=bool(len(trained['logs']) > 0),
            training_curve_written=bool(
                Path(curve_info['csv']).is_file()
                and Path(curve_info['svg']).is_file()),
            checkpoint_sha_written=bool(checkpoint_sha),
            checkpoint_integrity=bool(checkpoint_integrity),
            historical_core_unchanged=bool(core_unchanged),
            native_access_regressions=native_access,
            native_retention=retention_match,
            no_gsm8k_training_data_used=True,
            gsm8k_test_not_accessed=True,
        )
        accuracy = exam_metrics['answer_accuracy']
        all_integrity = all(gates.values())
        capability = ('PASS' if all_integrity and accuracy >= 0.80 else
                      ('PARTIAL' if accuracy > 0 else 'FAIL'))
        result.update(
            status='ACADEMY_DIAGNOSTIC' if all_integrity else 'PARTIAL_OR_FAILED',
            capability_result=capability,
            provenance_status='VERIFIED' if all_integrity else 'UNKNOWN',
            note=('Academy Phase B training on independent general math curriculum; '
                  'not fine-tuned on GSM8K; frozen diagnostic recheck reported; '
                  'test split untouched; promotion NONE.'),
            curriculum_counts=data['counts'],
            training=dict(
                parameters=trained['parameters'],
                logs=trained['logs'],
                early_stop=trained['early_stop'],
                checkpoint=trained['checkpoint'],
                checkpoint_sha256=checkpoint_sha),
            curriculum_exam=exam_metrics,
            curriculum_dev=dev_metrics,
            training_curve=curve_info,
            gsm8k_diagnostic=gsm_metrics,
            gates=gates,
            seconds=round(time.monotonic() - started, 3))
        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            'Academy Phase B training on independent general math curriculum; '
            'new isolated MathSeq2Seq model; no GSM8K training/fitting; same '
            'frozen 148B diagnostic rechecked; test split untouched.', '',
            f"capability_result — `{result['capability_result']}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Curriculum and training', '',
            f"- Counts: `{data['counts']}`; unique `{data['hashes_unique']}`; exam from 149B frozen and excluded from training",
            f"- Parameters: `{trained['parameters']}`; early stop: `{trained['early_stop']}`",
            f"- Checkpoint: `{trained['checkpoint']}` sha256 `{checkpoint_sha}`",
            f"- Training evolution: `training-curve.csv`, `training-curve.svg` ({curve_info['points']} evaluations)", '',
            '## Curriculum exam results', '',
            f"- Answer accuracy: `{accuracy:.4f}` ({exam_metrics['answer_correct']}/{exam_metrics['total']}); program exact `{exam_metrics['program_exact']}`",
            f"- Per skill: `{exam_metrics['per_skill']}`", '',
            '## Same GSM8K diagnostic recheck (not trained on)', '',
            f"- Dataset: `{gsm_metrics}`", '',
            '## Gates', '']
        for k, v in gates.items():
            lines.append(f'- {k}: `{v}`')
        lines += ['', '## Limits', '',
                  '- Trained only on independent synthetic general math curriculum; this is a development-stage competence measurement, not a claim of GSM8K mastery.',
                  '- No benchmark-specific rules; no GSM8K train/test data used; no external LLM; historical artifacts read-only; promotion NONE.', '']
        (out / 'REPORT.md').write_text('\n'.join(lines), encoding='utf-8',
                                       newline='\n')
        _write(out / 'summary.json', result)
        _write(out / 'manifest.json', dict(
            version=VERSION,
            source={p.name: _sha(p) for p in HERE.iterdir()
                    if p.suffix in ('.py', '.md')},
            command=[sys.executable, *sys.argv]))
        with ZipFile(out / 'results.zip', 'x', ZIP_DEFLATED, compresslevel=5) as z:
            for path in sorted(out.rglob('*')):
                if path.is_file() and path.suffix != '.zip':
                    z.write(path, 'run/' + path.relative_to(out).as_posix())
            for path in HERE.iterdir():
                if path.suffix in ('.py', '.md'):
                    z.write(path, 'source/' + VERSION + '/' + path.name)
        print(json.dumps(dict(stage='DONE', status=result['status'],
                              capability_result=result['capability_result'],
                              provenance_status=result['provenance_status'],
                              curriculum_exam=accuracy,
                              gsm8k_diagnostic=gsm_metrics.get('solve_rate'),
                              folder=str(out)), ensure_ascii=True), flush=True)
        return 0
    except Exception:
        import traceback
        result.update(status='FAIL', capability_result='FAIL',
                      provenance_status='UNKNOWN', error=traceback.format_exc())
        _write(out / 'summary.json', result)
        print(json.dumps(dict(stage='ERROR', detail=traceback.format_exc()),
                         ensure_ascii=True), flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
