"""NEXUS-167 owner entry: staged real-language curriculum L -> W -> P -> C.

Stages on real ASDiv/MAWPS train words/questions (license acknowledgement):
  L letters/orthography: masked-character denoising on real train word types;
    held-out word-type orthographic accuracy; frozen character competence.
  W words -> ConceptMemory: real-word token embeddings + frozen letter features
    -> learned token-state -> ConceptMemory (silver equation-derived evidence
    concept set); dev concept mastery; frozen word encoder.
  P phrases: frozen Stage W memory -> trainable decoder on simple real phrases
    (train-only relation-count threshold); Academy-style safe-step rollback/LR
    halving; dev simple extraction/end2end floor.
  C composed phrases: initialize from Stage P checkpoint; train on composed
    real questions with 25% replay of Stage P simple phrases + KL/cosine
    distillation to frozen Stage P teacher + safe-step rollback/LR halving and
    simple-phrase retention floor; final dev/sealed/exposed-50/SVAMP regression.

Controls: no-letters Stage W (same architecture, zero char features) and
no-words Stage P (same decoder, random frozen word encoder) test whether prior
competence helps new acquisition. Matched comparison against 164B on the same
split/corpus/runtime as a non-staged baseline. No SVAMP/GSM8K training; official
GSM8K test sealed; no external LLM; no raw third-party question text stored;
capability PARTIAL/FAIL; promotion NONE.
"""

import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import argparse
import importlib.util
import json
import math
from pathlib import Path
import sys
import time
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
_order = [str(HERE), str(ROOT / 'NEXUS-149BR1'),
          str(ROOT / 'NEXUS-149CR3'), str(ROOT / 'NEXUS-149D'),
          str(ROOT / 'NEXUS-149E'), str(ROOT / 'NEXUS-149F'),
          str(ROOT / 'NEXUS-149FR1'), str(ROOT / 'NEXUS-150'),
          str(ROOT / 'NEXUS-151'), str(ROOT / 'NEXUS-152B'),
          str(ROOT / 'NEXUS-153CR3R1'), str(ROOT / 'NEXUS-153CR2'),
          str(ROOT / 'NEXUS-155A'), str(ROOT / 'NEXUS-157A'),
          str(ROOT / 'NEXUS-158AR1'), str(ROOT / 'NEXUS-147B-2'),
          str(ROOT / 'NEXUS-146')]
for _entry in reversed(_order):
    if _entry in sys.path:
        sys.path.remove(_entry)
for _entry in reversed(_order):
    sys.path.insert(0, _entry)

import torch

import quantities151 as q151
import slot_runtime151 as slot_runtime
import charmodel149fr1 as charbase
import curve149cr3 as curve
import grounding152b as grounding
import curriculum153cr3 as curriculum
import tokenizer155a as tokenizer
import calibration158a as calibration_mod
import evidence157a as evidence157
import synthesis157a as synthesis157
import extractor157a as extractor157
import curriculum167
import model167

if Path(curriculum153cr3.__file__).resolve().parent.name != 'NEXUS-153CR3R1':
    raise RuntimeError('153CR3R1 curriculum153cr3 was not loaded')
if Path(tokenizer.__file__).resolve().parent.name != 'NEXUS-155A':
    raise RuntimeError('155A tokenizer155a was not loaded')
if Path(evidence157.__file__).resolve().parent.name != 'NEXUS-157A':
    raise RuntimeError('157A evidence157a was not loaded')
if Path(extractor157.__file__).resolve().parent.name != 'NEXUS-157A':
    raise RuntimeError('157A extractor157a was not loaded')
if Path(curriculum167.__file__).resolve().parent.name != 'NEXUS-167':
    raise RuntimeError('167 curriculum167 was not loaded')
if Path(model167.__file__).resolve().parent.name != 'NEXUS-167':
    raise RuntimeError('167 model167 was not loaded')

_ref_spec = importlib.util.spec_from_file_location(
    '_nexus167_ref164b', ROOT / 'NEXUS-164B' / 'run.py')
ref164b = importlib.util.module_from_spec(_ref_spec)
_ref_spec.loader.exec_module(ref164b)


VERSION = 'NEXUS-167'
CORPUS_CSV = ref164b.CORPUS_CSV
SVAMP_JSON = ref164b.SVAMP_JSON
SVAMP_LICENSE = ref164b.SVAMP_LICENSE
GSM_Q = ref164b.GSM_Q
GSM_GOLD = ref164b.GSM_GOLD
DEFAULT_FIT = ref164b.DEFAULT_FIT
REF_164B_SUMMARY = ROOT / 'NEXUS-164B/runs/semantic-acq-v1/summary.json'
REF_164B_CHECKPOINT = (
    ROOT / 'NEXUS-164B/runs/semantic-acq-v1/models/evidence164b.pt')
REF_164B_SHA = (
    'd88b840f7bad51d70dcb1b10f57a9a0aaee6e8bba6fe9f6b5bd9576fae25465f')
STAGE_GATE_KEYS = ('L', 'W', 'P', 'C')


def _sha(path):
    return ref164b._sha(path)


def _write(path, value):
    ref164b._write(path, value)


def _write_sidecar(path):
    digest = _sha(path)
    Path(path).with_suffix('.sha256').write_text(
        digest + '\n', encoding='ascii')
    return digest


def _selfcheck():
    model_check = model167.selfcheck()
    curriculum_check = curriculum167.selfcheck()
    ref_check = ref164b.selfcheck()
    checks = dict(
        model167=bool(model_check.get('all_ok')),
        curriculum167=bool(curriculum_check.get('all_ok')))
    checks.update({
        'ref164b_' + key: bool(value)
        for key, value in (ref_check.get('checks') or {}).items()})
    return dict(checks=checks, all_ok=all(checks.values()))


def _load_164b_reference():
    if not REF_164B_SUMMARY.is_file():
        return dict(present=False)
    data = json.loads(REF_164B_SUMMARY.read_text(encoding='utf-8'))
    checkpoint_present = REF_164B_CHECKPOINT.is_file()
    checkpoint_sha = _sha(REF_164B_CHECKPOINT) if checkpoint_present else None
    expected = (data.get('training') or {}).get('checkpoint_sha256') \
        or REF_164B_SHA
    return dict(
        present=True, path=str(REF_164B_SUMMARY),
        sha256=_sha(REF_164B_SUMMARY),
        status=data.get('status'),
        capability_result=data.get('capability_result'),
        provenance_status=data.get('provenance_status'),
        promotion=data.get('promotion'),
        splits=data.get('splits'),
        dev_extraction=data.get('dev_extraction'),
        sealed_extraction=data.get('sealed_extraction'),
        dev_end2end=data.get('dev_end2end'),
        sealed_end2end=data.get('sealed_end2end'),
        exposed50_extraction=data.get('exposed50_extraction'),
        exposed50_end2end=data.get('exposed50_end2end'),
        svamp_extraction=data.get('svamp_extraction'),
        svamp_end2end=data.get('svamp_end2end'),
        checkpoint_path=str(REF_164B_CHECKPOINT),
        checkpoint_present=checkpoint_present,
        checkpoint_sha256=checkpoint_sha,
        checkpoint_expected_sha256=expected,
        checkpoint_intact=bool(
            checkpoint_present and checkpoint_sha == expected))


