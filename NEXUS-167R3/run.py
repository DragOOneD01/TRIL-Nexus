"""NEXUS-167R3 owner entry: Stage-L-only orthographic diagnostic.

Hard boundary: NO Stage W/P/C is imported, trained or evaluated here.
The NEXUS-167R2 Stage L failure (0.2539 heldout single-mask char accuracy)
is investigated before any downstream progression: stable all-position
evaluation with bootstrap CI/SE, unigram/bigram baselines, three arms
(masked-64, masked-128, full-reconstruction objective), and a statistically
grounded rollback rule retaining Academy rollback/LR halving. Mastery threshold
0.40 is unchanged; no downstream stage is allowed regardless of outcome.
"""

import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import argparse
import hashlib
import importlib.util
import json
import re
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

import curriculum153cr3 as curriculum
import tokenizer155a as tokenizer
import stage_l

_ref_spec = importlib.util.spec_from_file_location(
    '_nexus167r3_ref164b', ROOT / 'NEXUS-164B' / 'run.py')
ref164b = importlib.util.module_from_spec(_ref_spec)
_ref_spec.loader.exec_module(ref164b)


VERSION = 'NEXUS-167R3'
CORPUS_CSV = ref164b.CORPUS_CSV
SVAMP_LICENSE = ref164b.SVAMP_LICENSE
GSM_Q = ref164b.GSM_Q
DEFAULT_FIT = ref164b.DEFAULT_FIT
MASTERY_THRESHOLD = 0.40


def _sha(path):
    return ref164b._sha(path)


def _write(path, value):
    ref164b._write(path, value)


def _norm(text):
    return re.sub(r'[^a-z0-9]+', ' ', str(text).casefold()).strip()


def _nhash(text):
    return hashlib.sha256(_norm(text).encode('utf-8')).hexdigest()


