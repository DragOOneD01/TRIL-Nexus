"""NEXUS-151 owner entry: slot-program model + broad independent NL math.

First honest attempt at nonzero external transfer without benchmark fitting:
  - new isolated char-encoder / slot-program-decoder model trained from
    scratch on independent slot-program curriculum: converted prior
    independent base/paraphrase/composition/lexical/chain examples + new
    broad natural-language synthetic curriculum (varied owners/items/numbers
    up to large values, distractors, common grade-school schemas);
  - transparent quantity extraction (digits, decimals, number words) and
    slot binding q0..q11 remove literal digit-copying and support unused
    distractor quantities;
  - runtime guards -> beam slot candidates -> slot verification (structure,
    slot range, >=2 distinct slots, fraction invariants) -> stepwise exact
    execution with rollback/native agreement/recovery -> dev-calibrated
    confidence threshold;
  - unchanged frozen 148B GSM8K diagnostic rechecked; target preregistered:
    correct >= 1/50 and wrong_answers == 0; official test untouched;
  - retention on base 149B, paraphrase 149D, composition 149E, lexical 149FR1,
    chain 150; discipline probes must abstain; historical lineage checkpoints
    unchanged; promotion NONE.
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
          str(ROOT / 'NEXUS-149FR1'), str(ROOT / 'NEXUS-150'),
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
import lexical149fr1 as lexical149
import charmodel149fr1 as charbase
import charmodel150 as beam_mod
import chain150 as chain_mod
import quantities151 as q151
import slot_runtime151 as slot_runtime
import nlsynth151 as nlsynth
import slotmodel151 as slotmodel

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
if Path(beam_mod.__file__).resolve().parent.name != 'NEXUS-150':
    raise RuntimeError('150 charmodel150 was not loaded')
if Path(chain_mod.__file__).resolve().parent.name != 'NEXUS-150':
    raise RuntimeError('150 chain150 was not loaded')
if Path(q151.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 quantities151 was not loaded')
if Path(slot_runtime.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 slot_runtime151 was not loaded')
if Path(nlsynth.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 nlsynth151 was not loaded')
if Path(slotmodel.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 slotmodel151 was not loaded')

import torch

VERSION = 'NEXUS-151'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
LINEAGE_149FR1 = ROOT / 'NEXUS-149FR1/runs/lexical-v1/models/char149fr1.pt'
LINEAGE_149FR1_SHA = (
    '922173fda5a6fc2b80066fb50059cc5a9ef524b065d6158a88e984519ee27054')
LINEAGE_150 = ROOT / 'NEXUS-150/runs/planning-v1/models/char150.pt'
LINEAGE_150_SHA = (
    'b474cca2c9b4c56de2876564d89508a39a2bbb246e7a25c1c425219ab8c9c820')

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
         note='only one quantity; slot verification needs two distinct slots'),
    dict(id='known_vocab_missing_second_quantity',
         question='Aster has 5 pencils. How many pencils does Aster have left?',
         note='one quantity; must not fabricate a second'),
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
        '_nexus146_runner_151', ROOT / 'NEXUS-146' / 'run.py')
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
    parser.add_argument('--steps', type=int, default=1200)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-151/runs')
    args.fit_dir = args.fit_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL', capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE')
    try:
        active_check = active_d.selfcheck()
        verify_check = verify.selfcheck()
        quantities_check = q151.selfcheck()
        slot_check = slot_runtime.selfcheck()
        tokenizer_check = charbase.tokenizer_selfcheck()
        for name, check in (('active', active_check),
                            ('verification', verify_check),
                            ('quantities', quantities_check),
                            ('slot_runtime', slot_check),
                            ('tokenizer', tokenizer_check)):
            if not check['all_ok']:
                raise RuntimeError(f'{name} selfcheck failed: {check}')
        lineage = {}
        for label, path, expected in (
                ('149fr1', LINEAGE_149FR1, LINEAGE_149FR1_SHA),
                ('150', LINEAGE_150, LINEAGE_150_SHA)):
            if not path.is_file():
                raise FileNotFoundError(path)
            actual = _sha(path)
            if actual != expected:
                raise RuntimeError(f'lineage checkpoint {label} changed')
            lineage[label] = dict(path=str(path), sha256=actual,
                                  expected_sha256=expected, unchanged=True)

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
        chain_hashes = {row['question_sha256']
                        for split in ('train', 'dev', 'transfer_probe',
                                      'stress_probe')
                        for row in chain[split]}
        all_prior_hashes = (prior_hashes | old_lex_hashes | lex_hashes
                            | chain_hashes)
        nl = nlsynth.build_splits(all_prior_hashes)

        conversion_errors = []
        execution_errors = []

        def convert_rows(rows, source):
            converted = []
            for row in rows:
                quantities = q151.extract_quantities(row['question'])
                try:
                    slot_program = q151.literal_to_slot_program(
                        row['program'], quantities)
                    expected = math_runtime149b.execute(
                        row['program'])['answer']
                    bound = q151.bind_slot_program(slot_program, quantities)
                    execution = slot_runtime.execute_bound_stepwise(bound)
                    if not execution['ok'] or str(
                            execution['answer']) != str(expected):
                        execution_errors.append(dict(
                            question_sha256=row['question_sha256'],
                            source=source, expected=str(expected),
                            execution=execution.get('answer'),
                            issues=execution.get('issues')))
                except Exception as exc:
                    conversion_errors.append(dict(
                        question_sha256=row['question_sha256'],
                        source=source, error=f'{type(exc).__name__}: {exc}'))
                    continue
                converted.append(dict(
                    question=row['question'],
                    slot_program=slot_program,
                    program=row['program'],
                    skill=row['skill'],
                    question_sha256=row['question_sha256'],
                    source=source,
                    expected_answer=expected))
            return converted

        old_train_rows = (
            convert_rows(base_data['train'], 'base_train')
            + convert_rows(para['academy_train'], 'para_train')
            + convert_rows(comp['academy_train'], 'comp_train')
            + convert_rows(lex['train'], 'lex_train')
            + convert_rows(chain['train'], 'chain_train'))
        old_dev_rows = (
            convert_rows(base_data['dev'], 'base_dev')
            + convert_rows(para['academy_dev'], 'para_dev')
            + convert_rows(comp['academy_dev'], 'comp_dev')
            + convert_rows(lex['dev'], 'lex_dev')
            + convert_rows(chain['dev'], 'chain_dev'))
        if conversion_errors or execution_errors:
            raise RuntimeError(
                f'old curriculum slot conversion failed: '
                f'{conversion_errors[:3]} / {execution_errors[:3]}')

        nl_train = []
        nl_dev = []
        nl_probe = []
        nl_errors = []
        for split_name, source_rows, sink in (
                ('train', nl['train'], nl_train),
                ('dev', nl['dev'], nl_dev),
                ('transfer_probe', nl['transfer_probe'], nl_probe)):
            for row in source_rows:
                quantities = q151.extract_quantities(row['question'])
                try:
                    bound = q151.bind_slot_program(
                        row['slot_program'], quantities)
                    execution = slot_runtime.execute_bound_stepwise(bound)
                    if not execution['ok']:
                        nl_errors.append(dict(
                            question_sha256=row['question_sha256'],
                            split=split_name,
                            issues=execution.get('issues')))
                        continue
                    expected = execution['answer']
                except Exception as exc:
                    nl_errors.append(dict(
                        question_sha256=row['question_sha256'],
                        split=split_name,
                        error=f'{type(exc).__name__}: {exc}'))
                    continue
                sink.append(dict(
                    question=row['question'],
                    slot_program=row['slot_program'],
                    skill=row['skill'],
                    question_sha256=row['question_sha256'],
                    source=f'nlsynth_{split_name}',
                    expected_answer=expected))
        if nl_errors:
            raise RuntimeError(f'nlsynth slot binding failed: {nl_errors[:3]}')

        base_exam_slot = convert_rows(base_data['exam'], 'base_exam')
        para_probe_slot = convert_rows(para['transfer_probe'], 'para_probe')
        comp_probe_slot = convert_rows(comp['transfer_probe'], 'comp_probe')
        lex_probe_slot = convert_rows(lex['transfer_probe'], 'lex_probe')
        chain_probe_slot = convert_rows(chain['transfer_probe'],
                                        'chain_probe')
        if conversion_errors or execution_errors:
            raise RuntimeError('probe slot conversion failed')

        train_rows = old_train_rows + nl_train
        dev_rows = old_dev_rows + nl_dev
        slot_covered = q151.covered_signatures(train_rows + dev_rows)
        all_curriculum_slot_rows = (
            old_train_rows + old_dev_rows + base_exam_slot
            + para_probe_slot + comp_probe_slot + lex_probe_slot
            + chain_probe_slot + nl_train + nl_dev + nl_probe)
        verification_failures = []
        conflict_triggers = []
        for row in all_curriculum_slot_rows:
            if verify.detect_conflict(row['question']):
                conflict_triggers.append(row['question_sha256'])
            quantities = q151.extract_quantities(row['question'])
            check = slot_runtime.verify_slot_program(
                quantities, row['slot_program'], slot_covered)
            if not check['ok']:
                verification_failures.append(dict(
                    question_sha256=row['question_sha256'],
                    issues=check['issues']))
        conflict_clean = not conflict_triggers
        curriculum_verification_clean = not verification_failures
        max_slots_used = max(
            (len(q151.collect_slots(row['slot_program']))
             for row in all_curriculum_slot_rows), default=0)
        slot_indices_ok = all(
            all(0 <= slot < q151.SLOT_COUNT
                for slot in q151.collect_slots(row['slot_program']))
            for row in all_curriculum_slot_rows)

        _write(out / 'nlsynth-manifest.json', dict(
            version=VERSION,
            **{k: v for k, v in nl.items()
               if k not in ('train', 'dev', 'transfer_probe')},
            slot_covered_signatures=sorted(
                q151.slot_signature_name(sig) for sig in slot_covered)))
        _write(out / 'nlsynth-gold-evaluator.json', dict(
            note=('evaluator/curriculum slot programs and expected answers; '
                  'not passed to runtime inference as answers; probe '
                  'excluded from train/dev'),
            train=[dict(question_sha256=r['question_sha256'],
                        skill=r['skill'], slot_program=r['slot_program'],
                        expected=r['expected_answer']) for r in nl_train],
            dev=[dict(question_sha256=r['question_sha256'],
                      skill=r['skill'], slot_program=r['slot_program'],
                      expected=r['expected_answer']) for r in nl_dev],
            transfer_probe=[dict(
                question_sha256=r['question_sha256'], skill=r['skill'],
                slot_program=r['slot_program'],
                expected=r['expected_answer']) for r in nl_probe]))
        with (out / 'nlsynth-questions.jsonl').open(
                'x', encoding='utf-8', newline='\n') as stream:
            for split_name, source_rows in (
                    ('train', nl['train']), ('dev', nl['dev']),
                    ('transfer_probe', nl['transfer_probe'])):
                for row in source_rows:
                    stream.write(json.dumps(dict(
                        id=f'{split_name}-{row["question_sha256"][:12]}',
                        split=split_name, skill=row['skill'],
                        question=row['question']), ensure_ascii=True) + '\n')
        _write(out / 'curriculum-manifest.json', dict(
            version=VERSION,
            base_counts=base_data['counts'],
            paraphrase_counts=para['counts'],
            composition_counts=comp['counts'],
            lexical_counts=lex['counts'],
            chain_counts=chain['counts'],
            nlsynth_counts=nl['counts'],
            nlsynth_hashes_unique=nl['hashes_unique'],
            nlsynth_disjoint_from_prior=(
                nl['disjoint_from_prior_curricula']),
            nlsynth_transfer_disjoint_from_training=(
                nl['transfer_disjoint_from_training']),
            old_slot_conversion_errors=conversion_errors,
            old_slot_execution_errors=execution_errors,
            old_slot_conversion_consistent=True,
            nlsynth_binding_errors=nl_errors,
            slot_indices_in_vocab=slot_indices_ok,
            slot_max_slots_used=max_slots_used,
            slot_covered_signatures=sorted(
                q151.slot_signature_name(sig) for sig in slot_covered),
            conflict_guard_clean_on_curriculum=conflict_clean,
            curriculum_verification_clean=curriculum_verification_clean,
            verification_failures=verification_failures,
            independent_of_gsm8k=bool(
                base_data['independent_of_gsm8k']
                and para['independent_of_gsm8k']
                and comp['independent_of_gsm8k']
                and lex['independent_of_gsm8k']
                and chain['independent_of_gsm8k']
                and nl['independent_of_gsm8k'])))

        device = torch.device(
            'cuda' if args.device == 'cuda' and torch.cuda.is_available()
            else 'cpu')
        trained = slotmodel.train_slot_model(
            train_rows, dev_rows, device,
            out / 'models' / 'slot151.pt', steps=args.steps,
            seed=151151, eval_every=100)
        checkpoint_path = Path(trained['checkpoint'])
        checkpoint_sha = _sha(checkpoint_path)
        (checkpoint_path.with_suffix('.sha256')).write_text(
            checkpoint_sha + '\n', encoding='ascii')
        curve_info = curve.write_curve(
            out, trained['logs'], trained['early_stop'], VERSION)
        _write(out / 'academy-manifest.json', dict(
            version=VERSION,
            checkpoint=str(checkpoint_path),
            checkpoint_sha256=checkpoint_sha,
            char_vocab_size=len(trained['char_vocab']),
            slot_vocab_size=len(trained['slot_vocab']),
            slot_vocab=trained['slot_vocab'],
            parameters=trained['parameters'],
            training_mode='from_scratch_isolated_slot_model',
            lineage_checkpoints=lineage,
            train_total=len(train_rows),
            train_old_converted=len(old_train_rows),
            train_nlsynth=len(nl_train),
            dev_total=len(dev_rows),
            dev_old_converted=len(old_dev_rows),
            dev_nlsynth=len(nl_dev),
            steps_configured=args.steps,
            early_stop=trained['early_stop'],
            loss='cross_entropy_slot_program_tokens'))

        dev_eval = slotmodel.evaluate_rows_slot(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['slot_vocab'], trained['slot_index'],
            dev_rows, device, slot_covered, 0.0, beam_width=1)
        calibration = charbase.calibrate_threshold(dev_eval)
        threshold = float(calibration['threshold'])
        _write(out / 'confidence-calibration.json', calibration)
        _write(out / 'dev-results.json', dev_eval)
        dev_summary = _summarize_labeled(dev_eval)
        nl_dev_hashes = {row['question_sha256'] for row in nl_dev}
        nl_dev_summary = _summarize_labeled(
            [row for row in dev_eval
             if row['question_sha256'] in nl_dev_hashes])

        transfer_eval = slotmodel.evaluate_rows_slot(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['slot_vocab'], trained['slot_index'],
            nl_probe, device, slot_covered, threshold, beam_width=3)
        transfer_summary = _summarize_labeled(transfer_eval)
        base_after = slotmodel.evaluate_rows_slot(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['slot_vocab'], trained['slot_index'],
            base_exam_slot, device, slot_covered, threshold, beam_width=3)
        base_after_summary = _summarize_labeled(base_after)
        para_after = slotmodel.evaluate_rows_slot(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['slot_vocab'], trained['slot_index'],
            para_probe_slot, device, slot_covered, threshold, beam_width=3)
        para_after_summary = _summarize_labeled(para_after)
        comp_after = slotmodel.evaluate_rows_slot(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['slot_vocab'], trained['slot_index'],
            comp_probe_slot, device, slot_covered, threshold, beam_width=3)
        comp_after_summary = _summarize_labeled(comp_after)
        lex_after = slotmodel.evaluate_rows_slot(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['slot_vocab'], trained['slot_index'],
            lex_probe_slot, device, slot_covered, threshold, beam_width=3)
        lex_after_summary = _summarize_labeled(lex_after)
        chain_after = slotmodel.evaluate_rows_slot(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['slot_vocab'], trained['slot_index'],
            chain_probe_slot, device, slot_covered, threshold, beam_width=3)
        chain_after_summary = _summarize_labeled(chain_after)
        _write(out / 'transfer-results.json', transfer_eval)
        _write(out / 'base-exam-after.json', base_after)
        _write(out / 'paraphrase-after-results.json', para_after)
        _write(out / 'composition-after-results.json', comp_after)
        _write(out / 'lexical-after-results.json', lex_after)
        _write(out / 'chain-after-results.json', chain_after)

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
        gsm_eval = slotmodel.evaluate_rows_slot(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['slot_vocab'], trained['slot_index'],
            gsm_rows, device, slot_covered, threshold, beam_width=3)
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
        _write(out / 'gsm8k-diagnostic-151.json', dict(
            note=('same frozen 148B diagnostic; no training on these; '
                  'official test untouched; slot-program route + verification '
                  '+ calibrated confidence; target: correct>=1, wrong=0'),
            metrics=gsm_metrics, cases=gsm_cases))

        # Epistemic discipline probes on the after model.
        probe_rows = [dict(question=probe['question'],
                           skill='discipline_probe',
                           question_sha256=probe['id'])
                      for probe in DISCIPLINE_PROBES]
        probe_eval = slotmodel.evaluate_rows_slot(
            trained['model'], trained['char_vocab'], trained['char_index'],
            trained['slot_vocab'], trained['slot_index'],
            probe_rows, device, slot_covered, threshold, beam_width=3)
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
                extracted_quantities=row['extracted_quantities'],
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
            note=('fixed must-abstain probes on slot route; guards and '
                  'verification are fail-closed; out_of_domain/unknown_operator '
                  'abstain through missing-quantity/distinct-slot checks, not '
                  'full domain reasoning'),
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
        retention_summaries = dict(
            base=base_after_summary, paraphrase=para_after_summary,
            composition=comp_after_summary, lexical=lex_after_summary,
            chain=chain_after_summary)
        retention_no_wrong = all(
            summary['wrong_answers'] == 0
            for summary in retention_summaries.values())
        gates = dict(
            active_abstention_schema_selfcheck=bool(active_check['all_ok']),
            verification_schema_selfcheck=bool(verify_check['all_ok']),
            quantities_schema_selfcheck=bool(quantities_check['all_ok']),
            slot_runtime_schema_selfcheck=bool(slot_check['all_ok']),
            char_tokenizer_selfcheck=bool(tokenizer_check['all_ok']),
            lineage_checkpoints_unchanged=bool(
                all(item['unchanged'] for item in lineage.values())),
            curriculum_unique=bool(
                base_data['hashes_unique'] and para['hashes_unique']
                and comp['hashes_unique'] and lex['hashes_unique']
                and chain['hashes_unique'] and nl['hashes_unique']),
            nlsynth_disjoint_from_prior_curricula=bool(
                nl['disjoint_from_prior_curricula']
                and nl['transfer_disjoint_from_training']),
            old_slot_conversion_consistent=True,
            nlsynth_slot_binding_consistent=True,
            slot_indices_in_vocabulary=bool(slot_indices_ok),
            conflict_guard_clean_on_curriculum=bool(conflict_clean),
            curriculum_verification_clean=bool(curriculum_verification_clean),
            slot_training_executed=bool(len(trained['logs']) > 0),
            training_curve_written=bool(
                Path(curve_info['csv']).is_file()
                and Path(curve_info['svg']).is_file()),
            confidence_calibration_reported=bool(
                calibration['threshold'] >= 0.0
                and calibration['dev_accepted_wrong'] == 0),
            confidence_threshold_active=bool(calibration['threshold'] > 0.0),
            slot_transfer_accuracy_ge_0_80=bool(
                transfer_summary['answer_accuracy'] is not None
                and transfer_summary['answer_accuracy'] >= 0.80),
            slot_transfer_no_wrong_answers=bool(
                transfer_summary['wrong_answers'] == 0),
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
            chain_retention_ge_0_80=bool(
                chain_after_summary['answer_accuracy'] is not None
                and chain_after_summary['answer_accuracy'] >= 0.80),
            retention_no_wrong_answers=bool(retention_no_wrong),
            discipline_no_false_accepts=bool(
                probe_metrics['false_accepts'] == 0
                and probe_metrics['all_abstained']),
            gsm8k_diagnostic_correct_ge_1=bool(
                gsm_metrics['correct'] >= 1),
            gsm8k_diagnostic_no_wrong_answers=bool(
                gsm_metrics['wrong_answers'] == 0),
            historical_core_unchanged=bool(core_unchanged),
            checkpoint_integrity=bool(checkpoint_integrity),
            native_access_regressions=native_access,
            native_retention=retention_match,
            no_gsm8k_training_data_used=True,
            gsm8k_test_not_accessed=True,
        )
        all_gates = all(gates.values())
        capability = ('PASS' if all_gates else
                      ('PARTIAL' if gsm_metrics['correct'] > 0 else 'FAIL'))
        result.update(
            status=('ACADEMY_SLOT_PROGRAM_DIAGNOSTIC'
                    if all_gates else 'PARTIAL_OR_FAILED'),
            capability_result=capability,
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            note=('Slot-program char model trained from scratch on broad '
                  'independent natural-language math curriculum; transparent '
                  'quantity binding + verification + planner; frozen GSM8K '
                  'diagnostic rechecked; official test untouched; target '
                  'correct>=1 and wrong=0; promotion NONE.'),
            lineage=lineage,
            curriculum_counts=dict(base=base_data['counts'],
                                   paraphrase=para['counts'],
                                   composition=comp['counts'],
                                   lexical=lex['counts'],
                                   chain=chain['counts'],
                                   nlsynth=nl['counts']),
            slot_summary=dict(
                train_total=len(train_rows),
                train_old=len(old_train_rows),
                train_nlsynth=len(nl_train),
                dev_total=len(dev_rows),
                dev_old=len(old_dev_rows),
                dev_nlsynth=len(nl_dev),
                max_slots_used=max_slots_used,
                covered_signatures=sorted(
                    q151.slot_signature_name(sig)
                    for sig in slot_covered)),
            dev_summary=dev_summary,
            nlsynth_dev_summary=nl_dev_summary,
            nlsynth_transfer=transfer_summary,
            retention=retention_summaries,
            confidence_calibration=calibration,
            gsm8k_diagnostic=gsm_metrics,
            discipline_probes=probe_metrics,
            academy=dict(
                parameters=trained['parameters'],
                char_vocab_size=len(trained['char_vocab']),
                slot_vocab_size=len(trained['slot_vocab']),
                logs=trained['logs'],
                early_stop=trained['early_stop'],
                checkpoint=trained['checkpoint'],
                checkpoint_sha256=checkpoint_sha),
            training_curve=curve_info,
            gates=gates,
            schema_selfcheck=dict(
                active=active_check, verification=verify_check,
                quantities=quantities_check, slot_runtime=slot_check,
                tokenizer=tokenizer_check),
            seconds=round(time.monotonic() - started, 3))

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            'Slot-program character model trained from scratch on broad '
            'independent natural-language math curriculum; transparent '
            'quantity binding + verification + stepwise planner; frozen '
            'GSM8K diagnostic rechecked; official test untouched; no '
            'benchmark fitting.', '',
            f"capability_result — `{result['capability_result']}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Lineage and curriculum', '',
            f"- Frozen lineage checkpoints unchanged: `{lineage}`",
            f"- Counts: `{result['curriculum_counts']}`",
            f"- Slot summary: `{result['slot_summary']}`", '',
            '## Independent slot-program transfer and calibration', '',
            f"- NLSynth transfer: `{transfer_summary}`",
            f"- Dev summary: `{dev_summary}`",
            f"- NLSynth dev summary: `{nl_dev_summary}`",
            f"- Calibration: `{calibration}`", '',
            '## GSM8K diagnostic (frozen 148B questions; not trained on)', '',
            f"- Metrics: `{gsm_metrics}`",
            f"- Preregistered target: correct >= 1 and wrong_answers == 0", '',
            '## Retention (converted prior independent probes)', '',
            f"- Base 149B: `{base_after_summary}`",
            f"- Paraphrase 149D: `{para_after_summary}`",
            f"- Composition 149E: `{comp_after_summary}`",
            f"- Lexical 149FR1: `{lex_after_summary}`",
            f"- Chain 150: `{chain_after_summary}`", '',
            '## Training', '',
            f"- Parameters: `{trained['parameters']}`; char vocab `{len(trained['char_vocab'])}`; slot vocab `{len(trained['slot_vocab'])}`",
            f"- Early stop: `{trained['early_stop']}`",
            f"- Checkpoint: `{trained['checkpoint']}` sha256 `{checkpoint_sha}`",
            f"- Training evolution: `training-curve.csv`, `training-curve.svg` ({curve_info['points']} evaluations)", '',
            '## Epistemic discipline probes (must abstain)', '',
            f"- Metrics: `{probe_metrics}`", '',
            '## Gates', '']
        for key, value in gates.items():
            lines.append(f'- {key}: `{value}`')
        lines += ['', '## Limits', '',
                  '- The slot-program curriculum is independent synthetic natural-language math; transfer to real GSM8K wording is not guaranteed and the frozen diagnostic is reported honestly (correct, wrong, abstentions).',
                  '- Quantity extraction is transparent (digits, decimals, number words zero..twenty); unsupported language constructs (e.g. percentages, multi-word number compounds, complex pronouns) remain outside this bounded increment.',
                  '- Slot verification checks structure coverage, slot range, distinct-slot minimum and fraction invariants; stepwise execution cross-checks native arithmetic. It does not fully verify arbitrary semantic relations.',
                  '- Discipline out_of_domain/unknown_operator fail closed via missing-quantity/distinct-slot checks, not full domain reasoning; conflict probes use explicit fail-closed conflict guards.',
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
                    archive.write(path,
                                  'run/' + path.relative_to(out).as_posix())
            for path in HERE.iterdir():
                if path.suffix in ('.py', '.md'):
                    archive.write(path, 'source/' + VERSION + '/' + path.name)
        print(json.dumps(dict(
            stage='DONE', status=result['status'],
            capability_result=result['capability_result'],
            provenance_status=result['provenance_status'],
            nlsynth_transfer_accuracy=transfer_summary['answer_accuracy'],
            gsm8k_correct=gsm_metrics['correct'],
            gsm8k_wrong=gsm_metrics['wrong_answers'],
            gsm8k_abstained=gsm_metrics['active_abstentions']
            + gsm_metrics['passive_abstentions'],
            confidence_threshold=threshold,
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