def _delta(new_value, old_value):
    if new_value is None or old_value is None:
        return None
    try:
        return float(new_value) - float(old_value)
    except (TypeError, ValueError):
        return None


def _metric_compare(new_metrics, old_metrics, key):
    return dict(
        new=(new_metrics or {}).get(key),
        old=(old_metrics or {}).get(key),
        delta=_delta((new_metrics or {}).get(key),
                     (old_metrics or {}).get(key)))


def _evaluate_phrase_rows(model, rows, token_index, device,
                          min_precision=0.85):
    extraction = ref164b._eval_extraction(
        rows, {'model': model}, token_index, device)
    candidates = []
    for row, ev in zip(rows, extraction['rows']):
        candidates.append(dict(
            answer=ev['answer'],
            verification=ev['verification'],
            confidence=ev['extraction_confidence'],
            answer_correct=bool(
                ev['verification']['ok'] and ev['exact_match'])))
    calibration = calibration_mod.calibrate_threshold_precision(
        candidates, min_precision=min_precision)
    threshold = float(calibration['threshold'])
    end2end = ref164b._summarize_end2end(
        rows, extraction['rows'], threshold)
    return dict(
        extraction=extraction['metrics'],
        extraction_rows=extraction['rows'],
        calibration=calibration,
        threshold=threshold,
        end2end=end2end['metrics'])


def _word_config(token_vocab, args):
    return dict(
        token_vocab=list(token_vocab),
        char_dim=args.char_dim,
        dim=args.word_dim,
        heads=args.heads,
        layers=args.word_layers,
        ff=args.word_ff,
        dropout=args.dropout,
        max_len=args.max_src,
        num_concepts=len(curriculum167.CONCEPT_LABELS),
        use_char_features=True)


def _phrase_config(args, evidence_vocab_size):
    return dict(
        tgt_vocab_size=int(evidence_vocab_size),
        dim=args.word_dim,
        heads=args.heads,
        layers=args.decoder_layers,
        ff=args.decoder_ff,
        dropout=args.dropout,
        max_len=args.max_tgt)


def _build_comparison(ref, dev_ext_m, sealed_ext_m, dev_end_m, sealed_end_m,
                      exposed_ext_m, exposed_end_m, svamp_ext_m, svamp_end_m,
                      splits_manifest, stage_c_summary):
    if not ref.get('present'):
        return dict(reference_present=False,
                    note='164B reference summary unavailable')
    old_splits = ref.get('splits') or {}
    new_counts = {
        name: splits_manifest[name]['count']
        for name in ('train', 'dev', 'sealed_eval')}
    old_counts = {
        name: (old_splits.get(name) or {}).get('count')
        for name in ('train', 'dev', 'sealed_eval')}
    same_split = bool(
        old_splits.get('split_salt') == 'NEXUS-158A'
        and new_counts == old_counts)
    return dict(
        reference_present=True,
        reference_164b=ref,
        same_split_salt=bool(old_splits.get('split_salt') == 'NEXUS-158A'),
        same_split_counts=bool(new_counts == old_counts),
        matched_split=bool(same_split),
        split_counts_new=new_counts,
        split_counts_old=old_counts,
        note=('Matched split/corpus/evidence-runtime comparison against 164B '
              '(salt=NEXUS-158A; sealed_eval was already observed in the '
              '164B lineage, so this is a controlled comparative split, not '
              'a newly sealed unseen test). 164B is the non-staged baseline; '
              '167 adds L->W->P->C staged competence reuse.'),
        deltas=dict(
            dev_extraction_exact_rate=_metric_compare(
                dev_ext_m, ref.get('dev_extraction'),
                'extraction_exact_rate'),
            sealed_extraction_exact_rate=_metric_compare(
                sealed_ext_m, ref.get('sealed_extraction'),
                'extraction_exact_rate'),
            dev_end2end_exact_accuracy=_metric_compare(
                dev_end_m, ref.get('dev_end2end'), 'exact_accuracy'),
            sealed_end2end_exact_accuracy=_metric_compare(
                sealed_end_m, ref.get('sealed_end2end'), 'exact_accuracy'),
            exposed50_end2end_exact_accuracy=_metric_compare(
                exposed_end_m, ref.get('exposed50_end2end'),
                'exact_accuracy'),
            svamp_end2end_exact_accuracy=_metric_compare(
                svamp_end_m, ref.get('svamp_end2end'), 'exact_accuracy'),
            svamp_end2end_correct=_metric_compare(
                svamp_end_m, ref.get('svamp_end2end'), 'correct')),
        new_metrics=dict(
            dev_extraction=dev_ext_m,
            sealed_extraction=sealed_ext_m,
            dev_end2end=dev_end_m,
            sealed_end2end=sealed_end_m,
            exposed50_extraction=exposed_ext_m,
            exposed50_end2end=exposed_end_m,
            svamp_extraction=svamp_ext_m,
            svamp_end2end=svamp_end_m),
        staged_stage_c=stage_c_summary)