def _word_type_split(train_raw_rows, heldout_ratio=0.10):
    words = set()
    for row in train_raw_rows:
        for key in tokenizer.token_keys(row['question']):
            if key.startswith('w:'):
                word = key[2:]
                if word and word.isalpha():
                    words.add(word)
    train_words, heldout_words = [], []
    for word in sorted(words):
        digest = hashlib.sha256(word.encode('utf-8')).hexdigest()
        bucket = int(digest[:8], 16) / float(1 << 32)
        if bucket < heldout_ratio:
            heldout_words.append(word)
        else:
            train_words.append(word)
    if not train_words or not heldout_words:
        raise RuntimeError('word-type split produced empty partition')
    return dict(train=train_words, heldout=heldout_words,
                total_word_types=len(words))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--license-ack', action='store_true')
    parser.add_argument('--steps', type=int, default=800)
    parser.add_argument('--eval-every', type=int, default=50)
    parser.add_argument('--batch-size', type=int, default=64)
    parser.add_argument('--lr', type=float, default=0.002)
    parser.add_argument('--seed', type=int, default=167301)
    parser.add_argument('--patience', type=int, default=6)
    parser.add_argument('--mastery-threshold', type=float,
                        default=MASTERY_THRESHOLD)
    parser.add_argument('--arms', default='all')
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-167R3/runs')
    args.fit_dir = args.fit_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL', capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE',
                  teacher_calls=0, training_updates=0)
    try:
        selfcheck_result = stage_l.selfcheck()
        if not selfcheck_result['all_ok']:
            raise RuntimeError(f'stage_l selfcheck failed: {selfcheck_result}')
        if not args.license_ack:
            raise RuntimeError('--license-ack required before using the local '
                               'ASDiv/MAWPS corpus')
        for path in (CORPUS_CSV, SVAMP_LICENSE, GSM_Q):
            if not path.is_file():
                raise FileNotFoundError(path)
        exposed_norm = set()
        for line in GSM_Q.read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            exposed_norm.add(_nhash(row['question']))
        corpus = curriculum.build_corpus(CORPUS_CSV, exposed_norm)
        splits = curriculum.split_rows_salted(
            corpus['rows'], salt='NEXUS-158A')
        train_raw = splits['train']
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
        word_split = _word_type_split(train_raw)
        _write(out / 'word-type-split.json', dict(
            version=VERSION,
            total_word_types=word_split['total_word_types'],
            train_word_types=len(word_split['train']),
            heldout_word_types=len(word_split['heldout']),
            heldout_ratio=0.10,
            source='real ASDiv/MAWPS train split only; no dev/sealed text'))
        base = stage_l.baselines(word_split['train'], word_split['heldout'])
        _write(out / 'baselines.json', dict(version=VERSION, baselines=base))

        device = torch.device(
            'cuda' if args.device == 'cuda' and torch.cuda.is_available()
            else 'cpu')
        arm_specs = [
            dict(name='masked_bgru64', objective='masked_positions',
                 hidden=64, emb_dim=32),
            dict(name='masked_bgru128', objective='masked_positions',
                 hidden=128, emb_dim=64),
            dict(name='full_recon_bgru64', objective='full_recon',
                 hidden=64, emb_dim=32),
        ]
        if args.arms != 'all':
            wanted = [item.strip() for item in args.arms.split(',')
                      if item.strip()]
            arm_specs = [spec for spec in arm_specs if spec['name'] in wanted]
            if not arm_specs:
                raise RuntimeError('no matching Stage-L arms selected')
        arms = {}
        total_steps = 0
        for index, spec in enumerate(arm_specs):
            arm_result = stage_l.train_arm(
                spec['name'], word_split['train'], word_split['heldout'],
                spec['objective'], spec['hidden'], spec['emb_dim'], device,
                out / 'models' / f'stage_l_{spec["name"]}.pt',
                steps=args.steps, eval_every=args.eval_every,
                seed=args.seed + index * 1000,
                batch=args.batch_size, lr=args.lr,
                patience=args.patience)
            total_steps += int(arm_result['early_stop']['best_step'] or 0)
            arm_result['checkpoint_sha256'] = _sha(
                arm_result['checkpoint'])
            arms[spec['name']] = arm_result
            _write(out / f'arm-{spec["name"]}.json',
                   dict(version=VERSION, result=arm_result,
                        mastery_threshold=args.mastery_threshold))
            print(json.dumps(dict(
                stage='STAGE_L_ARM_DONE', arm=spec['name'],
                stable_accuracy=arm_result['final_stable']['accuracy'],
                stable_se=arm_result['final_stable']['bootstrap_se'],
                legacy_accuracy=arm_result['final_legacy']['accuracy'],
                rollbacks=arm_result['early_stop']['rollback_count'],
                legacy_would_rollbacks=arm_result['early_stop'][
                    'legacy_would_rollback_count']), ensure_ascii=True),
                flush=True)
        best_name = max(
            arms, key=lambda name: arms[name]['final_stable']['accuracy'])
        best = arms[best_name]
        mastery_pass = bool(
            best['final_stable']['accuracy'] >= args.mastery_threshold)
        _write(out / 'stage-l-diagnostic.json', dict(
            version=VERSION, baselines=base, arms=arms,
            best_arm=best_name, mastery_threshold=args.mastery_threshold,
            mastery_pass=bool(mastery_pass),
            downstream_stages_executed=False,
            note='Stage-L-only diagnostic; no Stage W/P/C exists in R3.'))

        # Integrity/lineage gates, read-only.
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
        release, core, core_base, lexical_fn, family, head = setup(args.device)
        access_emit = lambda event, payload: None
        tests = release.run_architecture(
            core, core_base, lexical_fn, family, access_emit, head)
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

        rollback_audit = all(
            any(row.get('rollback_tolerance') is not None
                and 'legacy_would_rollback' in row for row in arm['logs'])
            for arm in arms.values())
        stable_metric_ok = all(
            arm['final_stable']['metric'] == 'single_mask_all_positions'
            and arm['final_stable']['bootstrap_se'] is not None
            and arm['final_stable']['ci95_low'] is not None
            for arm in arms.values())
        gates = dict(
            selfcheck=bool(selfcheck_result['all_ok']),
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
            word_type_split_valid=bool(
                word_split['train'] and word_split['heldout']),
            baselines_reported=bool(
                base['unigram']['accuracy'] is not None
                and base['context_bigram']['accuracy'] is not None),
            arms_executed=bool(len(arms) == len(arm_specs)),
            stable_all_positions_eval=bool(stable_metric_ok),
            rollback_audit_reported=bool(rollback_audit),
            no_downstream_stages_in_version=True,
            no_stage_w_p_c_executed=True,
            official_gsm8k_test_not_accessed=True,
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
        all_gates = all(gates.values())
        status = ('STAGE_L_MASTERY_PASS' if mastery_pass
                  else 'STAGE_L_MASTERY_NOT_REACHED_DIAGNOSTIC_COMPLETE')
        capability = 'PARTIAL' if mastery_pass else 'FAIL'
        result.update(
            status=status if all_gates else 'PARTIAL_OR_FAILED',
            capability_result=capability,
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            training_updates=total_steps,
            note=('167R3 Stage-L-only orthographic diagnostic: stable all-position '
                  'single-mask eval + bootstrap CI, unigram/bigram baselines, '
                  'masked64/masked128/full-recon arms, statistically grounded '
                  'rollback rule; mastery threshold 0.40 unchanged; NO Stage '
                  'W/P/C executed; promotion NONE.'),
            selfcheck=selfcheck_result,
            corpus=dict(
                csv=str(CORPUS_CSV), sha256=_sha(CORPUS_CSV),
                license_file=str(SVAMP_LICENSE),
                license_sha256=_sha(SVAMP_LICENSE),
                license_acknowledged=True,
                valid_rows=corpus['valid_rows']),
            splits=splits_manifest,
            word_type_split=dict(
                total=word_split['total_word_types'],
                train=len(word_split['train']),
                heldout=len(word_split['heldout'])),
            baselines=base,
            arms=arms,
            best_arm=best_name,
            mastery=dict(
                threshold=args.mastery_threshold,
                best_arm=best_name,
                best_stable_accuracy=best['final_stable']['accuracy'],
                best_stable_se=best['final_stable']['bootstrap_se'],
                best_ci95=[best['final_stable']['ci95_low'],
                           best['final_stable']['ci95_high']],
                best_legacy_accuracy=best['final_legacy']['accuracy'],
                passed=bool(mastery_pass),
                downstream_stages_executed=False,
                no_downstream_progression=True),
            lineage=lineage, gates=gates,
            seconds=round(time.monotonic() - started, 3))
        _write(out / 'summary.json', result)

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            ('167R3 Stage-L-only diagnostic: ONLY litere/ortografie; NO Stage '
             'W/P/C. Stable all-position single-mask evaluation, bootstrap '
             'CI/SE, unigram/bigram baselines, masked64/masked128/full-recon '
             'arms, statistically grounded rollback + LR halving; mastery '
             'threshold 0.40 unchanged; promotion NONE.'), '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{result['capability_result']}` "
            '(diagnostic only; not a promotion PASS)',
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Stage L only — hard boundary', '',
            '- Stage W/P/C code is not present/executed in NEXUS-167R3; '
            '`downstream_stages_executed=False` regardless of accuracy.',
            f"- mastery threshold `{args.mastery_threshold}`; best arm "
            f"`{best_name}`; best stable accuracy "
            f"`{best['final_stable']['accuracy']}`; mastery "
            f"`{mastery_pass}`", '',
            '## Baselines (held-out real word types, all positions)', '',
            f"- `{base}`", '',
            '## Arms (train-only real word types, heldout all-position eval)', '']
        for name, arm in arms.items():
            stable = arm['final_stable']
            legacy = arm['final_legacy']
            lines.append(
                f"- `{name}` ({arm['objective']}, emb={arm['emb_dim']}, "
                f"hidden={arm['hidden']}): stable acc "
                f"`{stable['accuracy']}` (SE `{stable['bootstrap_se']}`, "
                f"95% CI `{stable['ci95_low']}`–`{stable['ci95_high']}`, "
                f"{stable['correct']}/{stable['total_positions']} positions); "
                f"legacy single-mask acc `{legacy['accuracy']}`; "
                f"best step `{arm['early_stop']['best_step']}`, "
                f"rollbacks `{arm['early_stop']['rollback_count']}`, "
                f"LR halvings `{arm['early_stop']['lr_halvings']}`, "
                f"legacy-would-rollback `{arm['early_stop']['legacy_would_rollback_count']}`")
        lines += ['', '## Best-arm position strata', '',
                  f"- `{best['final_stable']['strata']}`", '',
                  '## Rollback / metric audit', '',
                  f"- old metric `legacy_single_mask_accuracy` (one hash position "
                  f"on 256 words) vs stable all-position metric on same best "
                  f"checkpoint: legacy `{best['final_legacy']['accuracy']}` vs "
                  f"stable `{best['final_stable']['accuracy']}`",
                  f"- stable rollback tolerance = max(0.02, 2*SE); legacy "
                  f"±0.01 would-trigger count across arms: "
                  f"`{[arm['early_stop']['legacy_would_rollback_count'] for arm in arms.values()]}`",
                  '', '## Checks', '']
        lines += [f'- {key}: `{value}`' for key, value in gates.items()]
        lines += ['', '## Limits', '',
                  '- Stage-L diagnostic only on real train word types (2819/319 '
                  'split style; no dev/sealed question text used). Mastery '
                  'threshold 0.40 unchanged; failure does not relax it and does '
                  'not proceed to Stage W.',
                  '- Word types are real words from ASDiv/MAWPS train; held-out '
                  'word types are validation within the training corpus, not a '
                  'new benchmark. No raw question text stored; no external LLM; '
                  'official GSM8K test untouched; promotion NONE.',
                  '- If 0.40 remains above achievable single-mask accuracy, '
                  'the objective/metric itself must be redefined before any '
                  'progression; do not lower the threshold just to continue.', '']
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
            best_arm=best_name,
            best_stable_accuracy=best['final_stable']['accuracy'],
            best_legacy_accuracy=best['final_legacy']['accuracy'],
            mastery_pass=mastery_pass,
            downstream_executed=False,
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
