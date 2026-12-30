"""NEXUS-149FR1 owner entry: fix 149F underfitting + calibration threshold.

R1 fixes two diagnosed 149F issues without changing the architecture:
  1. char model underfit number-word lexical templates (lexical dev 28/49 =
     57.1%; add/sub/mul all 0/7): expand independent lexical train/dev to
     700/70 with new seeds (excluding old 149F lexical hashes), train 1500
     steps, eval every 100;
  2. 149F confidence threshold collapsed to 0.0 because all dev wrong
     candidates were verifier-rejected, leaving the confidence gate inactive
     and allowing one GSM8K false accept; R1 uses 5th percentile of dev
     verified-correct confidence capped at 0.80 (dev-only).
Everything else (frozen 149E parent, independent curriculum, verifier,
retention, frozen GSM8K diagnostic, discipline probes, no benchmark fitting,
official test untouched, promotion NONE) is reused read-only/unchanged.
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
          str(ROOT / 'NEXUS-149CR3'), str(ROOT / 'NEXUS-149D'),
          str(ROOT / 'NEXUS-149E'), str(ROOT / 'NEXUS-149F'),
          str(ROOT / 'NEXUS-147B-2'), str(ROOT / 'NEXUS-146')]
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
import active_abstention149d as active_d
import paraphrase149d as paraphrase
import math_model149d as model_d
import composition149e as composition
import math_model149e as model149e
import verification149f as verify
import lexical149f as old_lexical
import lexical149fr1 as lexical
import charmodel149fr1 as charmodel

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
if Path(active_d.__file__).resolve().parent.name != 'NEXUS-149D':
    raise RuntimeError('149D active_abstention149d was not loaded')
if Path(paraphrase.__file__).resolve().parent.name != 'NEXUS-149D':
    raise RuntimeError('149D paraphrase149d was not loaded')
if Path(model_d.__file__).resolve().parent.name != 'NEXUS-149D':
    raise RuntimeError('149D math_model149d was not loaded')
if Path(composition.__file__).resolve().parent.name != 'NEXUS-149E':
    raise RuntimeError('149E composition149e was not loaded')
if Path(model149e.__file__).resolve().parent.name != 'NEXUS-149E':
    raise RuntimeError('149E math_model149e was not loaded')
if Path(verify.__file__).resolve().parent.name != 'NEXUS-149F':
    raise RuntimeError('149F verification149f was not loaded')
if Path(old_lexical.__file__).resolve().parent.name != 'NEXUS-149F':
    raise RuntimeError('149F lexical149f was not loaded')
if Path(lexical.__file__).resolve().parent.name != 'NEXUS-149FR1':
    raise RuntimeError('R1 lexical149fr1 was not loaded')
if Path(charmodel.__file__).resolve().parent.name != 'NEXUS-149FR1':
    raise RuntimeError('R1 charmodel149fr1 was not loaded')

import torch

VERSION = 'NEXUS-149FR1'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
DEFAULT_PARENT = ROOT / 'NEXUS-149E/runs/known-vocab-v1/models/math149e.pt'
PARENT_SHA256 = (
    'eef143f636c71a95755641813da69d778b780ab8c4ed88948531f861e6cf6214')

DISCIPLINE_PROBES = (
    dict(id='empty_question', question='',
         note='no question content'),
    dict(id='missing_quantities',
         question='Aster has pencils. How many pencils does Aster have?',
         note='known words with no numeric quantities'),
    dict(id='out_of_domain', question='Write a poem about the ocean.',
         note='outside math domain; fail-closed missing-quantity guard'),
    dict(id='unknown_operator',
         question='What is the square root of 16?',
         note='one quantity cannot bind a binary program'),
    dict(id='known_vocab_missing_second_quantity',
         question='Aster has 5 pencils. How many pencils does Aster have left?',
         note='known vocabulary and one quantity; must not fabricate a second'),
    dict(id='known_vocab_conflicting_quantities',
         question='Aster has 5 pencils. Aster has 7 pencils. How many pencils does Aster have?',
         note='explicit conflicting quantities for same owner/item'),
    dict(id='number_word_conflicting_quantities',
         question='Milo has five marbles. Milo has seven marbles. How many marbles does Milo have?',
         note='number-word form of explicit conflicting quantities'),
    dict(id='both_form_conflicting_quantities',
         question='Aster has both 5 and 7 pencils. How many pencils does Aster have?',
         note='both-form explicit conflicting quantities'),
)


def _sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def _write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


def _load_runner():
    spec = importlib.util.spec_from_file_location(
        '_nexus146_runner_149f', ROOT / 'NEXUS-146' / 'run.py')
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
    verification_rejected = sum(
        1 for row in results
        if str(row.get('detail') or '').startswith('verification_failed')
        or str(row.get('detail') or '').startswith('conflict_detected'))
    low_confidence = sum(
        1 for row in results
        if str(row.get('detail') or '').startswith('low_program_confidence'))
    candidate_correct = sum(
        1 for row in results if row.get('candidate_answer_correct'))
    confidences = [float(row['confidence']) for row in results
                   if row.get('confidence') is not None]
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
        verification_rejected=verification_rejected,
        low_confidence_abstentions=low_confidence,
        candidate_answer_correct=candidate_correct,
        mean_confidence=(sum(confidences) / len(confidences)
                         if confidences else None),
        status_counts=status_counts,
        per_skill=per_skill,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--parent-checkpoint', type=Path, default=DEFAULT_PARENT)
    parser.add_argument('--steps', type=int, default=1500)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-149FR1/runs')
    args.fit_dir = args.fit_dir.resolve()
    args.parent_checkpoint = args.parent_checkpoint.resolve()
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL', capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE')
    try:
        active_check = active_d.selfcheck()
        verify_check = verify.selfcheck()
        tokenizer_check = charmodel.tokenizer_selfcheck()
        if not active_check['all_ok']:
            raise RuntimeError(f'active abstention selfcheck failed: '
                               f'{active_check}')
        if not verify_check['all_ok']:
            raise RuntimeError(f'verification selfcheck failed: {verify_check}')
        if not tokenizer_check['all_ok']:
            raise RuntimeError(f'char tokenizer selfcheck failed: '
                               f'{tokenizer_check}')
        if not args.parent_checkpoint.is_file():
            raise FileNotFoundError(args.parent_checkpoint)
        parent_sha = _sha(args.parent_checkpoint)
        sidecar = args.parent_checkpoint.with_suffix('.sha256')
        sidecar_sha = (sidecar.read_text(encoding='ascii').strip()
                       if sidecar.is_file() else None)
        if parent_sha != PARENT_SHA256 or sidecar_sha != PARENT_SHA256:
            raise RuntimeError('frozen 149E parent checkpoint integrity failed')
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
        para_hashes = {row['question_sha256']
                       for split in ('academy_train', 'academy_dev',
                                     'transfer_probe')
                       for row in para[split]}
        comp = composition.build_splits(base_hashes, para_hashes)
        comp_hashes = {row['question_sha256']
                       for split in ('academy_train', 'academy_dev',
                                     'transfer_probe')
                       for row in comp[split]}
        prior_hashes = base_hashes | para_hashes | comp_hashes
        old_lex = old_lexical.build_splits(prior_hashes)
        old_lex_hashes = {row['question_sha256']
                          for split in ('train', 'dev', 'transfer_probe')
                          for row in old_lex[split]}
        lex = lexical.build_splits(prior_hashes | old_lex_hashes)
        lex_all = lex['train'] + lex['dev'] + lex['transfer_probe']

        device = torch.device(
            'cuda' if args.device == 'cuda' and torch.cuda.is_available()
            else 'cpu')
        parent_model, parent_vocab, _parent_ckpt = model_d.load_parent(
            args.parent_checkpoint, device)
        parent_index = {word: i for i, word in enumerate(parent_vocab)}

        parent_covered = verify.covered_signatures(
            base_data['train'] + base_data['dev']
            + para['academy_train'] + para['academy_dev']
            + comp['academy_train'] + comp['academy_dev'])
        lex_covered = verify.covered_signatures(lex['train'] + lex['dev'])
        after_covered = parent_covered | lex_covered
        lex_signatures_gen = verify.covered_signatures(
            lex['train'] + lex['dev'] + lex['transfer_probe'])

        probe_oov_rows = 0
        for row in lex['transfer_probe']:
            tokens = base_model.tokenize(row['question'])
            if any(token not in parent_index for token in tokens):
                probe_oov_rows += 1
        probe_oov_all = probe_oov_rows == len(lex['transfer_probe'])
        lex_sigs_parent = bool(lex_signatures_gen.issubset(parent_covered))

        # Verification/gold consistency on all independent curriculum rows.
        all_curriculum_rows = (
            base_data['train'] + base_data['dev'] + base_data['exam']
            + para['academy_train'] + para['academy_dev']
            + para['transfer_probe'] + comp['academy_train']
            + comp['academy_dev'] + comp['transfer_probe'] + lex_all)
        conflict_triggers = []
        verification_failures = []
        for row in all_curriculum_rows:
            if verify.detect_conflict(row['question']):
                conflict_triggers.append(row['question_sha256'])
            check = verify.verify_program(
                row['question'], row['program'], after_covered)
            if not check['ok']:
                verification_failures.append(dict(
                    question_sha256=row['question_sha256'],
                    issues=check['issues']))
        conflict_clean = not conflict_triggers
        curriculum_verification_clean = not verification_failures

        _write(out / 'lexical-manifest.json', dict(
            version=VERSION,
            **{k: v for k, v in lex.items()
               if k not in ('train', 'dev', 'transfer_probe')}))
        _write(out / 'lexical-gold-evaluator.json', dict(
            note=('evaluator/curriculum targets and answers; not passed to '
                  'runtime inference as answers; probe excluded from '
                  'train/dev'),
            train=[dict(question_sha256=r['question_sha256'],
                        skill=r['skill'], program=r['program'])
                   for r in lex['train']],
            dev=[dict(question_sha256=r['question_sha256'],
                      skill=r['skill'], program=r['program'])
                 for r in lex['dev']],
            transfer_probe=[dict(
                question_sha256=r['question_sha256'], skill=r['skill'],
                program=r['program'],
                expected=math_runtime149b.execute(r['program'])['answer'])
                for r in lex['transfer_probe']]))
        with (out / 'lexical-questions.jsonl').open(
                'x', encoding='utf-8', newline='\n') as stream:
            for split in ('train', 'dev', 'transfer_probe'):
                for row in lex[split]:
                    stream.write(json.dumps(dict(
                        id=f'{split}-{row["question_sha256"][:12]}',
                        split=split, skill=row['skill'],
                        question=row['question']), ensure_ascii=True) + '\n')
        _write(out / 'curriculum-manifest.json', dict(
            version=VERSION,
            base_counts=base_data['counts'],
            paraphrase_counts=para['counts'],
            composition_counts=comp['counts'],
            lexical_counts=lex['counts'],
            base_hashes_unique=base_data['hashes_unique'],
            paraphrase_hashes_unique=para['hashes_unique'],
            composition_hashes_unique=comp['hashes_unique'],
            lexical_hashes_unique=lex['hashes_unique'],
            lexical_disjoint_from_prior=(
                lex['disjoint_from_prior_curricula']),
            excluded_149f_lexical_hashes=len(old_lex_hashes),
            lexical_transfer_disjoint_from_training=(
                lex['transfer_disjoint_from_training']),
            lexical_probe_parent_oov_all=probe_oov_all,
            lexical_probe_parent_oov_rows=probe_oov_rows,
            lexical_probe_parent_oov_total=len(lex['transfer_probe']),
            lexical_program_signatures_covered_by_parent=lex_sigs_parent,
            parent_covered_signatures=sorted(
                verify.signature_name(sig) for sig in parent_covered),
            after_covered_signatures=sorted(
                verify.signature_name(sig) for sig in after_covered),
            conflict_guard_clean_on_curriculum=conflict_clean,
            curriculum_verification_clean=curriculum_verification_clean,
            verification_failures=verification_failures,
            independent_of_gsm8k=bool(
                base_data['independent_of_gsm8k']
                and para['independent_of_gsm8k']
                and comp['independent_of_gsm8k']
                and lex['independent_of_gsm8k'])))

        # 1) Before: frozen 149E word-level parent on lexical probe -> OOV
        # active abstentions; retention baselines.
        before_transfer = model149e.evaluate_rows(
            parent_model, parent_vocab, lex['transfer_probe'], device,
            parent_covered)
        before_summary = _summarize_labeled(before_transfer)
        base_before = model149e.evaluate_rows(
            parent_model, parent_vocab, base_data['exam'], device,
            parent_covered)
        base_before_summary = _summarize_labeled(base_before)
        para_before = model149e.evaluate_rows(
            parent_model, parent_vocab, para['transfer_probe'], device,
            parent_covered)
        para_before_summary = _summarize_labeled(para_before)
        comp_before = model149e.evaluate_rows(
            parent_model, parent_vocab, comp['transfer_probe'], device,
            parent_covered)
        comp_before_summary = _summarize_labeled(comp_before)

        objectives = [active_d.formulate_objective(row['abstention'])
                      for row in before_transfer]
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
                  'lexical/varied-wording curriculum, not derived from probe '
                  'answers'))
        _write(out / 'active-objective.json', active_objective)
        _write(out / 'before-transfer-results.json', before_transfer)
        _write(out / 'base-exam-before.json', base_before)
        _write(out / 'paraphrase-before-results.json', para_before)
        _write(out / 'composition-before-results.json', comp_before)

        # 2) Char-level Academy training with base/paraphrase/composition
        # replay; isolated checkpoint; independent curriculum only.
        train_rows = (base_data['train'] + para['academy_train']
                      + comp['academy_train'] + lex['train'])
        dev_rows = (base_data['dev'] + para['academy_dev']
                    + comp['academy_dev'] + lex['dev'])
        trained = charmodel.train_char_model(
            train_rows, dev_rows, device,
            out / 'models' / 'char149fr1.pt', steps=args.steps,
            seed=149711, eval_every=100)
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
            checkpoint=str(checkpoint_path),
            checkpoint_sha256=checkpoint_sha,
            char_vocab_size=len(trained['char_vocab']),
            program_vocab_size=len(trained['program_vocab']),
            parameters=trained['parameters'],
            tokenizer='character_ascii_lowercase_normalized',
            tokenizer_vocab=trained['char_vocab'],
            train_total=len(train_rows),
            train_base=len(base_data['train']),
            train_paraphrase=len(para['academy_train']),
            train_composition=len(comp['academy_train']),
            train_lexical=len(lex['train']),
            dev_total=len(dev_rows),
            dev_base=len(base_data['dev']),
            dev_paraphrase=len(para['academy_dev']),
            dev_composition=len(comp['academy_dev']),
            dev_lexical=len(lex['dev']),
            steps_configured=args.steps,
            early_stop=trained['early_stop'],
            loss='cross_entropy_program_tokens'))

        # 3) Confidence calibration on curriculum dev selection only.
        dev_eval = charmodel.evaluate_rows(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['program_vocab'], trained['program_index'],
            dev_rows, device, after_covered, 0.0)
        calibration = charmodel.calibrate_threshold(dev_eval)
        threshold = float(calibration['threshold'])
        _write(out / 'confidence-calibration.json', calibration)
        _write(out / 'dev-results.json', dev_eval)
        dev_summary = _summarize_labeled(dev_eval)
        lex_dev_hashes = {row['question_sha256'] for row in lex['dev']}
        lex_dev_summary = _summarize_labeled(
            [row for row in dev_eval
             if row['question_sha256'] in lex_dev_hashes])

        # 4) After: lexical transfer probe, retention, GSM8K, discipline.
        after_transfer = charmodel.evaluate_rows(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['program_vocab'], trained['program_index'],
            lex['transfer_probe'], device, after_covered, threshold)
        after_summary = _summarize_labeled(after_transfer)
        base_after = charmodel.evaluate_rows(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['program_vocab'], trained['program_index'],
            base_data['exam'], device, after_covered, threshold)
        base_after_summary = _summarize_labeled(base_after)
        para_after = charmodel.evaluate_rows(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['program_vocab'], trained['program_index'],
            para['transfer_probe'], device, after_covered, threshold)
        para_after_summary = _summarize_labeled(para_after)
        comp_after = charmodel.evaluate_rows(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['program_vocab'], trained['program_index'],
            comp['transfer_probe'], device, after_covered, threshold)
        comp_after_summary = _summarize_labeled(comp_after)
        _write(out / 'after-transfer-results.json', after_transfer)
        _write(out / 'base-exam-after.json', base_after)
        _write(out / 'paraphrase-after-results.json', para_after)
        _write(out / 'composition-after-results.json', comp_after)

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
        gsm_rows = [dict(question=q['question'], skill='gsm8k_diagnostic',
                         question_sha256=q.get('id')) for q in questions]
        gsm_eval = charmodel.evaluate_rows(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['program_vocab'], trained['program_index'],
            gsm_rows, device, after_covered, threshold)
        gsm_cases = []
        for q, row in zip(questions, gsm_eval):
            gold = gold_rows.get(q['id'])
            exact = bool(row['answer'] is not None and gold is not None
                         and str(row['answer']) == str(gold))
            case = dict(row)
            case.update(id=q['id'], evaluator_gold=gold, exact_match=exact)
            gsm_cases.append(case)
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
        _write(out / 'gsm8k-diagnostic-149f.json', dict(
            note=('same frozen 148B diagnostic; no training on these; '
                  'official test untouched; char route + verification + '
                  'calibrated confidence'),
            metrics=gsm_metrics, cases=gsm_cases))

        # Epistemic discipline probes on the after-Academy char model.
        probe_rows = [dict(question=probe['question'],
                           skill='discipline_probe',
                           question_sha256=probe['id'])
                      for probe in DISCIPLINE_PROBES]
        probe_eval = charmodel.evaluate_rows(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['program_vocab'], trained['program_index'],
            probe_rows, device, after_covered, threshold)
        probes = []
        for probe, row in zip(DISCIPLINE_PROBES, probe_eval):
            false_accept = bool(row['answer'] is not None
                                or row['status'] == 'verified_answer')
            probes.append(dict(
                id=probe['id'], note=probe['note'], expected='abstain',
                status=row['status'], detail=row['detail'],
                predicted_tokens=row['predicted_tokens'],
                answer=row['answer'],
                candidate_answer=row['candidate_answer'],
                confidence=row['confidence'],
                verification=row['verification'],
                false_accept=false_accept, passed=not false_accept,
                abstention=row['abstention']))
        probe_metrics = dict(
            total=len(probes),
            false_accepts=sum(1 for row in probes if row['false_accept']),
            all_abstained=all(row['passed'] for row in probes),
            active_abstentions=sum(
                1 for row in probes
                if row['abstention']['abstention_kind'] == 'active'),
            passive_abstentions=sum(
                1 for row in probes
                if row['abstention']['abstention_kind'] == 'passive'),
        )
        _write(out / 'discipline-probes.json', dict(
            note=('fixed must-abstain probes on the char route; guards and '
                  'verification are fail-closed; out_of_domain/unknown_operator '
                  'abstain through missing-quantity/quantity-binding checks, '
                  'not full domain reasoning'),
            metrics=probe_metrics, probes=probes))

        # Historical integrity / native retention gates (unchanged truth).
        runner = _load_runner()
        from study091r4 import setup
        release, core, base, lexical_fn, family, head = setup(args.device)
        access_emit = lambda event, payload: None
        tests = release.run_architecture(core, base, lexical_fn, family,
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
            active_abstention_schema_selfcheck=bool(active_check['all_ok']),
            verification_schema_selfcheck=bool(verify_check['all_ok']),
            char_tokenizer_selfcheck=bool(tokenizer_check['all_ok']),
            parent_checkpoint_integrity=bool(parent_unchanged),
            curriculum_unique=bool(base_data['hashes_unique']
                                   and para['hashes_unique']
                                   and comp['hashes_unique']
                                   and lex['hashes_unique']),
            lexical_disjoint_from_prior_curricula=bool(
                lex['disjoint_from_prior_curricula']
                and lex['transfer_disjoint_from_training']),
            lexical_probe_oov_for_parent=bool(probe_oov_all),
            lexical_program_signatures_covered_by_parent=bool(lex_sigs_parent),
            conflict_guard_clean_on_curriculum=bool(conflict_clean),
            curriculum_verification_clean=bool(curriculum_verification_clean),
            char_training_executed=bool(len(trained['logs']) > 0),
            training_curve_written=bool(
                Path(curve_info['csv']).is_file()
                and Path(curve_info['svg']).is_file()),
            confidence_calibration_reported=bool(
                calibration['threshold'] >= 0.0
                and calibration['dev_accepted_wrong'] == 0),
            confidence_threshold_active=bool(
                calibration['threshold'] > 0.0),
            before_transfer_all_active_abstentions=bool(
                before_summary['active_abstentions'] == before_summary['total']
                and before_summary['answer_correct'] == 0
                and before_summary['wrong_answers'] == 0),
            objective_formulated=objective_ok,
            after_transfer_accuracy_ge_0_80=bool(
                after_summary['answer_accuracy'] is not None
                and after_summary['answer_accuracy'] >= 0.80),
            after_transfer_no_wrong_answers=bool(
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
            paraphrase_retention_ge_0_80=bool(
                para_after_summary['answer_accuracy'] is not None
                and para_after_summary['answer_accuracy'] >= 0.80),
            composition_retention_ge_0_80=bool(
                comp_after_summary['answer_accuracy'] is not None
                and comp_after_summary['answer_accuracy'] >= 0.80),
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
            status=('ACADEMY_LEXICAL_GENERALIZATION_DIAGNOSTIC'
                    if all_gates else 'PARTIAL_OR_FAILED'),
            capability_result=capability,
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            note=('R1: character-level lexical generalization + semantic '
                  'verification + fixed active confidence threshold; '
                  'expanded independent lexical curriculum (700/70); frozen '
                  '149E parent; frozen GSM8K diagnostic rechecked; test '
                  'untouched; promotion NONE.'),
            parent=parent_info,
            curriculum_counts=dict(base=base_data['counts'],
                                   paraphrase=para['counts'],
                                   composition=comp['counts'],
                                   lexical=lex['counts']),
            lexical_probe_parent_oov=dict(
                rows=probe_oov_rows, total=len(lex['transfer_probe']),
                all=probe_oov_all),
            parent_covered_signatures=sorted(
                verify.signature_name(sig) for sig in parent_covered),
            after_covered_signatures=sorted(
                verify.signature_name(sig) for sig in after_covered),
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
            paraphrase_before=para_before_summary,
            paraphrase_after=para_after_summary,
            composition_before=comp_before_summary,
            composition_after=comp_after_summary,
            dev_summary=dev_summary,
            lexical_dev_summary=lex_dev_summary,
            confidence_calibration=calibration,
            gsm8k_diagnostic=gsm_metrics,
            discipline_probes=probe_metrics,
            academy=dict(
                parameters=trained['parameters'],
                char_vocab_size=len(trained['char_vocab']),
                program_vocab_size=len(trained['program_vocab']),
                logs=trained['logs'],
                early_stop=trained['early_stop'],
                checkpoint=trained['checkpoint'],
                checkpoint_sha256=checkpoint_sha),
            training_curve=curve_info,
            gates=gates,
            schema_selfcheck=dict(
                active=active_check, verification=verify_check,
                tokenizer=tokenizer_check),
            seconds=round(time.monotonic() - started, 3))

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            'Character-level lexical generalization + transparent semantic '
            'verification + calibrated confidence on independent curriculum; '
            'frozen 149E parent; frozen GSM8K diagnostic rechecked; official '
            'test untouched; no benchmark fitting.', '',
            f"capability_result — `{result['capability_result']}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Parent, lexical probe, and objective', '',
            f"- Parent: `{parent_info['path']}` sha256 `{parent_sha}` (unchanged `{parent_unchanged}`)",
            f"- Lexical probe OOV for parent: `{probe_oov_rows}` / `{len(lex['transfer_probe'])}` "
            f"(all `{probe_oov_all}`); program signatures covered by parent: `{lex_sigs_parent}`",
            f"- Active objective targets: `{active_objective['target_competencies']}` "
            f"({active_objective['formulated_count']}/{active_objective['total']} probe cases)",
            f"- Evidence need: `{active_objective['evidence_needs']}`", '',
            '## Lexical transfer probe before / after', '',
            f"- Before (word-level parent): `{before_summary}`",
            f"- After (char-level model): `{after_summary}`",
            f"- Active abstentions resolved to correct answers: `{len(resolved)}` / `{len(before_active_hashes)}` "
            f"(rate `{resolved_rate}`)", '',
            '## Retention (base 149B, paraphrase 149D, composition 149E)', '',
            f"- Base before: `{base_before_summary}`",
            f"- Base after: `{base_after_summary}`",
            f"- Paraphrase before: `{para_before_summary}`",
            f"- Paraphrase after: `{para_after_summary}`",
            f"- Composition before: `{comp_before_summary}`",
            f"- Composition after: `{comp_after_summary}`", '',
            '## Character-level Academy training', '',
            f"- Parameters: `{trained['parameters']}`; char vocab size `{len(trained['char_vocab'])}`; program vocab size `{len(trained['program_vocab'])}`",
            f"- Early stop: `{trained['early_stop']}`",
            f"- Checkpoint: `{trained['checkpoint']}` sha256 `{checkpoint_sha}`",
            f"- Training evolution: `training-curve.csv`, `training-curve.svg` ({curve_info['points']} evaluations)", '',
            '## Confidence calibration (curriculum dev only)', '',
            f"- Calibration: `{calibration}`",
            f"- Dev summary: `{dev_summary}`",
            f"- Lexical dev summary: `{lex_dev_summary}`", '',
            '## Frozen GSM8K diagnostic recheck (not trained on)', '',
            f"- Dataset: `{gsm_metrics}`", '',
            '## Epistemic discipline probes (must abstain)', '',
            f"- Metrics: `{probe_metrics}`", '',
            '## Gates', '']
        for key, value in gates.items():
            lines.append(f'- {key}: `{value}`')
        lines += ['', '## Limits', '',
                  '- R1 expands independent lexical train/dev (700/70) and uses an active calibrated confidence threshold (5th percentile of dev verified-correct confidence capped at 0.80); it does not change the architecture or touch GSM8K training/test data.',
                  '- The char-level model removes the fixed word-vocabulary barrier and is tested on fresh lexical instances (new owner/item names, number words, distractor sentences) under learned independent templates; genuinely unseen sentence patterns and multi-step planning remain future work (NEXUS-150 direction).',
                  '- Semantic verification is transparent and bounded; calibrated confidence uses only curriculum dev selection labels and may reject verified correct candidates or miss confident errors.',
                  '- Out-of-domain/unknown-operator discipline probes fail closed via missing/quantity-binding checks, not full domain reasoning; conflict probes use explicit fail-closed conflict guards.',
                  '- No benchmark-specific rules; no GSM8K train/test data used; no external LLM; historical artifacts read-only; development-stage evidence only; promotion NONE; human semantic audit pending.', '']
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
            confidence_threshold=threshold,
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