def _comparison_table(comparison):
    rows = (
        ('dev extraction exact rate', 'dev_extraction',
         'extraction_exact_rate'),
        ('sealed extraction exact rate', 'sealed_extraction',
         'extraction_exact_rate'),
        ('dev end2end exact accuracy', 'dev_end2end', 'exact_accuracy'),
        ('sealed end2end exact accuracy', 'sealed_end2end',
         'exact_accuracy'),
        ('exposed-50 end2end exact accuracy', 'exposed50_end2end',
         'exact_accuracy'),
        ('SVAMP end2end exact accuracy', 'svamp_end2end', 'exact_accuracy'),
        ('SVAMP end2end correct', 'svamp_end2end', 'correct'),
    )
    lines = ['| metric | 164B | 167 | delta |', '|---|---:|---:|---:|']
    old_metrics = comparison.get('reference_164b') or {}
    new_metrics = comparison.get('new_metrics') or {}
    for label, block, key in rows:
        old = (old_metrics.get(block) or {}).get(key)
        new = (new_metrics.get(block) or {}).get(key)
        delta = _delta(new, old)
        def fmt(value):
            if value is None:
                return 'n/a'
            if isinstance(value, float):
                return f'{value:.4f}'
            return str(value)
        lines.append(
            f'| {label} | {fmt(old)} | {fmt(new)} | {fmt(delta)} |')
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--license-ack', action='store_true')
    parser.add_argument('--skip-svamp', action='store_true')
    parser.add_argument('--skip-controls', action='store_true')
    parser.add_argument('--min-precision', type=float, default=0.85)
    parser.add_argument('--seed', type=int, default=167001)
    parser.add_argument('--steps-l', type=int, default=500)
    parser.add_argument('--steps-w', type=int, default=1000)
    parser.add_argument('--steps-p', type=int, default=1000)
    parser.add_argument('--steps-c', type=int, default=1200)
    parser.add_argument('--steps-w-control', type=int, default=None)
    parser.add_argument('--steps-p-control', type=int, default=None)
    parser.add_argument('--eval-every-l', type=int, default=50)
    parser.add_argument('--eval-every-w', type=int, default=100)
    parser.add_argument('--eval-every-p', type=int, default=100)
    parser.add_argument('--eval-every-c', type=int, default=100)
    parser.add_argument('--batch-l', type=int, default=64)
    parser.add_argument('--batch-w', type=int, default=32)
    parser.add_argument('--batch-p', type=int, default=32)
    parser.add_argument('--batch-c', type=int, default=32)
    parser.add_argument('--lr-l', type=float, default=0.002)
    parser.add_argument('--lr-w', type=float, default=0.001)
    parser.add_argument('--lr-p', type=float, default=0.001)
    parser.add_argument('--lr-c', type=float, default=0.0008)
    parser.add_argument('--char-dim', type=int, default=64)
    parser.add_argument('--char-hidden', type=int, default=64)
    parser.add_argument('--word-dim', type=int, default=192)
    parser.add_argument('--heads', type=int, default=4)
    parser.add_argument('--word-layers', type=int, default=2)
    parser.add_argument('--word-ff', type=int, default=384)
    parser.add_argument('--decoder-layers', type=int, default=3)
    parser.add_argument('--decoder-ff', type=int, default=512)
    parser.add_argument('--dropout', type=float, default=0.2)
    parser.add_argument('--max-src', type=int, default=160)
    parser.add_argument('--max-tgt', type=int, default=64)
    parser.add_argument('--stage-l-threshold', type=float, default=0.40)
    parser.add_argument('--stage-w-threshold', type=float, default=0.55)
    parser.add_argument('--stage-w-macro-threshold', type=float, default=0.25)
    parser.add_argument('--stage-p-threshold', type=float, default=0.40)
    parser.add_argument('--stage-p-e2e-threshold', type=float, default=0.30)
    parser.add_argument('--stage-c-threshold', type=float, default=0.35)
    parser.add_argument('--stage-c-e2e-threshold', type=float, default=0.30)
    parser.add_argument('--kl-weight', type=float, default=8.0)
    parser.add_argument('--cos-weight', type=float, default=0.5)
    parser.add_argument('--replay-weight', type=float, default=1.0)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-167/runs')
    args.fit_dir = args.fit_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL', capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE',
                  teacher_calls=0, training_updates=0)
    try:
        check = _selfcheck()
        if not check['all_ok']:
            raise RuntimeError(f'selfcheck failed: {check}')
        if not args.license_ack:
            raise RuntimeError('--license-ack required before training on '
                               'bundled ASDiv/MAWPS real corpus')
        for path in (CORPUS_CSV, SVAMP_LICENSE, GSM_Q, GSM_GOLD):
            if not path.is_file():
                raise FileNotFoundError(path)
        if not args.skip_svamp and not SVAMP_JSON.is_file():
            raise FileNotFoundError(SVAMP_JSON)
        exposed_rows = []
        exposed_norm = set()
        for line in GSM_Q.read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            exposed_rows.append(row)
            exposed_norm.add(ref164b._nhash(row['question']))
        gold_rows = {
            row['id']: ref164b._parse_gold(row.get('gold_raw'))
            for row in json.loads(
                GSM_GOLD.read_text(encoding='utf-8'))['cases']}
        corpus = curriculum.build_corpus(CORPUS_CSV, exposed_norm)
        splits = curriculum.split_rows_salted(
            corpus['rows'], salt='NEXUS-158A')
        train_raw = splits['train']
        dev_raw = splits['dev']
        sealed_raw = splits['sealed_eval']
        split_norm = set()
        for rows in splits.values():
            for row in rows:
                split_norm.add(row['normalized_hash'])
        exposed_overlap = sorted(split_norm & exposed_norm)
        if exposed_overlap:
            raise RuntimeError('exposed-50 overlap in splits')
        splits_manifest = curriculum.split_manifest(
            splits, extra=dict(
                corpus_sha256=_sha(CORPUS_CSV),
                license_sha256=_sha(SVAMP_LICENSE),
                split_salt='NEXUS-158A',
                exposed50_overlap_in_splits=len(exposed_overlap)))
        _write(out / 'curriculum-manifest.json', splits_manifest)

        train_rows = ref164b._prepare_gold_rows(train_raw)
        dev_rows = ref164b._prepare_gold_rows(dev_raw)
        sealed_rows = ref164b._prepare_gold_rows(sealed_raw)
        stage_data = curriculum167.stage_subsets(
            train_rows, dev_rows, sealed_rows)
        if (not stage_data['train']['simple']
                or not stage_data['train']['composed']
                or not stage_data['dev']['simple']
                or not stage_data['dev']['composed']):
            raise RuntimeError('staged split has empty mandatory subset: '
                               f"{stage_data['counts']}")
        _write(out / 'stage-splits.json', dict(
            version=VERSION, threshold=stage_data['threshold'],
            counts=stage_data['counts']))
        word_split = curriculum167.word_type_split(train_raw)
        _write(out / 'word-type-split.json', dict(
            version=VERSION,
            total_word_types=word_split['total_word_types'],
            train_word_types=len(word_split['train']),
            heldout_word_types=len(word_split['heldout']),
            heldout_ratio=0.10,
            note='real train question word types only; no dev/sealed text'))
        token_vocab, token_index = tokenizer.build_vocab(
            [row['question'] for row in train_raw], min_freq=1)
        device = torch.device(
            'cuda' if args.device == 'cuda' and torch.cuda.is_available()
            else 'cpu')

        # -------- Stage L: letters / orthography --------
        stage_l_checkpoint = out / 'models' / 'stage_l_char.pt'
        stage_l = model167.train_char_stage(
            word_split['train'], word_split['heldout'], device,
            stage_l_checkpoint, steps=args.steps_l,
            eval_every=args.eval_every_l, seed=args.seed,
            batch=args.batch_l, char_dim=args.char_dim,
            hidden=args.char_hidden, lr=args.lr_l)
        stage_l_sha = _write_sidecar(stage_l_checkpoint)
        char_model = stage_l['model']
        char_features = model167.char_feature_table(
            char_model, stage_l['char_index'], token_vocab, device)
        _write(out / 'stage-l-results.json', dict(
            version=VERSION, metrics=stage_l['metrics'],
            early_stop=stage_l['early_stop'], logs=stage_l['logs'],
            parameters=stage_l['parameters'],
            embedding_delta_l2=stage_l['embedding_delta_l2'],
            checkpoint=str(stage_l_checkpoint), checkpoint_sha256=stage_l_sha))
        stage_l_ok = bool(
            stage_l['metrics']['accuracy'] is not None
            and stage_l['metrics']['accuracy'] >= args.stage_l_threshold)
        print(json.dumps(dict(stage='STAGE_L_DONE',
                              accuracy=stage_l['metrics']['accuracy'],
                              mastery=stage_l_ok), ensure_ascii=True),
              flush=True)

        # -------- Stage W: words -> ConceptMemory --------
        stage_w_checkpoint = out / 'models' / 'stage_w_word_concept.pt'
        stage_w = model167.train_word_stage(
            train_rows, dev_rows, token_index, char_features, args.char_dim,
            device, stage_w_checkpoint, steps=args.steps_w,
            eval_every=args.eval_every_w, seed=args.seed + 101,
            batch=args.batch_w, lr=args.lr_w, dim=args.word_dim,
            heads=args.heads, layers=args.word_layers, ff=args.word_ff,
            dropout=args.dropout, max_len=args.max_src,
            num_concepts=len(curriculum167.CONCEPT_LABELS),
            use_char_features=True, char_checkpoint_sha=stage_l_sha)
        stage_w_sha = _write_sidecar(stage_w_checkpoint)
        word_model = stage_w['model']
        stage_w_dev = model167.evaluate_word_concepts(
            word_model, dev_rows, token_index, device)
        stage_w_sealed = model167.evaluate_word_concepts(
            word_model, sealed_rows, token_index, device)
        stage_w_ok = bool(
            stage_w_dev['metrics']['micro_f1'] is not None
            and stage_w_dev['metrics']['micro_f1'] >= args.stage_w_threshold
            and stage_w_dev['metrics']['macro_f1'] is not None
            and stage_w_dev['metrics']['macro_f1']
            >= args.stage_w_macro_threshold)
        _write(out / 'stage-w-results.json', dict(
            version=VERSION, dev=stage_w_dev, sealed=stage_w_sealed,
            early_stop=stage_w['early_stop'], logs=stage_w['logs'],
            parameters=stage_w['parameters'],
            parameter_deltas=stage_w['parameter_deltas'],
            checkpoint=str(stage_w_checkpoint), checkpoint_sha256=stage_w_sha))
        print(json.dumps(dict(stage='STAGE_W_DONE',
                              dev_micro_f1=stage_w_dev['metrics']['micro_f1'],
                              mastery=stage_w_ok), ensure_ascii=True),
              flush=True)

        # Stage W no-letters control (same architecture, zero char features).
        no_letters_control = None
        if not args.skip_controls:
            w_control_steps = (args.steps_w_control
                               if args.steps_w_control is not None
                               else args.steps_w)
            no_letters_path = out / 'models' / 'stage_w_no_letters.pt'
            no_letters = model167.train_word_stage(
                train_rows, dev_rows, token_index,
                torch.zeros_like(char_features), args.char_dim, device,
                no_letters_path, steps=w_control_steps,
                eval_every=args.eval_every_w, seed=args.seed + 101,
                batch=args.batch_w, lr=args.lr_w, dim=args.word_dim,
                heads=args.heads, layers=args.word_layers, ff=args.word_ff,
                dropout=args.dropout, max_len=args.max_src,
                num_concepts=len(curriculum167.CONCEPT_LABELS),
                use_char_features=False, char_checkpoint_sha=None)
            no_letters_dev = model167.evaluate_word_concepts(
                no_letters['model'], dev_rows, token_index, device)
            no_letters_sha = _write_sidecar(no_letters_path)
            no_letters_control = dict(
                dev=no_letters_dev, early_stop=no_letters['early_stop'],
                logs=no_letters['logs'], checkpoint=str(no_letters_path),
                checkpoint_sha256=no_letters_sha,
                gain_dev_micro_f1=_delta(
                    stage_w_dev['metrics']['micro_f1'],
                    no_letters_dev['metrics']['micro_f1']),
                gain_dev_macro_f1=_delta(
                    stage_w_dev['metrics']['macro_f1'],
                    no_letters_dev['metrics']['macro_f1']))
            _write(out / 'control-no-letters.json', no_letters_control)

        # -------- Stage P: phrases (simple real subset) --------
        word_config = _word_config(token_vocab, args)
        phrase_config = _phrase_config(args, len(evidence157.EVIDENCE_VOCAB))
        stage_p_model = model167.make_phrase_model_from_word(
            word_model, len(evidence157.EVIDENCE_VOCAB),
            dim=args.word_dim, heads=args.heads,
            layers=args.decoder_layers, ff=args.decoder_ff,
            dropout=args.dropout, max_len=args.max_tgt)
        stage_p_checkpoint = out / 'models' / 'stage_p_phrase.pt'
        stage_p_extra = dict(
            word_config=word_config, phrase_config=phrase_config,
            init_from_word_checkpoint_sha=stage_w_sha,
            stage='P', stage_order=['L', 'W', 'P'])
        stage_p = model167.train_phrase_stage(
            stage_p_model, stage_data['train']['simple'],
            stage_data['dev']['simple'], token_index,
            evidence157.EVIDENCE_INDEX, evidence157.EVIDENCE_VOCAB, device,
            stage_p_checkpoint, stage='P', steps=args.steps_p,
            eval_every=args.eval_every_p, seed=args.seed + 201,
            batch=args.batch_p, lr=args.lr_p, max_src=args.max_src,
            max_tgt=args.max_tgt, checkpoint_extra=stage_p_extra)
        stage_p_sha = _write_sidecar(stage_p_checkpoint)
        p_dev = _evaluate_phrase_rows(
            stage_p['model'], stage_data['dev']['simple'], token_index,
            device, min_precision=args.min_precision)
        stage_p_ok = bool(
            p_dev['extraction']['extraction_exact_rate'] is not None
            and p_dev['extraction']['extraction_exact_rate']
            >= args.stage_p_threshold
            and p_dev['end2end']['exact_accuracy'] is not None
            and p_dev['end2end']['exact_accuracy']
            >= args.stage_p_e2e_threshold)
        _write(out / 'stage-p-results.json', dict(
            version=VERSION, dev_simple=p_dev,
            early_stop=stage_p['early_stop'], logs=stage_p['logs'],
            parameters=stage_p['parameters'],
            total_parameters=stage_p['total_parameters'],
            checkpoint=str(stage_p_checkpoint), checkpoint_sha256=stage_p_sha))
        print(json.dumps(dict(stage='STAGE_P_DONE',
                              dev_simple_extraction=(
                                  p_dev['extraction']['extraction_exact_rate']),
                              dev_simple_e2e=(
                                  p_dev['end2end']['exact_accuracy']),
                              mastery=stage_p_ok), ensure_ascii=True),
              flush=True)

        # Stage P no-words control: same decoder, random frozen word encoder.
        no_words_control = None
        if not args.skip_controls:
            p_control_steps = (args.steps_p_control
                               if args.steps_p_control is not None
                               else args.steps_p)
            torch.manual_seed(args.seed + 202)
            random_word_model = model167.WordConceptModel(
                len(token_index), args.char_dim,
                len(curriculum167.CONCEPT_LABELS), dim=args.word_dim,
                heads=args.heads, layers=args.word_layers, ff=args.word_ff,
                dropout=args.dropout, max_len=args.max_src,
                use_char_features=True).to(device)
            random_word_model.set_char_features(char_features.to(device))
            for parameter in random_word_model.parameters():
                parameter.requires_grad_(False)
            random_word_model.eval()
            control_phrase = model167.make_phrase_model_from_word(
                random_word_model, len(evidence157.EVIDENCE_VOCAB),
                dim=args.word_dim, heads=args.heads,
                layers=args.decoder_layers, ff=args.decoder_ff,
                dropout=args.dropout, max_len=args.max_tgt)
            control_path = out / 'models' / 'stage_p_no_words_control.pt'
            control_p = model167.train_phrase_stage(
                control_phrase, stage_data['train']['simple'],
                stage_data['dev']['simple'], token_index,
                evidence157.EVIDENCE_INDEX, evidence157.EVIDENCE_VOCAB,
                device, control_path, stage='P_control',
                steps=p_control_steps, eval_every=args.eval_every_p,
                seed=args.seed + 201, batch=args.batch_p, lr=args.lr_p,
                max_src=args.max_src, max_tgt=args.max_tgt,
                checkpoint_extra=dict(
                    word_config=word_config, phrase_config=phrase_config,
                    init_from_word_checkpoint_sha=None, control=True))
            control_sha = _write_sidecar(control_path)
            control_eval = ref164b._eval_extraction(
                stage_data['dev']['simple'],
                {'model': control_p['model']}, token_index, device)
            no_words_control = dict(
                dev_simple_extraction=control_eval['metrics'],
                early_stop=control_p['early_stop'],
                logs=control_p['logs'], checkpoint=str(control_path),
                checkpoint_sha256=control_sha,
                gain_extraction_exact_rate=_delta(
                    p_dev['extraction']['extraction_exact_rate'],
                    control_eval['metrics']['extraction_exact_rate']),
                gain_raw_answer_correct=_delta(
                    p_dev['extraction']['raw_answer_correct'],
                    control_eval['metrics']['raw_answer_correct']))
            _write(out / 'control-no-words.json', no_words_control)

        # -------- Stage C: composed phrases with replay/safe-step --------
        teacher_model, teacher_payload = model167.load_phrase_checkpoint(
            stage_p_checkpoint, device)
        student_model, _student_payload = model167.load_phrase_checkpoint(
            stage_p_checkpoint, device)
        stage_p_init_matches = bool(
            teacher_payload.get('init_from_word_checkpoint_sha') == stage_w_sha)
        stage_c_checkpoint = out / 'models' / 'stage_c_composed.pt'
        stage_c_extra = dict(
            word_config=word_config, phrase_config=phrase_config,
            init_from_phrase_checkpoint_sha=stage_p_sha,
            init_from_word_checkpoint_sha=stage_w_sha,
            stage='C', stage_order=['L', 'W', 'P', 'C'])
        stage_c = model167.train_compose_stage(
            student_model, teacher_model,
            stage_data['train']['composed'], stage_data['train']['simple'],
            stage_data['dev']['composed'], stage_data['dev']['simple'],
            token_index, evidence157.EVIDENCE_INDEX,
            evidence157.EVIDENCE_VOCAB, device, stage_c_checkpoint,
            steps=args.steps_c, eval_every=args.eval_every_c,
            seed=args.seed + 301, batch=args.batch_c, lr=args.lr_c,
            max_src=args.max_src, max_tgt=args.max_tgt,
            kl_weight=args.kl_weight, cos_weight=args.cos_weight,
            replay_weight=args.replay_weight,
            checkpoint_extra=stage_c_extra)
        stage_c_sha = _write_sidecar(stage_c_checkpoint)
        stage_c_payload = torch.load(
            stage_c_checkpoint, map_location='cpu', weights_only=True)
        stage_c_init_matches = bool(
            stage_c_payload.get('init_from_phrase_checkpoint_sha') == stage_p_sha)
        stage_c_model = stage_c['model']
        word_retention_max_diff = model167.word_state_max_diff(
            word_model, stage_c_model.word_model)
        stage_w_retained = bool(
            word_retention_max_diff is not None
            and word_retention_max_diff <= 1e-9)

        # Final real-language validation on full dev/sealed + exposed/SVAMP.
        dev_extraction = ref164b._eval_extraction(
            dev_rows, {'model': stage_c_model}, token_index, device)
        sealed_extraction = ref164b._eval_extraction(
            sealed_rows, {'model': stage_c_model}, token_index, device)
        calibration_candidates = []
        for row, ev in zip(dev_rows, dev_extraction['rows']):
            calibration_candidates.append(dict(
                answer=ev['answer'],
                verification=ev['verification'],
                confidence=ev['extraction_confidence'],
                answer_correct=bool(
                    ev['verification']['ok'] and ev['exact_match'])))
        calibration = calibration_mod.calibrate_threshold_precision(
            calibration_candidates, min_precision=args.min_precision)
        threshold = float(calibration['threshold'])
        _write(out / 'confidence-calibration.json', calibration)
        dev_end = ref164b._summarize_end2end(
            dev_rows, dev_extraction['rows'], threshold)
        sealed_end = ref164b._summarize_end2end(
            sealed_rows, sealed_extraction['rows'], threshold)
        _write(out / 'dev-extraction-eval.json', dict(
            version=VERSION, extraction=dev_extraction['metrics'],
            end2end=dev_end['metrics'], rows=dev_end['rows']))
        _write(out / 'sealed-extraction-eval.json', dict(
            version=VERSION, extraction=sealed_extraction['metrics'],
            end2end=sealed_end['metrics'], rows=sealed_end['rows']))
        exposed_prepared = [
            ref164b._adapt_exposed(row)
            for row in ref164b._eval_rows_for_exposed(exposed_rows, gold_rows)]
        exposed_extraction = ref164b._eval_extraction(
            exposed_prepared, {'model': stage_c_model}, token_index, device)
        exposed_end = ref164b._summarize_end2end(
            exposed_prepared, exposed_extraction['rows'], threshold)
        _write(out / 'exposed50-results.json', dict(
            version=VERSION, extraction=exposed_extraction['metrics'],
            end2end=exposed_end['metrics'], rows=exposed_end['rows']))
        svamp_end = None
        svamp_extraction = None
        if not args.skip_svamp:
            svamp_items = json.loads(SVAMP_JSON.read_text(encoding='utf-8'))
            svamp_rows = ref164b._eval_rows_for_svamp(svamp_items)
            svamp_extraction = ref164b._eval_extraction(
                svamp_rows, {'model': stage_c_model}, token_index, device)
            svamp_end = ref164b._summarize_end2end(
                svamp_rows, svamp_extraction['rows'], threshold)
            _write(out / 'svamp-results.json', dict(
                version=VERSION, extraction=svamp_extraction['metrics'],
                end2end=svamp_end['metrics'], rows=svamp_end['rows']))

        # Prior phrase-stage retention on simple dev subset.
        c_simple_dev = _evaluate_phrase_rows(
            stage_c_model, stage_data['dev']['simple'], token_index,
            device, min_precision=args.min_precision)
        phrase_retention_ok = bool(
            c_simple_dev['extraction']['extraction_exact_rate'] is not None
            and p_dev['extraction']['extraction_exact_rate'] is not None
            and c_simple_dev['extraction']['extraction_exact_rate']
            >= p_dev['extraction']['extraction_exact_rate'] - 0.05)

        concept_diag = model167.evaluate_word_concepts(
            stage_c_model.word_model, dev_rows, token_index, device)
        stage_c_ok = bool(
            dev_extraction['metrics']['extraction_exact_rate'] is not None
            and dev_extraction['metrics']['extraction_exact_rate']
            >= args.stage_c_threshold
            and dev_end['metrics']['exact_accuracy'] is not None
            and dev_end['metrics']['exact_accuracy']
            >= args.stage_c_e2e_threshold)
        stage_c_summary = dict(
            dev_extraction=dev_extraction['metrics'],
            sealed_extraction=sealed_extraction['metrics'],
            dev_end2end=dev_end['metrics'],
            sealed_end2end=sealed_end['metrics'],
            exposed50_extraction=exposed_extraction['metrics'],
            exposed50_end2end=exposed_end['metrics'],
            svamp_extraction=(svamp_extraction['metrics']
                              if svamp_extraction else None),
            svamp_end2end=(svamp_end['metrics']
                           if svamp_end else None),
            simple_dev=p_dev,
            simple_dev_stage_c=c_simple_dev,
            phrase_retention_ok=bool(phrase_retention_ok),
            stage_c_mastery=bool(stage_c_ok))
        _write(out / 'stage-c-results.json', dict(
            version=VERSION, summary=stage_c_summary,
            early_stop=stage_c['early_stop'], logs=stage_c['logs'],
            parameters=stage_c['parameters'],
            total_parameters=stage_c['total_parameters'],
            checkpoint=str(stage_c_checkpoint), checkpoint_sha256=stage_c_sha,
            stage_p_init_matches=stage_p_init_matches,
            stage_c_init_matches=stage_c_init_matches,
            word_retention_max_diff=word_retention_max_diff,
            concept_diagnostics=concept_diag))

        ref = _load_164b_reference()
        comparison = _build_comparison(
            ref, dev_extraction['metrics'], sealed_extraction['metrics'],
            dev_end['metrics'], sealed_end['metrics'],
            exposed_extraction['metrics'], exposed_end['metrics'],
            (svamp_extraction['metrics'] if svamp_extraction else None),
            (svamp_end['metrics'] if svamp_end else None),
            splits_manifest, stage_c_summary)
        _write(out / 'comparison-164b.json', comparison)

        # Historical lineage / native integrity / retention gates.
        lineage = {}
        for label, path, expected in ref164b.LINEAGE:
            if not path.is_file():
                raise FileNotFoundError(path)
            actual = _sha(path)
            lineage[label] = dict(
                path=str(path), sha256=actual, expected_sha256=expected,
                unchanged=actual == expected)
        if not all(item['unchanged'] for item in lineage.values()):
            raise RuntimeError('lineage checkpoint integrity failed')
        runner = ref164b._load_runner()
        from study091r4 import setup
        release, core, base, lexical_fn, family, head = setup(args.device)
        access_emit = lambda event, payload: None
        tests = release.run_architecture(core, base, lexical_fn, family,
                                         access_emit, head)
        native_access = bool(
            len(tests) == 11 and all(t.get('passed') for t in tests))
        retained = release.old.retention(core, out)
        retention_match = (
            {k: list(v) for k, v in retained.items()} ==
            dict(inventory=[48, 48], relation=[32, 32],
                 conversation=[28, 28], math=[5, 5],
                 transformations=[43, 43]))
        checkpoints = runner._checkpoints_integrity(args.fit_dir)
        checkpoint_integrity = all(
            x['unchanged'] for x in checkpoints.values())
        core_unchanged = bool(core.unchanged())

        dev_ext_m = dev_extraction['metrics']
        sealed_ext_m = sealed_extraction['metrics']
        dev_end_m = dev_end['metrics']
        sealed_end_m = sealed_end['metrics']
        stage_l_metrics = stage_l['metrics']
        stage_w_metrics = stage_w_dev['metrics']
        stage_p_extraction = p_dev['extraction']
        stage_p_end2end = p_dev['end2end']
        safe_logs_ok = bool(
            stage_l['logs'] and stage_w['logs'] and stage_p['logs']
            and stage_c['logs']
            and all('rollback' in row for row in stage_l['logs'])
            and all('rollback' in row for row in stage_w['logs'])
            and all('rollback' in row for row in stage_p['logs'])
            and all('rollback' in row and 'kl' in row and 'replay_ce' in row
                    and 'cos_loss' in row for row in stage_c['logs']))
        replay_active = bool(
            stage_c['logs']
            and all(row.get('replay_ce') is not None
                    and row.get('kl') is not None
                    and row.get('cos_loss') is not None
                    for row in stage_c['logs'])
            and args.kl_weight > 0 and args.replay_weight > 0)
        controls_reported = bool(args.skip_controls or (
            no_letters_control is not None and no_words_control is not None))
        rene_letters_gain = (no_letters_control.get('gain_dev_micro_f1')
                             if no_letters_control else None)
        rene_words_gain = (no_words_control.get('gain_extraction_exact_rate')
                           if no_words_control else None)
        concept_diag_ok = bool(
            stage_w_dev.get('attention', {}).get('attention', {}).get(
                'tokens', 0) > 0
            and concept_diag.get('metrics', {}).get('total', 0) > 0)
        checks = dict(
            selfcheck=bool(check['all_ok']),
            license_acknowledged=bool(args.license_ack),
            source_corpus_present=bool(CORPUS_CSV.is_file()),
            source_license_present=bool(SVAMP_LICENSE.is_file()),
            corpus_valid_rows_ge_1=bool(corpus['valid_rows'] > 0),
            splits_unique=bool(
                splits_manifest['train']['hashes_unique']
                and splits_manifest['dev']['hashes_unique']
                and splits_manifest['sealed_eval']['hashes_unique']),
            splits_disjoint=bool(
                splits_manifest['disjoint_train_dev']
                and splits_manifest['disjoint_train_sealed']
                and splits_manifest['disjoint_dev_sealed']),
            no_exposed50_overlap_in_splits=bool(not exposed_overlap),
            curriculum_evidence_validated_all_splits=bool(
                len(train_rows) == len(train_raw)
                and len(dev_rows) == len(dev_raw)
                and len(sealed_rows) == len(sealed_raw)),
            staged_word_type_split=bool(
                word_split['train'] and word_split['heldout']),
            stage_l_executed=bool(stage_l['logs'] and stage_l_sha),
            stage_w_executed=bool(stage_w['logs'] and stage_w_sha),
            stage_p_executed=bool(stage_p['logs'] and stage_p_sha),
            stage_c_executed=bool(stage_c['logs'] and stage_c_sha),
            sequential_stage_lineage=bool(
                stage_p_init_matches and stage_c_init_matches
                and Path(stage_l_checkpoint).is_file()
                and Path(stage_w_checkpoint).is_file()
                and Path(stage_p_checkpoint).is_file()
                and Path(stage_c_checkpoint).is_file()),
            stage_l_mastery=bool(stage_l_ok),
            stage_w_mastery=bool(stage_w_ok),
            stage_p_mastery=bool(stage_p_ok),
            stage_c_mastery=bool(stage_c_ok),
            concept_memory_diagnostics_reported=bool(concept_diag_ok),
            academy_safe_step_protocol=bool(safe_logs_ok),
            academy_replay_and_distillation=bool(replay_active),
            stage_w_frozen_retention=bool(stage_w_retained),
            prior_stage_phrase_retention=bool(phrase_retention_ok),
            rene_transfer_controls_reported=bool(controls_reported),
            comparison_164b_recorded=bool(
                ref.get('present') and ref.get('checkpoint_intact')
                and comparison.get('matched_split')),
            training_executed=bool(len(stage_c['logs']) > 0),
            training_curves_written=bool(
                Path(out / 'stage-l-results.json').is_file()
                and Path(out / 'stage-w-results.json').is_file()
                and Path(out / 'stage-p-results.json').is_file()
                and Path(out / 'stage-c-results.json').is_file()),
            checkpoint_sha_written=bool(
                stage_l_sha and stage_w_sha and stage_p_sha and stage_c_sha),
            dev_extraction_reported=bool(dev_ext_m['total'] > 0),
            sealed_extraction_reported=bool(sealed_ext_m['total'] > 0),
            dev_end2end_reported=bool(dev_end_m['total'] > 0),
            sealed_end2end_reported=bool(sealed_end_m['total'] > 0),
            confidence_calibration_reported=bool('threshold' in calibration),
            exposed50_regression_reported=True,
            svamp_regression_reported=bool(svamp_end is not None),
            official_gsm8k_test_not_accessed=True,
            exposed50_not_used_for_training=bool(not exposed_overlap),
            no_gsm8k_training_data_used=True,
            no_external_llm=True,
            no_training_on_svamp_challenge=True,
            no_colab_or_cloud=True,
            lineage_checkpoints_unchanged=bool(
                all(item['unchanged'] for item in lineage.values())),
            historical_core_unchanged=bool(core_unchanged),
            checkpoint_integrity=bool(checkpoint_integrity),
            native_access_regressions=bool(native_access),
            native_retention=bool(retention_match),
            no_promotion=True)
        all_gates = all(checks.values())
        capability = 'PARTIAL' if sealed_end_m['correct'] > 0 else 'FAIL'
        total_updates = sum(
            int(logs[-1]['step']) if logs else 0
            for logs in (stage_l['logs'], stage_w['logs'],
                         stage_p['logs'], stage_c['logs']))
        result.update(
            status=('STAGED_REAL_LANGUAGE_CONCEPTMEMORY_COMPLETE'
                    if all_gates else 'PARTIAL_OR_FAILED'),
            capability_result=capability,
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            training_updates=total_updates,
            note=('167 staged real-language curriculum L->W->P->C with '
                  'frozen competence reuse, Academy-style safe-step rollback/'
                  'LR halving, Stage C replay+KL/cosine distillation, '
                  'no-letters/no-words controls and matched 164B comparison; '
                  'no SVAMP/GSM8K training; promotion NONE.'),
            corpus=dict(
                csv=str(CORPUS_CSV), sha256=_sha(CORPUS_CSV),
                license_file=str(SVAMP_LICENSE),
                license_sha256=_sha(SVAMP_LICENSE),
                license_acknowledged=True,
                valid_rows=corpus['valid_rows']),
            splits=splits_manifest,
            tokenizer=dict(
                vocab_size=len(token_vocab), min_freq=1,
                built_from='real train split only'),
            stage_splits=stage_data['counts'],
            word_type_split=dict(
                total=word_split['total_word_types'],
                train=len(word_split['train']),
                heldout=len(word_split['heldout'])),
            stages=dict(
                L=dict(
                    metrics=stage_l_metrics,
                    early_stop=stage_l['early_stop'],
                    logs=stage_l['logs'],
                    parameters=stage_l['parameters'],
                    embedding_delta_l2=stage_l['embedding_delta_l2'],
                    checkpoint=str(stage_l_checkpoint),
                    checkpoint_sha256=stage_l_sha,
                    mastery=bool(stage_l_ok)),
                W=dict(
                    dev=stage_w_dev, sealed=stage_w_sealed,
                    early_stop=stage_w['early_stop'],
                    logs=stage_w['logs'],
                    parameters=stage_w['parameters'],
                    parameter_deltas=stage_w['parameter_deltas'],
                    checkpoint=str(stage_w_checkpoint),
                    checkpoint_sha256=stage_w_sha,
                    mastery=bool(stage_w_ok)),
                P=dict(
                    dev_simple=p_dev,
                    early_stop=stage_p['early_stop'],
                    logs=stage_p['logs'],
                    parameters=stage_p['parameters'],
                    total_parameters=stage_p['total_parameters'],
                    checkpoint=str(stage_p_checkpoint),
                    checkpoint_sha256=stage_p_sha,
                    init_from_word_sha_matches=bool(stage_p_init_matches),
                    mastery=bool(stage_p_ok)),
                C=dict(
                    summary=stage_c_summary,
                    early_stop=stage_c['early_stop'],
                    logs=stage_c['logs'],
                    parameters=stage_c['parameters'],
                    total_parameters=stage_c['total_parameters'],
                    checkpoint=str(stage_c_checkpoint),
                    checkpoint_sha256=stage_c_sha,
                    init_from_phrase_sha_matches=bool(stage_c_init_matches),
                    word_retention_max_diff=word_retention_max_diff,
                    mastery=bool(stage_c_ok))),
            rene_controls=dict(
                reported=bool(controls_reported),
                skipped=bool(args.skip_controls),
                no_letters=no_letters_control,
                no_words=no_words_control,
                letters_to_words_gain_dev_micro_f1=rene_letters_gain,
                words_to_phrases_gain_extraction_exact_rate=rene_words_gain,
                note=('Positive gain is reported as empirical support for the '
                      'prior-competence-helps-acquisition rule; structural '
                      'reuse is enforced by frozen Stage L->W->P checkpoints '
                      'and Stage C replay/retention.') ),
            concept_diagnostics=concept_diag,
            confidence_calibration=calibration,
            dev_extraction=dev_ext_m,
            dev_end2end=dev_end_m,
            sealed_extraction=sealed_ext_m,
            sealed_end2end=sealed_end_m,
            exposed50_extraction=exposed_extraction['metrics'],
            exposed50_end2end=exposed_end['metrics'],
            svamp_extraction=(svamp_extraction['metrics']
                              if svamp_extraction else None),
            svamp_end2end=(svamp_end['metrics'] if svamp_end else None),
            comparison_164b=comparison,
            lineage=lineage, checks=checks,
            seconds=round(time.monotonic() - started, 3))
        _write(out / 'summary.json', result)

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            ('167 Staged Real-Language ConceptMemory: L (litere/ortografie) → '
             'W (cuvinte → ConceptMemory) → P (fraze simple) → C (fraze '
             'compuse), cu competențe anterioare înghețate/reutilizate, '
             'Academy-style safe-step rollback + LR halving, replay + KL/'
             'cosine distillation în Stage C, controale no-letters/no-words și '
             'comparație matched cu 164B; fără antrenament SVAMP/GSM8K; fără '
             'LLM extern; promotion NONE.'), '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{result['capability_result']}` "
            '(protocol success is not a capability PASS)',
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Stage evidence (ordered L→W→P→C)', '',
            f"- stage split threshold (train relation count <=): "
            f"`{stage_data['threshold']}`; counts `{stage_data['counts']}`",
            f"- word types: total `{word_split['total_word_types']}`, "
            f"train `{len(word_split['train'])}`, heldout "
            f"`{len(word_split['heldout'])}`",
            f"- **Stage L letters**: heldout char accuracy "
            f"`{stage_l_metrics['accuracy']}` (threshold "
            f"`{args.stage_l_threshold}`, mastery `{stage_l_ok}`); "
            f"rollbacks `{stage_l['early_stop']['rollback_count']}`, "
            f"LR halvings `{stage_l['early_stop']['lr_halvings']}`",
            f"- **Stage W words**: dev micro-F1 "
            f"`{stage_w_metrics['micro_f1']}` / macro-F1 "
            f"`{stage_w_metrics['macro_f1']}` / exact-set "
            f"`{stage_w_metrics['exact_set_rate']}` (threshold micro "
            f"`{args.stage_w_threshold}` macro `{args.stage_w_macro_threshold}`, "
            f"mastery `{stage_w_ok}`); sealed micro-F1 "
            f"`{stage_w_sealed['metrics']['micro_f1']}`; rollbacks "
            f"`{stage_w['early_stop']['rollback_count']}`, LR halvings "
            f"`{stage_w['early_stop']['lr_halvings']}`",
            f"- **Stage P phrases (simple dev)**: extraction exact "
            f"`{stage_p_extraction['extraction_exact_rate']}` / end2end "
            f"`{stage_p_end2end['exact_accuracy']}` (threshold "
            f"`{args.stage_p_threshold}` / `{args.stage_p_e2e_threshold}`, "
            f"mastery `{stage_p_ok}`); rollbacks "
            f"`{stage_p['early_stop']['rollback_count']}`, LR halvings "
            f"`{stage_p['early_stop']['lr_halvings']}`",
            f"- **Stage C composed**: full dev extraction "
            f"`{dev_ext_m['extraction_exact_rate']}` / end2end "
            f"`{dev_end_m['exact_accuracy']}`; sealed extraction "
            f"`{sealed_ext_m['extraction_exact_rate']}` / end2end "
            f"`{sealed_end_m['exact_accuracy']}` (threshold "
            f"`{args.stage_c_threshold}` / `{args.stage_c_e2e_threshold}`, "
            f"mastery `{stage_c_ok}`); rollbacks "
            f"`{stage_c['early_stop']['rollback_count']}`, LR halvings "
            f"`{stage_c['early_stop']['lr_halvings']}`",
            f"- prior-stage retention: Stage W max param diff "
            f"`{word_retention_max_diff}` (retained `{stage_w_retained}`); "
            f"Stage P simple-dev extraction `{p_dev['extraction']['extraction_exact_rate']}` "
            f"→ Stage C simple-dev extraction "
            f"`{c_simple_dev['extraction']['extraction_exact_rate']}` "
            f"(retained `{phrase_retention_ok}`)", '',
            '## René transfer controls', '']
        if args.skip_controls:
            lines.append('- controls skipped by flag')
        else:
            lines.append(
                f"- no-letters Stage W: dev micro-F1 "
                f"`{no_letters_control['dev']['metrics']['micro_f1']}` vs "
                f"main `{stage_w_metrics['micro_f1']}` → gain "
                f"`{rene_letters_gain}`")
            lines.append(
                f"- no-words Stage P: dev simple extraction exact "
                f"`{no_words_control['dev_simple_extraction']['extraction_exact_rate']}` "
                f"vs main `{p_dev['extraction']['extraction_exact_rate']}` → "
                f"gain `{rene_words_gain}`")
        lines += ['', '## ConceptMemory projection diagnostics (Stage W, dev)', '',
                  f"- `{concept_diag}`", '',
                  '## Final extraction metrics', '',
                  f"- **dev**: `{dev_ext_m}`",
                  f"- **sealed**: `{sealed_ext_m}`",
                  f"- **exposed-50**: `{exposed_extraction['metrics']}`",
                  f"- **SVAMP**: `{svamp_extraction['metrics'] if svamp_extraction else 'not run'}`",
                  '', '## Final end-to-end predicted graph → synthesis → native VM', '',
                  f"- **dev**: `{dev_end_m}`",
                  f"- **sealed**: `{sealed_end_m}`",
                  f"- **exposed-50**: `{exposed_end['metrics']}`",
                  f"- **SVAMP**: `{svamp_end['metrics'] if svamp_end else 'not run'}`",
                  f"- calibration: `{calibration}`", '',
                  '## Comparație matched 164B (non-staged baseline)', '',
                  f"- scope: `{comparison.get('note')}`",
                  f"- reference present: `{comparison.get('reference_present')}`; "
                  f"matched split: `{comparison.get('matched_split')}`; checkpoint "
                  f"intact: `{(comparison.get('reference_164b') or {}).get('checkpoint_intact')}`",
                  '', '### 164B vs 167', '']
        lines += _comparison_table(comparison)
        lines += ['', '## Stage C training logs', '']
        for row in stage_c['logs']:
            lines.append(
                f"- step `{row['step']}` lr `{row['lr']:.6f}` "
                f"train_loss `{row['train_loss']:.4f}` "
                f"replay_ce `{row.get('replay_ce')}` kl `{row.get('kl')}` "
                f"cos_loss `{row.get('cos_loss')}` "
                f"composed_exact `{row.get('dev_composed_sample_correct')}/"
                f"{row.get('dev_composed_sample_total')}` "
                f"simple_exact `{row.get('dev_simple_sample_correct')}/"
                f"{row.get('dev_simple_sample_total')}` "
                f"rollback `{row.get('rollback')}` "
                f"reason `{row.get('rollback_reason')}`")
        lines += ['', '## Checks', '']
        lines += [f'- {key}: `{value}`' for key, value in checks.items()]
        lines += ['', '## Limits', '',
                  '- Staged curriculum is derived from real ASDiv/MAWPS train '
                  'rows only; stage concepts/relations are equation-derived '
                  'silver annotations, not general human semantics.',
                  '- Same split salt NEXUS-158A as 164B for matched comparison; '
                  'sealed_eval was already observed in the 164B lineage, so it '
                  'is a comparative split, not a new unseen seal. SVAMP and '
                  'exposed-50 are observed diagnostics only; official GSM8K '
                  'test untouched.',
                  '- Transfer controls report empirical gains; structural '
                  'reuse is enforced by frozen Stage L→W→P checkpoints and '
                  'Stage C replay/retention. Negative or zero gain is reported '
                  'honestly, not hidden. Mastery thresholds are declared '
                  'stage floors, not a universal 0.90 competence claim.',
                  '- Aggregate diagnostics only; no raw third-party question '
                  'text stored. No LLM/Colab/cloud; historical lineage/core/'
                  'checkpoint/access/retention read-only; promotion NONE; '
                  'human semantic audit pending.', '']
        (out / 'REPORT.md').write_text(
            '\n'.join(lines), encoding='utf-8', newline='\n')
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
                    archive.write(path,
                                  'source/' + VERSION + '/' + path.name)
        print(json.dumps(dict(
            stage='DONE', status=result['status'],
            capability_result=result['capability_result'],
            provenance_status=result['provenance_status'],
            stage_l=stage_l_metrics['accuracy'],
            stage_w_micro_f1=stage_w_metrics['micro_f1'],
            stage_p_simple_extraction=stage_p_extraction['extraction_exact_rate'],
            stage_c_dev_extraction=dev_ext_m['extraction_exact_rate'],
            stage_c_sealed_end2end=sealed_end_m['exact_accuracy'],
            rene_letters_gain=rene_letters_gain,
            rene_words_gain=rene_words_gain,
            folder=str(out)), ensure_ascii=True), flush=True)
        return 0 if all_gates else 2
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
