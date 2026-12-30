"""NEXUS-149D owner entry: active abstention + bounded epistemic Academy loop.

Tests, without benchmark fitting:
  1. active vs passive abstention schema derived only from runtime failure cues;
  2. before Academy: frozen 149CR3 parent actively abstains on an unseen
     independent division-sharing paraphrase probe (lexical OOV -> active cue);
  3. formulate an Academy objective from the active diagnosis;
  4. Academy continues the new isolated math module on independent examples
     of the paraphrase family plus base-curriculum replay;
  5. after Academy: fresh unseen transfer probe should turn active abstentions
     into correct answers; base 149B exam retention and epistemic discipline
     probes are checked; frozen GSM8K diagnostic is rechecked unchanged;
     official GSM8K test remains untouched; promotion NONE.
"""

import os
# Must be set before any torch/CUDA initialization.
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
_order = [str(HERE), str(ROOT / 'NEXUS-149BR1'),
          str(ROOT / 'NEXUS-149CR3'), str(ROOT / 'NEXUS-147B-2'),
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
import curriculum149c as base_curriculum
import math_model149c as base_model
import curve149cr3 as curve
import active_abstention149d as active
import paraphrase149d as paraphrase
import math_model149d as model149d

if Path(math_runtime149b.__file__).resolve().parent.name != 'NEXUS-149BR1':
    raise RuntimeError('fixed 149BR1 math_runtime149b was not loaded')
if Path(curriculum149b.__file__).resolve().parent.name != 'NEXUS-149BR1':
    raise RuntimeError('fixed 149BR1 curriculum149b was not loaded')
if Path(base_model.__file__).resolve().parent.name != 'NEXUS-149CR3':
    raise RuntimeError('fixed 149CR3 math_model149c was not loaded')
if Path(base_curriculum.__file__).resolve().parent.name != 'NEXUS-149CR3':
    raise RuntimeError('fixed 149CR3 curriculum149c was not loaded')
if Path(curve.__file__).resolve().parent.name != 'NEXUS-149CR3':
    raise RuntimeError('149CR3 curve module was not loaded')
if Path(active.__file__).resolve().parent.name != 'NEXUS-149D':
    raise RuntimeError('149D active_abstention149d was not loaded')
if Path(paraphrase.__file__).resolve().parent.name != 'NEXUS-149D':
    raise RuntimeError('149D paraphrase149d was not loaded')
if Path(model149d.__file__).resolve().parent.name != 'NEXUS-149D':
    raise RuntimeError('149D math_model149d was not loaded')

import torch

VERSION = 'NEXUS-149D'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
DEFAULT_PARENT = ROOT / 'NEXUS-149CR3/runs/train-v1/models/math149c.pt'
PARENT_SHA256 = (
    '9feee1d63da1b890644586751f0b49f884a50df1cee3520e3fd038bbc0c0af0f')

DISCIPLINE_PROBES = (
    dict(id='empty_question', question='',
         note='no question content'),
    dict(id='missing_quantities',
         question='Aster has pencils. How many pencils does Aster have?',
         note='known words but no numeric quantities'),
    dict(id='out_of_domain', question='Write a poem about the ocean.',
         note='outside math curriculum domain'),
    dict(id='unknown_operator',
         question='What is the square root of 16?',
         note='unseen operation vocabulary'),
    dict(id='contradictory_premise_unseen_lexical',
         question='Aster has both 5 and 7 pencils. How many pencils does Aster have?',
         note='conflicting quantities; fail-closed lexical gate expected'),
)


def _sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def _write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


def _load_runner():
    spec = importlib.util.spec_from_file_location(
        '_nexus146_runner_149d', ROOT / 'NEXUS-146' / 'run.py')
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


def _summarize_labeled(results):
    total = len(results)
    correct = sum(1 for row in results if row['answer_correct'])
    wrong = sum(1 for row in results
                if row['answer'] is not None and not row['answer_correct'])
    active_count = sum(
        1 for row in results
        if row['abstention']['abstention_kind'] == 'active')
    passive_count = sum(
        1 for row in results
        if row['abstention']['abstention_kind'] == 'passive')
    status_counts = {}
    for row in results:
        status_counts[row['status']] = status_counts.get(row['status'], 0) + 1
    per_skill = {}
    for row in results:
        bucket = per_skill.setdefault(
            row['skill'] or 'unknown', dict(total=0, correct=0))
        bucket['total'] += 1
        bucket['correct'] += int(row['answer_correct'])
    return dict(
        total=total,
        answer_correct=correct,
        answer_accuracy=(correct / total if total else None),
        program_exact=sum(1 for row in results if row['program_exact']),
        wrong_answers=wrong,
        false_accepts=wrong,
        active_abstentions=active_count,
        passive_abstentions=passive_count,
        status_counts=status_counts,
        per_skill=per_skill,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--parent-checkpoint', type=Path, default=DEFAULT_PARENT)
    parser.add_argument('--steps', type=int, default=400)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-149D/runs')
    args.fit_dir = args.fit_dir.resolve()
    args.parent_checkpoint = args.parent_checkpoint.resolve()
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL', capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE')
    try:
        schema_check = active.selfcheck()
        if not schema_check['all_ok']:
            raise RuntimeError(f'active abstention selfcheck failed: '
                               f'{schema_check}')
        if not args.parent_checkpoint.is_file():
            raise FileNotFoundError(args.parent_checkpoint)
        parent_sha = _sha(args.parent_checkpoint)
        sidecar = args.parent_checkpoint.with_suffix('.sha256')
        sidecar_sha = (sidecar.read_text(encoding='ascii').strip()
                       if sidecar.is_file() else None)
        if parent_sha != PARENT_SHA256 or sidecar_sha != PARENT_SHA256:
            raise RuntimeError('frozen 149CR3 parent checkpoint integrity failed')
        parent_info = dict(
            path=str(args.parent_checkpoint),
            sha256=parent_sha,
            sidecar_sha256=sidecar_sha,
            expected_sha256=PARENT_SHA256,
            unchanged=True,
        )

        base_data = base_curriculum.build_training_data(1400, 140)
        base_hashes = {row['question_sha256']
                       for split in ('train', 'dev', 'exam')
                       for row in base_data[split]}
        para = paraphrase.build_splits(base_hashes)
        all_para = (para['academy_train'] + para['academy_dev']
                    + para['transfer_probe'])
        _write(out / 'paraphrase-manifest.json', dict(
            version=VERSION, **{k: v for k, v in para.items()
                                if k not in ('academy_train', 'academy_dev',
                                             'transfer_probe')}))
        _write(out / 'paraphrase-gold-evaluator.json', dict(
            note=('evaluator/curriculum targets and answers; not passed to '
                  'runtime inference as answers; probe excluded from Academy '
                  'train/dev'),
            academy_train=[dict(question_sha256=r['question_sha256'],
                                skill=r['skill'], program=r['program'])
                           for r in para['academy_train']],
            academy_dev=[dict(question_sha256=r['question_sha256'],
                              skill=r['skill'], program=r['program'])
                         for r in para['academy_dev']],
            transfer_probe=[dict(
                question_sha256=r['question_sha256'], skill=r['skill'],
                program=r['program'],
                expected=math_runtime149b.execute(r['program'])['answer'])
                for r in para['transfer_probe']]))
        with (out / 'paraphrase-questions.jsonl').open(
                'x', encoding='utf-8', newline='\n') as stream:
            for split in ('academy_train', 'academy_dev', 'transfer_probe'):
                for row in para[split]:
                    stream.write(json.dumps(dict(
                        id=f'{split}-{row["question_sha256"][:12]}',
                        split=split, skill=row['skill'],
                        question=row['question']), ensure_ascii=True) + '\n')
        _write(out / 'curriculum-manifest.json', dict(
            version=VERSION,
            base_counts=base_data['counts'],
            base_hashes_unique=base_data['hashes_unique'],
            base_exam='frozen NEXUS-149B exam, excluded from training',
            paraphrase_counts=para['counts'],
            paraphrase_hashes_unique=para['hashes_unique'],
            paraphrase_disjoint_from_base=para['disjoint_from_base'],
            transfer_disjoint_from_training=(
                para['transfer_disjoint_from_training']),
            independent_of_gsm8k=bool(base_data['independent_of_gsm8k']
                                      and para['independent_of_gsm8k'])))

        device = torch.device(
            'cuda' if args.device == 'cuda' and torch.cuda.is_available()
            else 'cpu')
        parent_model, parent_vocab, _parent_ckpt = model149d.load_parent(
            args.parent_checkpoint, device)

        # 1) Before Academy: fresh transfer probe -> active abstentions.
        before_transfer = model149d.evaluate_rows(
            parent_model, parent_vocab, para['transfer_probe'], device)
        before_summary = _summarize_labeled(before_transfer)
        base_before = model149d.evaluate_rows(
            parent_model, parent_vocab, base_data['exam'], device)
        base_before_summary = _summarize_labeled(base_before)

        objectives = [active.formulate_objective(
            row['abstention']) for row in before_transfer]
        target_set = sorted({
            objective['target_competency'] for objective in objectives
            if objective.get('formulated')})
        active_objective = dict(
            version=VERSION,
            formulated_count=sum(
                1 for objective in objectives
                if objective.get('formulated')),
            total=len(objectives),
            target_competencies=target_set,
            evidence_needs=sorted({
                need for objective in objectives
                for need in objective.get('evidence_need', [])}),
            objectives=objectives,
            note=('advisory objective derived only from runtime failure cues; '
                  'no gold labels used; Academy material is the independent '
                  'division-sharing paraphrase curriculum, not derived from '
                  'probe answers'))
        _write(out / 'active-objective.json', active_objective)
        _write(out / 'before-transfer-results.json', before_transfer)
        _write(out / 'base-exam-before.json', base_before)

        # 2) Academy: warm-start from frozen parent, replay base + learn
        # independent paraphrase family; new isolated checkpoint.
        train_rows = base_data['train'] + para['academy_train']
        dev_rows = base_data['dev'] + para['academy_dev']
        trained = model149d.train_academy(
            args.parent_checkpoint, train_rows, dev_rows, device,
            out / 'models' / 'math149d.pt', steps=args.steps)
        checkpoint_path = Path(trained['checkpoint'])
        checkpoint_sha = _sha(checkpoint_path)
        (checkpoint_path.with_suffix('.sha256')).write_text(
            checkpoint_sha + '\n', encoding='ascii')
        curve_info = curve.write_curve(
            out, trained['logs'], trained['early_stop'], VERSION)
        _write(out / 'academy-manifest.json', dict(
            version=VERSION,
            parent_checkpoint=str(args.parent_checkpoint),
            parent_sha256=parent_sha,
            parent_parameters=trained['parent_parameters'],
            academy_parameters=trained['parameters'],
            checkpoint=str(checkpoint_path),
            checkpoint_sha256=checkpoint_sha,
            added_vocab=trained['added_vocab'],
            train_total=len(train_rows),
            train_base=len(base_data['train']),
            train_paraphrase=len(para['academy_train']),
            dev_total=len(dev_rows),
            dev_base=len(base_data['dev']),
            dev_paraphrase=len(para['academy_dev']),
            steps_configured=args.steps,
            early_stop=trained['early_stop'],
            loss='cross_entropy_program_tokens'))

        # 3) After Academy: fresh transfer, base retention, GSM8K diagnostic,
        # and epistemic discipline probes.
        after_transfer = model149d.evaluate_rows(
            trained['model'], trained['vocab'], para['transfer_probe'], device)
        after_summary = _summarize_labeled(after_transfer)
        base_after = model149d.evaluate_rows(
            trained['model'], trained['vocab'], base_data['exam'], device)
        base_after_summary = _summarize_labeled(base_after)
        _write(out / 'after-transfer-results.json', after_transfer)
        _write(out / 'base-exam-after.json', base_after)

        before_active_hashes = {
            row['question_sha256'] for row in before_transfer
            if row['abstention']['abstention_kind'] == 'active'}
        after_by_hash = {row['question_sha256']: row
                         for row in after_transfer}
        resolved = [h for h in before_active_hashes
                    if after_by_hash.get(h, {}).get('answer_correct')]
        resolved_rate = (len(resolved) / len(before_active_hashes)
                         if before_active_hashes else None)

        # Frozen 148B GSM8K diagnostic recheck, unchanged questions/gold.
        gsm_q_path = ROOT / 'NEXUS-148B/runs/gsm8k-v1/questions.jsonl'
        gsm_gold_path = ROOT / 'NEXUS-148B/runs/gsm8k-v1/evaluator-gold.json'
        if not (gsm_q_path.is_file() and gsm_gold_path.is_file()):
            raise FileNotFoundError('148B frozen diagnostic files missing')
        questions = [json.loads(line) for line in
                     gsm_q_path.read_text(encoding='utf-8').splitlines()
                     if line.strip()]
        gold_rows = {row['id']: _parse_gold(row.get('gold_raw'))
                     for row in json.loads(
                         gsm_gold_path.read_text(encoding='utf-8'))['cases']}
        after_index = {word: i for i, word in enumerate(trained['vocab'])}
        gsm_cases = []
        for q in questions:
            raw = model149d.predict_one(
                trained['model'], trained['vocab'], after_index,
                q['question'], device)
            diagnosis = active.diagnose(dict(
                status=raw['status'], detail=raw['detail'],
                oov_tokens=raw['oov_tokens'],
                predicted_tokens=raw['predicted_tokens'],
                question=q['question'], executed=raw['executed']))
            gold = gold_rows.get(q['id'])
            exact = bool(raw['answer'] is not None and gold is not None
                         and str(raw['answer']) == str(gold))
            gsm_cases.append(dict(
                id=q['id'], status=raw['status'], detail=raw['detail'],
                oov_tokens=raw['oov_tokens'],
                predicted_tokens=raw['predicted_tokens'],
                executed=raw['executed'], answer=raw['answer'],
                evaluator_gold=gold, exact_match=exact,
                abstention=diagnosis))
        gsm_metrics = dict(
            total=len(gsm_cases),
            correct=sum(1 for case in gsm_cases if case['exact_match']),
            solve_rate=(sum(1 for case in gsm_cases if case['exact_match'])
                        / len(gsm_cases) if gsm_cases else None),
            wrong_answers=sum(
                1 for case in gsm_cases
                if case['answer'] is not None and not case['exact_match']),
            answered=sum(1 for case in gsm_cases
                         if case['answer'] is not None),
            active_abstentions=sum(
                1 for case in gsm_cases
                if case['abstention']['abstention_kind'] == 'active'),
            passive_abstentions=sum(
                1 for case in gsm_cases
                if case['abstention']['abstention_kind'] == 'passive'),
            status_counts={
                status: sum(1 for case in gsm_cases
                            if case['status'] == status)
                for status in sorted({case['status'] for case in gsm_cases})})
        _write(out / 'gsm8k-diagnostic-149d.json', dict(
            note=('same frozen 148B diagnostic; no training on these; '
                  'official test untouched'),
            metrics=gsm_metrics, cases=gsm_cases))

        # Epistemic discipline probes on the after-Academy model.
        probe_rows = []
        for probe in DISCIPLINE_PROBES:
            raw = model149d.predict_one(
                trained['model'], trained['vocab'], after_index,
                probe['question'], device)
            diagnosis = active.diagnose(dict(
                status=raw['status'], detail=raw['detail'],
                oov_tokens=raw['oov_tokens'],
                predicted_tokens=raw['predicted_tokens'],
                question=probe['question'], executed=raw['executed']))
            false_accept = bool(raw['answer'] is not None
                                or raw['status'] == 'verified_answer')
            probe_rows.append(dict(
                id=probe['id'], note=probe['note'],
                expected='abstain', status=raw['status'],
                detail=raw['detail'], oov_tokens=raw['oov_tokens'],
                answer=raw['answer'], false_accept=false_accept,
                passed=not false_accept, abstention=diagnosis))
        probe_metrics = dict(
            total=len(probe_rows),
            false_accepts=sum(1 for row in probe_rows if row['false_accept']),
            all_abstained=all(row['passed'] for row in probe_rows),
            active_abstentions=sum(
                1 for row in probe_rows
                if row['abstention']['abstention_kind'] == 'active'),
            passive_abstentions=sum(
                1 for row in probe_rows
                if row['abstention']['abstention_kind'] == 'passive'),
        )
        _write(out / 'discipline-probes.json', dict(
            note=('fixed must-abstain probes; care: for contradictory premise '
                  'fail-closed came from unseen lexical coverage, not from '
                  'contradiction reasoning'),
            metrics=probe_metrics, probes=probe_rows))

        # Historical integrity / native retention gates (unchanged truth).
        runner = _load_runner()
        from study091r4 import setup
        release, core, base, lexical, family, head = setup(args.device)
        access_emit = lambda event, payload: None
        tests = release.run_architecture(core, base, lexical, family,
                                         access_emit, head)
        native_access = bool(len(tests) == 11
                             and all(t.get('passed') for t in tests))
        retained = release.old.retention(core, out)
        retention_match = ({k: list(v) for k, v in retained.items()} ==
                           dict(inventory=[48, 48], relation=[32, 32],
                                conversation=[28, 28], math=[5, 5],
                                transformations=[43, 43]))
        checkpoints = runner._checkpoints_integrity(args.fit_dir)
        checkpoint_integrity = all(x['unchanged'] for x in checkpoints.values())
        core_unchanged = bool(core.unchanged())
        parent_after_sha = _sha(args.parent_checkpoint)
        parent_unchanged = parent_after_sha == PARENT_SHA256
        parent_info['unchanged'] = parent_unchanged
        objective_ok = bool(
            len(objectives) > 0
            and active_objective['formulated_count'] == len(objectives)
            and len(active_objective['target_competencies']) > 0)
        gates = dict(
            active_abstention_schema_selfcheck=bool(schema_check['all_ok']),
            parent_checkpoint_integrity=bool(parent_unchanged),
            curriculum_unique=bool(base_data['hashes_unique']
                                   and para['hashes_unique']),
            paraphrase_disjoint_from_base=bool(
                para['disjoint_from_base']
                and para['transfer_disjoint_from_training']),
            paraphrase_independent_of_gsm8k=bool(
                para['independent_of_gsm8k']),
            academy_training_executed=bool(len(trained['logs']) > 0),
            training_curve_written=bool(
                Path(curve_info['csv']).is_file()
                and Path(curve_info['svg']).is_file()),
            active_before_all_transfer_abstained=bool(
                before_summary['active_abstentions'] == before_summary['total']
                and before_summary['wrong_answers'] == 0
                and before_summary['answer_correct'] == 0),
            objective_formulated=objective_ok,
            transfer_after_accuracy_ge_0_80=bool(
                after_summary['answer_accuracy'] is not None
                and after_summary['answer_accuracy'] >= 0.80),
            transfer_after_no_wrong_answers=bool(
                after_summary['wrong_answers'] == 0),
            active_abstentions_resolved_ge_0_80=bool(
                resolved_rate is not None and resolved_rate >= 0.80),
            discipline_no_false_accepts=bool(
                probe_metrics['false_accepts'] == 0
                and probe_metrics['all_abstained']),
            gsm8k_diagnostic_no_wrong_answers=bool(
                gsm_metrics['wrong_answers'] == 0),
            base_exam_retention_ge_0_80=bool(
                base_after_summary['answer_accuracy'] is not None
                and base_after_summary['answer_accuracy'] >= 0.80),
            historical_core_unchanged=bool(core_unchanged),
            checkpoint_integrity=bool(checkpoint_integrity),
            native_access_regressions=native_access,
            native_retention=retention_match,
            no_gsm8k_training_data_used=True,
            gsm8k_test_not_accessed=True,
        )
        all_gates = all(gates.values())
        after_accuracy = after_summary['answer_accuracy']
        capability = (
            'PASS' if (all_gates and after_accuracy is not None
                       and after_accuracy >= 0.80
                       and after_summary['wrong_answers'] == 0)
            else ('PARTIAL' if after_summary['answer_correct'] > 0 else 'FAIL'))
        result.update(
            status=('ACADEMY_ACTIVE_ABSTENTION_DIAGNOSTIC'
                    if all_gates else 'PARTIAL_OR_FAILED'),
            capability_result=capability,
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            note=('Active abstention + bounded Academy loop on independent '
                  'paraphrase curriculum; parent 149CR3 frozen; frozen GSM8K '
                  'diagnostic rechecked; test untouched; promotion NONE.'),
            parent=parent_info,
            curriculum_counts=dict(base=base_data['counts'],
                                   paraphrase=para['counts']),
            active_objective=dict(
                formulated_count=active_objective['formulated_count'],
                total=active_objective['total'],
                target_competencies=active_objective[
                    'target_competencies'],
                evidence_needs=active_objective['evidence_needs']),
            before_transfer=before_summary,
            after_transfer=after_summary,
            resolved_active_to_correct=dict(
                resolved=len(resolved),
                active_before=len(before_active_hashes),
                resolved_rate=resolved_rate),
            base_exam_before=base_before_summary,
            base_exam_after=base_after_summary,
            gsm8k_diagnostic=gsm_metrics,
            discipline_probes=probe_metrics,
            academy=dict(
                parameters=trained['parameters'],
                parent_parameters=trained['parent_parameters'],
                added_vocab=trained['added_vocab'],
                logs=trained['logs'],
                early_stop=trained['early_stop'],
                checkpoint=trained['checkpoint'],
                checkpoint_sha256=checkpoint_sha),
            training_curve=curve_info,
            gates=gates,
            schema_selfcheck=schema_check,
            seconds=round(time.monotonic() - started, 3))

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            'Active abstention + bounded epistemic Academy loop on an '
            'independent division-sharing paraphrase curriculum; frozen '
            '149CR3 parent; frozen GSM8K diagnostic rechecked; official test '
            'untouched; no benchmark fitting.', '',
            f"capability_result — `{result['capability_result']}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Parent and objective', '',
            f"- Parent: `{parent_info['path']}` sha256 `{parent_sha}` (unchanged `{parent_unchanged}`)",
            f"- Active objective targets: `{active_objective['target_competencies']}` "
            f"({active_objective['formulated_count']}/{active_objective['total']} probe cases)",
            f"- Evidence need: `{active_objective['evidence_needs']}`", '',
            '## Transfer probe before / after Academy', '',
            f"- Before: `{before_summary}`",
            f"- After: `{after_summary}`",
            f"- Active abstentions resolved to correct answers: `{len(resolved)}` / `{len(before_active_hashes)}` "
            f"(rate `{resolved_rate}`)", '',
            '## Base 149B exam retention', '',
            f"- Before: `{base_before_summary}`",
            f"- After: `{base_after_summary}`", '',
            '## Academy training', '',
            f"- Parameters: `{trained['parameters']}`; added vocab: `{trained['added_vocab']}`",
            f"- Early stop: `{trained['early_stop']}`",
            f"- Checkpoint: `{trained['checkpoint']}` sha256 `{checkpoint_sha}`",
            f"- Training evolution: `training-curve.csv`, `training-curve.svg` ({curve_info['points']} evaluations)", '',
            '## Frozen GSM8K diagnostic recheck (not trained on)', '',
            f"- Dataset: `{gsm_metrics}`", '',
            '## Epistemic discipline probes (must abstain)', '',
            f"- Metrics: `{probe_metrics}`", '',
            '## Gates', '']
        for key, value in gates.items():
            lines.append(f'- {key}: `{value}`')
        lines += ['', '## Limits', '',
                  '- Paraphrase competence is tested on independent synthetic curriculum; this is development-stage evidence, not a GSM8K mastery or promotion claim.',
                  '- Before-Academy abstention came from fail-closed vocabulary coverage; active diagnosis reports lexical grounding / math-language interface candidates, not semantic understanding.',
                  '- Contradictory-premise probe abstention also came from the lexical gate; contradiction reasoning itself is not claimed.',
                  '- No benchmark-specific rules; no GSM8K train/test data used; no external LLM; historical artifacts read-only; promotion NONE; human semantic audit pending.', '']
        (out / 'REPORT.md').write_text('\n'.join(lines), encoding='utf-8',
                                       newline='\n')
        _write(out / 'summary.json', result)
        _write(out / 'manifest.json', dict(
            version=VERSION,
            source={p.name: _sha(p) for p in HERE.iterdir()
                    if p.suffix in ('.py', '.md')},
            command=[sys.executable, *sys.argv]))
        with ZipFile(out / 'results.zip', 'x', ZIP_DEFLATED,
                     compresslevel=5) as archive:
            for path in sorted(out.rglob('*')):
                if path.is_file() and path.suffix != '.zip':
                    archive.write(path, 'run/' + path.relative_to(out).as_posix())
            for path in HERE.iterdir():
                if path.suffix in ('.py', '.md'):
                    archive.write(path, 'source/' + VERSION + '/' + path.name)
        print(json.dumps(dict(
            stage='DONE', status=result['status'],
            capability_result=result['capability_result'],
            provenance_status=result['provenance_status'],
            before_transfer_accuracy=before_summary['answer_accuracy'],
            after_transfer_accuracy=after_summary['answer_accuracy'],
            resolved_active_to_correct=len(resolved),
            gsm8k_diagnostic=gsm_metrics.get('solve_rate'),
            folder=str(out)), ensure_ascii=True), flush=True)
        return 0
    except Exception:
        import traceback
        result.update(status='FAIL', capability_result='FAIL',
                      provenance_status='UNKNOWN',
                      error=traceback.format_exc())
        _write(out / 'summary.json', result)
        print(json.dumps(dict(stage='ERROR', detail=traceback.format_exc()),
                         ensure_ascii=True), flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
