"""NEXUS-166B owner entry: real-language ConceptMemory projection pilot.

Fresh isolated token-level model (same bounded scale as 164B) with a learned
TokenConceptProjection mapping contextual real-word token states into a
learnable ConceptMemory; target is the 157A silver evidence graph derived from
ASDiv/MAWPS train equations. Runtime: predicted graph -> 157A native synthesis
strict gap guard -> 152B J1-J8 justification -> 151/VM native execution; dev-only
precision calibration; same salted split/corpus/eval protocol as 164B for a
matched comparison; dev/sealed real-language extraction + end-to-end,
exposed-50 and SVAMP observed regression. No training on SVAMP/GSM8K; official
GSM8K test sealed; no external LLM; license acknowledgement required;
promotion NONE; capability PARTIAL/FAIL, never a protocol-only PASS.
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
import model166b

if Path(q151.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 quantities151 was not loaded')
if Path(slot_runtime.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 slot_runtime151 was not loaded')
if Path(charbase.__file__).resolve().parent.name != 'NEXUS-149FR1':
    raise RuntimeError('149FR1 charmodel149fr1 was not loaded')
if Path(curve.__file__).resolve().parent.name != 'NEXUS-149CR3':
    raise RuntimeError('149CR3 curve149cr3 was not loaded')
if Path(grounding.__file__).resolve().parent.name != 'NEXUS-152B':
    raise RuntimeError('152B grounding152b was not loaded')
if Path(curriculum.__file__).resolve().parent.name != 'NEXUS-153CR3R1':
    raise RuntimeError('153CR3R1 curriculum153cr3 was not loaded')
if Path(tokenizer.__file__).resolve().parent.name != 'NEXUS-155A':
    raise RuntimeError('155A tokenizer155a was not loaded')
if Path(calibration_mod.__file__).resolve().parent.name != 'NEXUS-158AR1':
    raise RuntimeError('158AR1 calibration158a was not loaded')
if Path(evidence157.__file__).resolve().parent.name != 'NEXUS-157A':
    raise RuntimeError('157A evidence157a was not loaded')
if Path(synthesis157.__file__).resolve().parent.name != 'NEXUS-157A':
    raise RuntimeError('157A synthesis157a was not loaded')
if Path(extractor157.__file__).resolve().parent.name != 'NEXUS-157A':
    raise RuntimeError('157A extractor157a was not loaded')
if Path(model166b.__file__).resolve().parent.name != 'NEXUS-166B':
    raise RuntimeError('166B model166b was not loaded')

# Read-only reuse of 164B shared evaluation/curriculum/calibration helpers.
_ref_spec = importlib.util.spec_from_file_location(
    '_nexus166b_ref164b', ROOT / 'NEXUS-164B' / 'run.py')
ref164b = importlib.util.module_from_spec(_ref_spec)
_ref_spec.loader.exec_module(ref164b)


VERSION = 'NEXUS-166B'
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


def _sha(path):
    return ref164b._sha(path)


def _write(path, value):
    ref164b._write(path, value)


def _selfcheck():
    model_check = model166b.selfcheck()
    ref_check = ref164b.selfcheck()
    checks = dict(model166b=bool(model_check.get('all_ok')))
    checks.update({
        'ref164b_' + key: bool(value)
        for key, value in (ref_check.get('checks') or {}).items()})
    return dict(checks=checks, all_ok=all(checks.values()),
                model_gradients=model_check.get('gradients'))


def _load_164b_reference():
    if not REF_164B_SUMMARY.is_file():
        return dict(present=False)
    data = json.loads(REF_164B_SUMMARY.read_text(encoding='utf-8'))
    checkpoint_present = REF_164B_CHECKPOINT.is_file()
    checkpoint_sha = _sha(REF_164B_CHECKPOINT) if checkpoint_present else None
    expected = (data.get('training') or {}).get('checkpoint_sha256') \
        or REF_164B_SHA
    return dict(
        present=True, path=str(REF_164B_SUMMARY), sha256=_sha(REF_164B_SUMMARY),
        status=data.get('status'),
        capability_result=data.get('capability_result'),
        provenance_status=data.get('provenance_status'),
        promotion=data.get('promotion'),
        corpus=data.get('corpus'), splits=data.get('splits'),
        tokenizer=data.get('tokenizer'),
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
    new_value = (new_metrics or {}).get(key)
    old_value = (old_metrics or {}).get(key)
    return dict(new=new_value, old=old_value,
                delta=_delta(new_value, old_value))


def _build_comparison(ref, dev_ext_m, sealed_ext_m, dev_end_m, sealed_end_m,
                      exposed_ext_m, exposed_end_m, svamp_ext_m, svamp_end_m,
                      splits_manifest, token_vocab, trained):
    if not ref.get('present'):
        return dict(
            reference_present=False,
            note='164B reference summary unavailable; comparison not computed')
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
    comparison = dict(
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
              'a newly sealed unseen test). SVAMP/exposed-50 are observed '
              'diagnostics only, never training or selection.'),
        deltas={
            'dev_extraction_exact_rate': _metric_compare(
                dev_ext_m, ref.get('dev_extraction'),
                'extraction_exact_rate'),
            'sealed_extraction_exact_rate': _metric_compare(
                sealed_ext_m, ref.get('sealed_extraction'),
                'extraction_exact_rate'),
            'dev_end2end_exact_accuracy': _metric_compare(
                dev_end_m, ref.get('dev_end2end'), 'exact_accuracy'),
            'sealed_end2end_exact_accuracy': _metric_compare(
                sealed_end_m, ref.get('sealed_end2end'), 'exact_accuracy'),
            'exposed50_end2end_exact_accuracy': _metric_compare(
                exposed_end_m, ref.get('exposed50_end2end'),
                'exact_accuracy'),
            'svamp_end2end_exact_accuracy': _metric_compare(
                svamp_end_m, ref.get('svamp_end2end'), 'exact_accuracy'),
            'svamp_end2end_correct': _metric_compare(
                svamp_end_m, ref.get('svamp_end2end'), 'correct'),
        },
        new_metrics=dict(
            dev_extraction=dev_ext_m,
            sealed_extraction=sealed_ext_m,
            dev_end2end=dev_end_m,
            sealed_end2end=sealed_end_m,
            exposed50_extraction=exposed_ext_m,
            exposed50_end2end=exposed_end_m,
            svamp_extraction=svamp_ext_m,
            svamp_end2end=svamp_end_m),
        training=dict(
            parameters=trained['parameters'],
            concept_memory_delta=trained.get('concept_memory_delta'),
            token_vocab_size=len(token_vocab)),
    )
    return comparison


def _comparison_table(comparison):
    rows = [
        ('dev extraction exact rate', 'dev_extraction',
         'extraction_exact_rate'),
        ('sealed extraction exact rate', 'sealed_extraction',
         'extraction_exact_rate'),
        ('dev end2end exact accuracy', 'dev_end2end', 'exact_accuracy'),
        ('sealed end2end exact accuracy', 'sealed_end2end', 'exact_accuracy'),
        ('exposed-50 end2end exact accuracy', 'exposed50_end2end',
         'exact_accuracy'),
        ('SVAMP end2end exact accuracy', 'svamp_end2end', 'exact_accuracy'),
        ('SVAMP end2end correct', 'svamp_end2end', 'correct'),
    ]
    lines = ['| metric | 164B | 166B | delta |', '|---|---:|---:|---:|']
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
    parser.add_argument('--steps', type=int, default=5000)
    parser.add_argument('--min-precision', type=float, default=0.85)
    parser.add_argument('--license-ack', action='store_true')
    parser.add_argument('--skip-svamp', action='store_true')
    parser.add_argument('--num-concepts', type=int, default=48)
    parser.add_argument('--seed', type=int, default=166251)
    parser.add_argument('--eval-every', type=int, default=250)
    parser.add_argument('--batch-size', type=int, default=32)
    parser.add_argument('--lr', type=float, default=0.0008)
    parser.add_argument('--diversity-weight', type=float, default=0.001)
    parser.add_argument('--reload-rows', type=int, default=16)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-166B/runs')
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
        token_vocab, token_index = tokenizer.build_vocab(
            [row['question'] for row in train_raw], min_freq=1)
        device = torch.device(
            'cuda' if args.device == 'cuda' and torch.cuda.is_available()
            else 'cpu')
        trained = model166b.train_concept_extractor(
            train_rows, dev_rows, token_index, evidence157.EVIDENCE_VOCAB,
            evidence157.EVIDENCE_INDEX, device,
            out / 'models' / 'conceptmemory166b.pt', steps=args.steps,
            seed=args.seed, batch=args.batch_size,
            eval_every=args.eval_every, lr=args.lr,
            num_concepts=args.num_concepts,
            diversity_weight=args.diversity_weight)
        checkpoint_path = Path(trained['checkpoint'])
        checkpoint_sha = _sha(checkpoint_path)
        (checkpoint_path.with_suffix('.sha256')).write_text(
            checkpoint_sha + '\n', encoding='ascii')
        curve_info = curve.write_curve(
            out, trained['logs'], trained['early_stop'], VERSION)
        full_curve = ref164b._write_full_curve(out, trained['logs'])
        _write(out / 'training-manifest.json', dict(
            version=VERSION,
            checkpoint=str(checkpoint_path),
            checkpoint_sha256=checkpoint_sha,
            parameters=trained['parameters'],
            token_vocab_size=len(token_vocab),
            evidence_vocab_size=len(evidence157.EVIDENCE_VOCAB),
            architecture='NEXUS-166B ConceptMemorySeq2Seq: token-level '
                         'CharMathSeq2Seq backbone + TokenConceptProjection '
                         '(learned source token embeddings, learned query '
                         'projection -> cosine ConceptMemory prototypes, '
                         'learned concept context residual)',
            concept_memory=dict(
                num_concepts=args.num_concepts,
                diversity_weight=args.diversity_weight,
                prototype_delta=trained.get('concept_memory_delta')),
            target_schema='ROLES <USED|DISTRACTOR> SEP REL <op> <args...> '
                          '<vK> ... GOAL <target> ANSWER',
            train_rows=len(train_rows), dev_rows=len(dev_rows),
            sealed_rows=len(sealed_rows),
            steps_configured=args.steps,
            steps_executed=(trained['logs'][-1]['step']
                            if trained['logs'] else 0),
            early_stop=trained['early_stop'],
            curve=curve_info, full_curve=full_curve,
            calibration_policy='dev_precision_target_max_correct',
            calibration_min_precision=args.min_precision))

        dev_extraction = ref164b._eval_extraction(
            dev_rows, trained, token_index, device)
        sealed_extraction = ref164b._eval_extraction(
            sealed_rows, trained, token_index, device)
        calibration_candidates = []
        for row, ev in zip(dev_rows, dev_extraction['rows']):
            calibration_candidates.append(dict(
                answer=ev['answer'],
                verification=ev['verification'],
                confidence=ev['extraction_confidence'],
                answer_correct=bool(ev['verification']['ok']
                                    and ev['exact_match'])))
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
            exposed_prepared, trained, token_index, device)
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
                svamp_rows, trained, token_index, device)
            svamp_end = ref164b._summarize_end2end(
                svamp_rows, svamp_extraction['rows'], threshold)
            _write(out / 'svamp-results.json', dict(
                version=VERSION, extraction=svamp_extraction['metrics'],
                end2end=svamp_end['metrics'], rows=svamp_end['rows']))

        concept_diag = model166b.concept_diagnostics(
            trained['model'], dev_rows, token_index, device, max_rows=128)
        _write(out / 'concept-diagnostics.json', concept_diag)

        # Checkpoint reload verification on a deterministic dev subset.
        reloaded_model, reload_payload = model166b.load_concept_extractor(
            checkpoint_path, device)
        reload_token_index = {
            token: index
            for index, token in enumerate(reload_payload['token_vocab'])}
        subset_n = min(args.reload_rows, len(dev_rows))
        reload_eval = ref164b._eval_extraction(
            dev_rows[:subset_n], {'model': reloaded_model},
            reload_token_index, device)
        main_subset = dev_extraction['rows'][:subset_n]
        reload_rows = reload_eval['rows']
        mismatches = []
        max_confidence_diff = 0.0
        for index, (a, b) in enumerate(zip(main_subset, reload_rows)):
            fields = (
                'extraction_schema_ok', 'extraction_tokens', 'extraction_exact',
                'roles_exact', 'relations_exact', 'goal_exact',
                'synthesis_status', 'answer', 'exact_match')
            differences = [field for field in fields if a.get(field) != b.get(field)]
            ca = a.get('extraction_confidence')
            cb = b.get('extraction_confidence')
            if ca is None or cb is None:
                confidence_diff = None if ca == cb else float('inf')
            else:
                confidence_diff = abs(float(ca) - float(cb))
                if math.isfinite(confidence_diff):
                    max_confidence_diff = max(max_confidence_diff, confidence_diff)
            if differences or (confidence_diff is not None
                               and confidence_diff > 1e-6):
                mismatches.append(dict(index=index, fields=differences,
                                       confidence_diff=confidence_diff))
        reload_check = dict(
            subset_rows=subset_n,
            checkpoint_sha256=checkpoint_sha,
            token_vocab_roundtrip=bool(
                reload_payload.get('token_vocab') == list(token_vocab)),
            mismatches=mismatches,
            max_confidence_diff=max_confidence_diff,
            verified=bool(subset_n > 0 and not mismatches
                          and reload_payload.get('token_vocab')
                          == list(token_vocab)))
        _write(out / 'checkpoint-reload-check.json', reload_check)

        ref = _load_164b_reference()
        comparison = _build_comparison(
            ref, dev_extraction['metrics'], sealed_extraction['metrics'],
            dev_end['metrics'], sealed_end['metrics'],
            exposed_extraction['metrics'], exposed_end['metrics'],
            (svamp_extraction['metrics'] if svamp_extraction else None),
            (svamp_end['metrics'] if svamp_end else None),
            splits_manifest, token_vocab, trained)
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

        first_log = trained['logs'][0] if trained['logs'] else None
        last_log = trained['logs'][-1] if trained['logs'] else None
        loss_decreased = bool(
            first_log is not None and last_log is not None
            and last_log['train_loss'] < first_log['train_loss'])
        concept_delta = trained.get('concept_memory_delta') or {}
        concept_updated = bool(
            concept_delta.get('prototypes_l2', 0.0) > 0.0
            and concept_delta.get('token_query_weight_l2', 0.0) > 0.0
            and concept_delta.get('src_embed_weight_l2', 0.0) > 0.0)
        dev_ext_m = dev_extraction['metrics']
        sealed_ext_m = sealed_extraction['metrics']
        dev_end_m = dev_end['metrics']
        sealed_end_m = sealed_end['metrics']
        checks = dict(
            selfcheck=bool(check['all_ok']),
            model_concept_memory_updated=bool(concept_updated),
            concept_memory_diagnostics_reported=bool(
                concept_diag.get('attention', {}).get('tokens', 0) > 0
                and concept_diag.get('prototypes', {}).get('shape')),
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
            training_executed=bool(len(trained['logs']) > 0),
            training_loss_decreased=bool(loss_decreased),
            training_curve_written=bool(
                Path(curve_info['csv']).is_file()
                and Path(curve_info['svg']).is_file()
                and Path(full_curve).is_file()),
            checkpoint_sha_written=bool(checkpoint_sha),
            checkpoint_reload_verified=bool(reload_check['verified']),
            dev_extraction_reported=bool(dev_ext_m['total'] > 0),
            sealed_extraction_reported=bool(sealed_ext_m['total'] > 0),
            dev_end2end_reported=bool(dev_end_m['total'] > 0),
            sealed_end2end_reported=bool(sealed_end_m['total'] > 0),
            confidence_calibration_reported=bool('threshold' in calibration),
            exposed50_regression_reported=True,
            svamp_regression_reported=bool(svamp_end is not None),
            comparison_164b_recorded=bool(
                ref.get('present') and ref.get('checkpoint_intact')
                and comparison.get('matched_split')),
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
        steps_executed = (trained['logs'][-1]['step']
                          if trained['logs'] else 0)
        result.update(
            status=('REAL_LANGUAGE_CONCEPTMEMORY_PILOT_COMPLETE'
                    if all_gates else 'PARTIAL_OR_FAILED'),
            capability_result=capability,
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            training_updates=steps_executed,
            note=('166B real-language ConceptMemory projection: learned token '
                  'embeddings + token-state -> learned ConceptMemory cosine '
                  'projection trained from scratch on ASDiv/MAWPS train '
                  'silver evidence graphs; same matched split/eval as 164B; '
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
            training=dict(
                parameters=trained['parameters'],
                logs=trained['logs'],
                early_stop=trained['early_stop'],
                checkpoint=trained['checkpoint'],
                checkpoint_sha256=checkpoint_sha,
                curve=curve_info, curve_full=full_curve,
                num_concepts=args.num_concepts,
                concept_memory_delta=concept_delta,
                steps_executed=steps_executed),
            concept_diagnostics=concept_diag,
            checkpoint_reload_check=reload_check,
            confidence_calibration=calibration,
            dev_extraction=dev_ext_m,
            dev_end2end=dev_end_m,
            sealed_extraction=sealed_ext_m,
            sealed_end2end=sealed_end_m,
            exposed50_extraction=exposed_extraction['metrics'],
            exposed50_end2end=exposed_end['metrics'],
            svamp_extraction=(svamp_extraction['metrics']
                              if svamp_extraction is not None else None),
            svamp_end2end=(svamp_end['metrics'] if svamp_end is not None
                           else None),
            comparison_164b=comparison,
            lineage=lineage, checks=checks,
            seconds=round(time.monotonic() - started, 3))
        _write(out / 'summary.json', result)

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            ('166B Real-Language ConceptMemory Projection: model token-level '
             'seq2seq antrenat de la zero pe ASDiv/MAWPS train cu grafuri '
             'silver 157A; token embeddings + proiecție învățată token→'
             'ConceptMemory (prototipuri și context de concept învățate); '
             'graf prezis → sinteză nativă 157A → J1–J8 → VM nativ; '
             'comparație matched cu 164B; fără antrenament SVAMP/GSM8K; '
             'fără LLM extern; promotion NONE.'), '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{result['capability_result']}` "
            '(protocol success is not a capability PASS)',
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Extraction metrics', '',
            f"- **dev**: `{dev_ext_m}`",
            f"- **sealed**: `{sealed_ext_m}`",
            f"- **exposed-50**: `{exposed_extraction['metrics']}`",
            f"- **SVAMP**: `{svamp_extraction['metrics'] if svamp_extraction else 'not run'}`",
            '', '## End-to-end predicted graph → synthesis → J1-J8 → native VM', '',
            f"- **dev**: `{dev_end_m}`",
            f"- **sealed**: `{sealed_end_m}`",
            f"- **exposed-50**: `{exposed_end['metrics']}`",
            f"- **SVAMP**: `{svamp_end['metrics'] if svamp_end else 'not run'}`",
            f"- **Calibrare dev (precision target {args.min_precision})**: "
            f"`{calibration}`", '',
            '## ConceptMemory projection diagnostics (dev subset; aggregate only)', '',
            f"- concept memory: `{concept_diag}`",
            f"- parameter deltas (L2 from initialization): `{concept_delta}`", '',
            '## Comparație matched 164B (același split/corpus/runtime)', '',
            f"- scope: `{comparison.get('note')}`",
            f"- reference present: `{comparison.get('reference_present')}`; "
            f"matched split: `{comparison.get('matched_split')}`",
            f"- reference checkpoint intact: "
            f"`{(comparison.get('reference_164b') or {}).get('checkpoint_intact')}`",
            '', '### 164B vs 166B', '']
        lines += _comparison_table(comparison)
        lines += ['', '## Training logs complete', '']
        lines += ref164b._training_table(trained['logs'])
        lines += ['', f"- Parameters: `{trained['parameters']}`; token vocab "
                  f"`{len(token_vocab)}`; evidence vocab "
                  f"`{len(evidence157.EVIDENCE_VOCAB)}`; concepts "
                  f"`{args.num_concepts}`",
                  f"- Early stop: `{trained['early_stop']}`",
                  f"- Checkpoint: `{trained['checkpoint']}` sha256 "
                  f"`{checkpoint_sha}`",
                  f"- Reload check: `{reload_check}`", '',
                  '## Checks', '']
        lines += [f'- {key}: `{value}`' for key, value in checks.items()]
        lines += ['', '## Limits', '',
                  '- Silver labels derived from equations on real ASDiv/MAWPS '
                  'train questions (roles used/distractor, relations/operands/'
                  'results, goal), not general human semantic annotations; '
                  'no claim of general semantic competence.',
                  '- Same split salt NEXUS-158A as 164B for matched comparison; '
                  'sealed_eval was already observed in the 164B lineage, so it '
                  'is a comparative split, not a new unseen seal. SVAMP and '
                  'exposed-50 are observed diagnostics only, never training or '
                  'selection; official GSM8K test untouched.',
                  '- 157A synthesis + 152B J1-J8 verify coherence with the '
                  'predicted graph and native execution; a wrong predicted '
                  'graph can still be coherently accepted. ConceptMemory '
                  'diagnostics are aggregate attention/prototype statistics, '
                  'not human concept labels; no raw third-party question text '
                  'is stored in run artifacts.',
                  '- No external LLM, no Colab/cloud; historical lineage/core/'
                  'checkpoint/access/retention gates checked read-only; '
                  'promotion NONE; human semantic audit pending.', '']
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
            sealed_extraction_exact=sealed_ext_m['extraction_exact_rate'],
            sealed_end2end_correct=sealed_end_m['correct'],
            sealed_end2end_wrong=sealed_end_m['wrong'],
            svamp_correct=(svamp_end['metrics']['correct']
                           if svamp_end else None),
            svamp_wrong=(svamp_end['metrics']['wrong']
                         if svamp_end else None),
            concept_active=(concept_diag.get('attention') or {}).get(
                'active_concepts_gt_uniform'),
            reload_verified=reload_check['verified'],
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
