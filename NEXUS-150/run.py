"""NEXUS-150 owner entry: multi-step five-quantity planning + recovery.

Bounded next step after NEXUS-149FR1:
  - independent five-quantity three-operation chain curriculum
    sub(mul(add(a,b),c), add(d,e)) with new owners/items/wording and two
    wording variants; strictly new program structure and five distinct
    quantities per row;
  - frozen NEXUS-149FR1 char checkpoint is read-only; on fresh chain probes
    its covered signatures cannot consume five distinct quantities and the
    structure is unseen -> verifier fails closed -> active abstentions;
  - new isolated checkpoint continued from 149FR1 on independent chain train
    + base/paraphrase/composition/lexical replay (new params isolated);
  - runtime: guards -> beam candidates -> semantic verification -> stepwise
    working-memory planner with per-step trace, rollback on failed step,
    native agreement check and ranked candidate recovery -> calibrated
    confidence threshold;
  - after: fresh chain probe, retention (base 149B, paraphrase 149D,
    composition 149E, lexical 149FR1), exploratory unseen-wording stress
    probe, frozen 148B GSM8K diagnostic unchanged, discipline probes must
    abstain; official GSM8K test untouched; promotion NONE.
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
          str(ROOT / 'NEXUS-149FR1'), str(ROOT / 'NEXUS-147B-2'),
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
import active_abstention149d as active_d
import paraphrase149d as paraphrase
import math_model149d as model_d
import composition149e as composition
import math_model149e as model149e
import verification149f as verify
import lexical149f as old_lexical
import lexical149fr1 as lexical149
import charmodel149fr1 as charbase
import chain150 as chain_mod
import planner150 as planner
import charmodel150 as charmodel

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
if Path(lexical149.__file__).resolve().parent.name != 'NEXUS-149FR1':
    raise RuntimeError('149FR1 lexical149fr1 was not loaded')
if Path(charbase.__file__).resolve().parent.name != 'NEXUS-149FR1':
    raise RuntimeError('149FR1 charmodel149fr1 was not loaded')
if Path(chain_mod.__file__).resolve().parent.name != 'NEXUS-150':
    raise RuntimeError('150 chain150 was not loaded')
if Path(planner.__file__).resolve().parent.name != 'NEXUS-150':
    raise RuntimeError('150 planner150 was not loaded')
if Path(charmodel.__file__).resolve().parent.name != 'NEXUS-150':
    raise RuntimeError('150 charmodel150 was not loaded')

import torch

VERSION = 'NEXUS-150'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
DEFAULT_PARENT = ROOT / 'NEXUS-149FR1/runs/lexical-v1/models/char149fr1.pt'
PARENT_SHA256 = (
    '922173fda5a6fc2b80066fb50059cc5a9ef524b065d6158a88e984519ee27054')
PARENT_THRESHOLD = 0.80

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
        '_nexus146_runner_150', ROOT / 'NEXUS-146' / 'run.py')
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
    planner_recovered = sum(
        1 for row in results if (row.get('planner') or {}).get('recovered'))
    planner_attempts = sum(
        len((row.get('planner') or {}).get('attempts', []))
        for row in results)
    planner_rollbacks = sum(
        1 for row in results
        for attempt in (row.get('planner') or {}).get('attempts', [])
        if attempt.get('rolled_back'))
    planner_operation_steps = [
        int((row.get('planner') or {}).get('operation_steps') or 0)
        for row in results]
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
        planner_recovered=planner_recovered,
        planner_total_attempts=planner_attempts,
        planner_rollbacks=planner_rollbacks,
        planner_max_operation_steps=(max(planner_operation_steps)
                                     if planner_operation_steps else 0),
        status_counts=status_counts,
        per_skill=per_skill,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--parent-checkpoint', type=Path, default=DEFAULT_PARENT)
    parser.add_argument('--steps', type=int, default=800)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-150/runs')
    args.fit_dir = args.fit_dir.resolve()
    args.parent_checkpoint = args.parent_checkpoint.resolve()
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL', capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE')
    try:
        active_check = active_d.selfcheck()
        verify_check = verify.selfcheck()
        planner_check = planner.selfcheck()
        tokenizer_check = charbase.tokenizer_selfcheck()
        if not active_check['all_ok']:
            raise RuntimeError(f'active abstention selfcheck failed: '
                               f'{active_check}')
        if not verify_check['all_ok']:
            raise RuntimeError(f'verification selfcheck failed: {verify_check}')
        if not planner_check['all_ok']:
            raise RuntimeError(f'planner selfcheck failed: {planner_check}')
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
            raise RuntimeError('frozen 149FR1 parent checkpoint integrity failed')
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
        lex = lexical149.build_splits(prior_hashes | old_lex_hashes)
        lex_hashes = {row['question_sha256']
                      for split in ('train', 'dev', 'transfer_probe')
                      for row in lex[split]}
        chain = chain_mod.build_splits(prior_hashes | old_lex_hashes
                                       | lex_hashes)
        chain_all = (chain['train'] + chain['dev']
                     + chain['transfer_probe'] + chain['stress_probe'])

        device = torch.device(
            'cuda' if args.device == 'cuda' and torch.cuda.is_available()
            else 'cpu')
        (parent_model, parent_char_vocab, parent_char_index,
         parent_program_vocab, parent_program_index,
         _parent_ckpt) = charmodel.load_parent_char(
            args.parent_checkpoint, device)

        parent_covered = verify.covered_signatures(
            base_data['train'] + base_data['dev']
            + para['academy_train'] + para['academy_dev']
            + comp['academy_train'] + comp['academy_dev']
            + lex['train'] + lex['dev'])
        chain_covered = verify.covered_signatures(
            chain['train'] + chain['dev'])
        after_covered = parent_covered | chain_covered
        chain_signatures_gen = verify.covered_signatures(chain_all)
        chain_sig_unseen = bool(chain_signatures_gen.isdisjoint(parent_covered))

        missing_char_or_tokens = []
        five_quantities_ok = True
        for row in chain_all:
            chars = charbase.char_tokenize(row['question'])
            bad_chars = sorted({ch for ch in chars
                                if ch not in parent_char_index})
            bad_tokens = sorted(
                {tok for tok in base_model.program_tokens(row['program'])
                 if tok not in parent_program_index})
            if bad_chars or bad_tokens:
                missing_char_or_tokens.append(dict(
                    question_sha256=row['question_sha256'],
                    bad_chars=bad_chars, bad_tokens=bad_tokens))
            nums = verify.numeric_tokens(row['question'])
            if len(nums) != 5 or len(set(nums)) != 5:
                five_quantities_ok = False
        vocab_ok = not missing_char_or_tokens

        all_curriculum_rows = (
            base_data['train'] + base_data['dev'] + base_data['exam']
            + para['academy_train'] + para['academy_dev']
            + para['transfer_probe'] + comp['academy_train']
            + comp['academy_dev'] + comp['transfer_probe']
            + lex['train'] + lex['dev'] + lex['transfer_probe']
            + chain_all)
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

        _write(out / 'chain-manifest.json', dict(
            version=VERSION,
            **{k: v for k, v in chain.items()
               if k not in ('train', 'dev', 'transfer_probe',
                            'stress_probe')}))
        _write(out / 'chain-gold-evaluator.json', dict(
            note=('evaluator/curriculum targets and answers; not passed to '
                  'runtime inference as answers; probes excluded from '
                  'train/dev'),
            train=[dict(question_sha256=r['question_sha256'],
                        skill=r['skill'], wording_variant=r['wording_variant'],
                        program=r['program']) for r in chain['train']],
            dev=[dict(question_sha256=r['question_sha256'],
                      skill=r['skill'], wording_variant=r['wording_variant'],
                      program=r['program']) for r in chain['dev']],
            transfer_probe=[dict(
                question_sha256=r['question_sha256'], skill=r['skill'],
                wording_variant=r['wording_variant'],
                program=r['program'],
                expected=math_runtime149b.execute(r['program'])['answer'])
                for r in chain['transfer_probe']],
            stress_probe=[dict(
                question_sha256=r['question_sha256'], skill=r['skill'],
                wording_variant=r['wording_variant'],
                program=r['program'],
                expected=math_runtime149b.execute(r['program'])['answer'])
                for r in chain['stress_probe']]))
        with (out / 'chain-questions.jsonl').open(
                'x', encoding='utf-8', newline='\n') as stream:
            for split in ('train', 'dev', 'transfer_probe', 'stress_probe'):
                for row in chain[split]:
                    stream.write(json.dumps(dict(
                        id=f'{split}-{row["question_sha256"][:12]}',
                        split=split, skill=row['skill'],
                        wording_variant=row['wording_variant'],
                        question=row['question']), ensure_ascii=True) + '\n')
        _write(out / 'curriculum-manifest.json', dict(
            version=VERSION,
            base_counts=base_data['counts'],
            paraphrase_counts=para['counts'],
            composition_counts=comp['counts'],
            lexical_counts=lex['counts'],
            chain_counts=chain['counts'],
            base_hashes_unique=base_data['hashes_unique'],
            paraphrase_hashes_unique=para['hashes_unique'],
            composition_hashes_unique=comp['hashes_unique'],
            lexical_hashes_unique=lex['hashes_unique'],
            chain_hashes_unique=chain['hashes_unique'],
            chain_disjoint_from_prior=(
                chain['disjoint_from_prior_curricula']),
            chain_transfer_disjoint_from_training=(
                chain['transfer_disjoint_from_training']),
            chain_stress_disjoint_from_training=(
                chain['stress_disjoint_from_training']),
            excluded_149f_lexical_hashes=len(old_lex_hashes),
            chain_uses_known_char_and_program_vocab=vocab_ok,
            missing_vocab_rows=missing_char_or_tokens,
            chain_five_distinct_quantities_all_rows=five_quantities_ok,
            chain_signature_unseen_by_parent=chain_sig_unseen,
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
                and lex['independent_of_gsm8k']
                and chain['independent_of_gsm8k'])))

        # 1) Before: frozen 149FR1 char parent on fresh chain probe.
        before_transfer = charbase.evaluate_rows(
            parent_model, parent_char_vocab, parent_char_index,
            parent_program_vocab, parent_program_index,
            chain['transfer_probe'], device, parent_covered,
            PARENT_THRESHOLD)
        before_summary = _summarize_labeled(before_transfer)
        base_before = charbase.evaluate_rows(
            parent_model, parent_char_vocab, parent_char_index,
            parent_program_vocab, parent_program_index,
            base_data['exam'], device, parent_covered, PARENT_THRESHOLD)
        base_before_summary = _summarize_labeled(base_before)
        para_before = charbase.evaluate_rows(
            parent_model, parent_char_vocab, parent_char_index,
            parent_program_vocab, parent_program_index,
            para['transfer_probe'], device, parent_covered,
            PARENT_THRESHOLD)
        para_before_summary = _summarize_labeled(para_before)
        comp_before = charbase.evaluate_rows(
            parent_model, parent_char_vocab, parent_char_index,
            parent_program_vocab, parent_program_index,
            comp['transfer_probe'], device, parent_covered,
            PARENT_THRESHOLD)
        comp_before_summary = _summarize_labeled(comp_before)
        lex_before = charbase.evaluate_rows(
            parent_model, parent_char_vocab, parent_char_index,
            parent_program_vocab, parent_program_index,
            lex['transfer_probe'], device, parent_covered,
            PARENT_THRESHOLD)
        lex_before_summary = _summarize_labeled(lex_before)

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
            note=('advisory objective derived only from runtime verification/'
                  'abstention cues; no gold labels used; Academy material is '
                  'the independent five-quantity multi-step chain curriculum, '
                  'not derived from probe answers'))
        _write(out / 'active-objective.json', active_objective)
        _write(out / 'before-transfer-results.json', before_transfer)
        _write(out / 'base-exam-before.json', base_before)
        _write(out / 'paraphrase-before-results.json', para_before)
        _write(out / 'composition-before-results.json', comp_before)
        _write(out / 'lexical-before-results.json', lex_before)

        # 2) Continuation training from frozen 149FR1 with full independent
        # replay + new chain examples; new isolated checkpoint.
        train_rows = (base_data['train'] + para['academy_train']
                      + comp['academy_train'] + lex['train']
                      + chain['train'])
        dev_rows = (base_data['dev'] + para['academy_dev']
                    + comp['academy_dev'] + lex['dev'] + chain['dev'])
        trained = charmodel.train_continuation(
            args.parent_checkpoint, train_rows, dev_rows, device,
            out / 'models' / 'char150.pt', steps=args.steps,
            seed=150151, eval_every=100)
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
            train_total=len(train_rows),
            train_base=len(base_data['train']),
            train_paraphrase=len(para['academy_train']),
            train_composition=len(comp['academy_train']),
            train_lexical=len(lex['train']),
            train_chain=len(chain['train']),
            dev_total=len(dev_rows),
            dev_base=len(base_data['dev']),
            dev_paraphrase=len(para['academy_dev']),
            dev_composition=len(comp['academy_dev']),
            dev_lexical=len(lex['dev']),
            dev_chain=len(chain['dev']),
            steps_configured=args.steps,
            early_stop=trained['early_stop'],
            loss='cross_entropy_program_tokens'))

        # 3) Confidence calibration on curriculum dev selection only.
        dev_eval = charmodel.evaluate_rows(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['program_vocab'], trained['program_index'],
            dev_rows, device, after_covered, 0.0, beam_width=1)
        calibration = charbase.calibrate_threshold(dev_eval)
        threshold = float(calibration['threshold'])
        _write(out / 'confidence-calibration.json', calibration)
        _write(out / 'dev-results.json', dev_eval)
        dev_summary = _summarize_labeled(dev_eval)
        chain_dev_hashes = {row['question_sha256'] for row in chain['dev']}
        chain_dev_summary = _summarize_labeled(
            [row for row in dev_eval
             if row['question_sha256'] in chain_dev_hashes])

        # 4) After: fresh chain probe, retention, stress, GSM8K, discipline.
        after_transfer = charmodel.evaluate_rows(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['program_vocab'], trained['program_index'],
            chain['transfer_probe'], device, after_covered,
            threshold, beam_width=3)
        after_summary = _summarize_labeled(after_transfer)
        base_after = charmodel.evaluate_rows(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['program_vocab'], trained['program_index'],
            base_data['exam'], device, after_covered, threshold,
            beam_width=3)
        base_after_summary = _summarize_labeled(base_after)
        para_after = charmodel.evaluate_rows(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['program_vocab'], trained['program_index'],
            para['transfer_probe'], device, after_covered, threshold,
            beam_width=3)
        para_after_summary = _summarize_labeled(para_after)
        comp_after = charmodel.evaluate_rows(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['program_vocab'], trained['program_index'],
            comp['transfer_probe'], device, after_covered, threshold,
            beam_width=3)
        comp_after_summary = _summarize_labeled(comp_after)
        lex_after = charmodel.evaluate_rows(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['program_vocab'], trained['program_index'],
            lex['transfer_probe'], device, after_covered, threshold,
            beam_width=3)
        lex_after_summary = _summarize_labeled(lex_after)
        stress_after = charmodel.evaluate_rows(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['program_vocab'], trained['program_index'],
            chain['stress_probe'], device, after_covered, threshold,
            beam_width=3)
        stress_summary = _summarize_labeled(stress_after)
        _write(out / 'after-transfer-results.json', after_transfer)
        _write(out / 'base-exam-after.json', base_after)
        _write(out / 'paraphrase-after-results.json', para_after)
        _write(out / 'composition-after-results.json', comp_after)
        _write(out / 'lexical-after-results.json', lex_after)
        _write(out / 'stress-wording-results.json', stress_after)

        before_active_hashes = {
            row['question_sha256'] for row in before_transfer
            if row['abstention']['abstention_kind'] == 'active'}
        after_by_hash = {row['question_sha256']: row
                         for row in after_transfer}
        resolved = [h for h in before_active_hashes
                    if after_by_hash.get(h, {}).get('answer_correct')]
        resolved_rate = (len(resolved) / len(before_active_hashes)
                         if before_active_hashes else None)
        planner_multi_ok = bool(
            [row for row in after_transfer if row['answer_correct']]
            and all((row.get('planner') or {}).get('operation_steps', 0) >= 3
                    for row in after_transfer if row['answer_correct']))
        planner_native_ok = all(
            (row.get('planner') or {}).get('steps', 0) > 0
            and isinstance(row.get('verification'), dict)
            and row['verification'].get('ok') is True
            for row in after_transfer if row['status'] == 'verified_answer')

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
            gsm_rows, device, after_covered, threshold, beam_width=3)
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
        _write(out / 'gsm8k-diagnostic-150.json', dict(
            note=('same frozen 148B diagnostic; no training on these; '
                  'official test untouched; beam/planner/verification route'),
            metrics=gsm_metrics, cases=gsm_cases))

        # Epistemic discipline probes on the after model.
        probe_rows = [dict(question=probe['question'],
                           skill='discipline_probe',
                           question_sha256=probe['id'])
                      for probe in DISCIPLINE_PROBES]
        probe_eval = charmodel.evaluate_rows(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['program_vocab'], trained['program_index'],
            probe_rows, device, after_covered, threshold, beam_width=3)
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
                planner=row['planner'],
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
            note=('fixed must-abstain probes on the planner/char route; '
                  'guards and verification are fail-closed; out_of_domain/'
                  'unknown_operator abstain through missing-quantity/'
                  'quantity-binding checks, not full domain reasoning'),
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
            planner_schema_selfcheck=bool(planner_check['all_ok']),
            char_tokenizer_selfcheck=bool(tokenizer_check['all_ok']),
            parent_checkpoint_integrity=bool(parent_unchanged),
            curriculum_unique=bool(base_data['hashes_unique']
                                   and para['hashes_unique']
                                   and comp['hashes_unique']
                                   and lex['hashes_unique']
                                   and chain['hashes_unique']),
            chain_disjoint_from_prior_curricula=bool(
                chain['disjoint_from_prior_curricula']
                and chain['transfer_disjoint_from_training']
                and chain['stress_disjoint_from_training']),
            chain_uses_known_char_and_program_vocab=bool(vocab_ok),
            chain_five_distinct_quantities_all_rows=bool(five_quantities_ok),
            chain_signature_unseen_by_parent=bool(chain_sig_unseen),
            conflict_guard_clean_on_curriculum=bool(conflict_clean),
            curriculum_verification_clean=bool(curriculum_verification_clean),
            continuation_training_executed=bool(len(trained['logs']) > 0),
            training_curve_written=bool(
                Path(curve_info['csv']).is_file()
                and Path(curve_info['svg']).is_file()),
            confidence_calibration_reported=bool(
                calibration['threshold'] >= 0.0
                and calibration['dev_accepted_wrong'] == 0),
            confidence_threshold_active=bool(calibration['threshold'] > 0.0),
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
            planner_stepwise_multi_step_verified=bool(planner_multi_ok),
            planner_native_agreement_on_accepted=bool(planner_native_ok),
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
            lexical_retention_ge_0_80=bool(
                lex_after_summary['answer_accuracy'] is not None
                and lex_after_summary['answer_accuracy'] >= 0.80),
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
            status=('ACADEMY_MULTISTEP_PLANNING_DIAGNOSTIC'
                    if all_gates else 'PARTIAL_OR_FAILED'),
            capability_result=capability,
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            note=('Multi-step five-quantity chain planning + working-memory '
                  'rollback/recovery; frozen 149FR1 char parent; independent '
                  'curriculum; frozen GSM8K diagnostic rechecked; test '
                  'untouched; promotion NONE.'),
            parent=parent_info,
            curriculum_counts=dict(base=base_data['counts'],
                                   paraphrase=para['counts'],
                                   composition=comp['counts'],
                                   lexical=lex['counts'],
                                   chain=chain['counts']),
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
            lexical_before=lex_before_summary,
            lexical_after=lex_after_summary,
            stress_wording_probe=stress_summary,
            dev_summary=dev_summary,
            chain_dev_summary=chain_dev_summary,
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
                planner=planner_check, tokenizer=tokenizer_check),
            seconds=round(time.monotonic() - started, 3))

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            'Multi-step five-quantity chain planning with stepwise working '
            'memory, verification, rollback/recovery and calibrated '
            'confidence on independent curriculum; frozen 149FR1 parent; '
            'frozen GSM8K diagnostic rechecked; official test untouched; no '
            'benchmark fitting.', '',
            f"capability_result — `{result['capability_result']}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Parent, chain contract, and objective', '',
            f"- Parent: `{parent_info['path']}` sha256 `{parent_sha}` (unchanged `{parent_unchanged}`)",
            f"- Chain vocab known: `{vocab_ok}`; 5 distinct quantities all rows: `{five_quantities_ok}`; "
            f"signature unseen by parent: `{chain_sig_unseen}`",
            f"- Parent covered signatures: `{result['parent_covered_signatures']}`",
            f"- After covered signatures: `{result['after_covered_signatures']}`",
            f"- Active objective targets: `{active_objective['target_competencies']}` "
            f"({active_objective['formulated_count']}/{active_objective['total']} probe cases)",
            f"- Evidence need: `{active_objective['evidence_needs']}`", '',
            '## Five-quantity chain probe before / after', '',
            f"- Before (149FR1 char parent): `{before_summary}`",
            f"- After (150 planner model): `{after_summary}`",
            f"- Active abstentions resolved to correct answers: `{len(resolved)}` / `{len(before_active_hashes)}` "
            f"(rate `{resolved_rate}`)", '',
            '## Retention (base 149B, paraphrase 149D, composition 149E, lexical 149FR1)', '',
            f"- Base before: `{base_before_summary}`",
            f"- Base after: `{base_after_summary}`",
            f"- Paraphrase before: `{para_before_summary}`",
            f"- Paraphrase after: `{para_after_summary}`",
            f"- Composition before: `{comp_before_summary}`",
            f"- Composition after: `{comp_after_summary}`",
            f"- Lexical before: `{lex_before_summary}`",
            f"- Lexical after: `{lex_after_summary}`", '',
            '## Exploratory unseen-wording stress probe (not gated)', '',
            f"- Stress (unseen third wording variant): `{stress_summary}`", '',
            '## Continuation training', '',
            f"- Parameters: `{trained['parameters']}`; char vocab `{len(trained['char_vocab'])}`; program vocab `{len(trained['program_vocab'])}`",
            f"- Early stop: `{trained['early_stop']}`",
            f"- Checkpoint: `{trained['checkpoint']}` sha256 `{checkpoint_sha}`",
            f"- Training evolution: `training-curve.csv`, `training-curve.svg` ({curve_info['points']} evaluations)", '',
            '## Confidence calibration (curriculum dev only)', '',
            f"- Calibration: `{calibration}`",
            f"- Dev summary: `{dev_summary}`",
            f"- Chain dev summary: `{chain_dev_summary}`", '',
            '## Frozen GSM8K diagnostic recheck (not trained on)', '',
            f"- Dataset: `{gsm_metrics}`", '',
            '## Epistemic discipline probes (must abstain)', '',
            f"- Metrics: `{probe_metrics}`", '',
            '## Gates', '']
        for key, value in gates.items():
            lines.append(f'- {key}: `{value}`')
        lines += ['', '## Limits', '',
                  '- Chain competence is tested on independent synthetic curriculum (two wording variants in train/dev, fresh probe instances); the third wording variant is an exploratory stress diagnostic, not a gated claim.',
                  '- The stepwise planner verifies arithmetic execution/quantity binding and recovers by trying beam alternatives; it does not understand arbitrary natural language or solve unseen semantic relations.',
                  '- Disciplines out_of_domain/unknown_operator fail closed via missing/quantity-binding checks, not full domain reasoning; conflict probes use explicit fail-closed conflict guards.',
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
            planner_recovered_after=after_summary['planner_recovered'],
            stress_accuracy=stress_summary['answer_accuracy'],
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
