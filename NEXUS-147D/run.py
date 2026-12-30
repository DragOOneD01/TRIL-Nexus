"""NEXUS-147D owner entry: observability + gate-validity-corrected B2.

Changes vs B2R1:
- T1 weighted reliability policy (rule baseline non-exact) + internet ablation;
- T2 held-out natural phrasings with zero exact train-text overlap;
- every per-case T1/T2 prediction persisted and metrics recomputed from saved
  cases (fixes B2R1 UNVERIFIABLE audit items);
- preregistration criteria/hash written before acquisition/training.
No external LLM; internet only via allowlisted live/snapshot gateway; promotion NONE.
"""

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for extra in (str(HERE), str(ROOT / 'NEXUS-147B-2R1'),
              str(ROOT / 'NEXUS-147B-2'), str(ROOT / 'NEXUS-147A')):
    if extra not in sys.path:
        sys.path.insert(1, extra)

_R0 = ROOT / 'NEXUS-146' / 'run.py'
_spec = importlib.util.spec_from_file_location('_nexus146_runner', _R0)
_runner = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _runner
_spec.loader.exec_module(_runner)

import torch
import gateway147b2
import native_aggregate147b2
import early_stop147b2
import t1_147d
import t2_147d
from inventory147a import build_inventory as build_inventory147a
from inventory147a import inventory_markdown


VERSION = 'NEXUS-147D'
DEFAULT_FIT = _runner.DEFAULT_FIT
PREREG_TEXT = """# NEXUS-147D pre-registration (fixed before run)

T1: exam_accuracy >= 0.98; false_accept == 0; rule_baseline_accuracy <=
exam_accuracy - 0.05; internet_ablation_accuracy <= exam_accuracy - 0.15;
early stop respected if dev target reached; parameters <= 100000.
T2: per-class accuracy >= 0.85; false_aggregate == 0; native aggregate and
standard answers correct; exact train/exam text overlap == 0; early stop
respected if dev target reached; parameters <= 100000.
All metrics must be recomputable from persisted per-case records. Historical
integrity/native access/retention/HRL frozen gates must pass. PASS requires live
acquisition; snapshot replay is diagnostic only. Labels remain declared
synthetic trust policy (T1) and bounded template/natural-phrase behavior (T2).
"""


def _sha(path):
    return _runner.sha(path)


def _write(path, value):
    _runner.write(path, value)


def _sha_text(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _verify_raw(acq):
    root = Path(acq['cache_dir'])
    checked = 0
    bad = []
    for term, providers in acq['records'].items():
        for provider, row in providers.items():
            if not row.get('ok'):
                continue
            path = root / provider / (term + '.json')
            if not path.is_file():
                bad.append(f'{provider}:{term}:missing')
                continue
            checked += 1
            if hashlib.sha256(path.read_bytes()).hexdigest() != row.get('sha256'):
                bad.append(f'{provider}:{term}:hash_mismatch')
    return dict(checked=checked, bad=bad, all_verified=bool(checked and not bad))


def _t1_metrics(details, y):
    labels = y.cpu().tolist()
    pred = details['predictions']
    total = len(labels)
    correct = sum(a == b for a, b in zip(pred, labels))
    false_accept = sum(1 for p, l in zip(pred, labels) if p == 0 and l != 0)
    per_class = {}
    for idx, name in enumerate(t1_147d.LABELS):
        n = sum(1 for l in labels if l == idx)
        c = sum(1 for p, l in zip(pred, labels) if l == idx and p == idx)
        per_class[name] = dict(total=n, correct=c,
                               accuracy=(c / n if n else 0.0))
    return dict(total=total, accuracy=correct / total if total else 0.0,
                false_accept=false_accept, per_class=per_class)


def _t2_metrics(cases):
    per_class = {name: dict(total=0, correct=0)
                 for name in t2_147d.CLASSES}
    out = dict(total=len(cases), label_correct=0, false_aggregate=0,
               per_class=per_class, native_aggregate_total=0,
               native_aggregate_correct=0, native_standard_total=0,
               native_standard_correct=0, unknown_total=0,
               unknown_correct=0)
    for case in cases:
        expected = case['expected_label']
        predicted = case['predicted']
        ok = predicted == expected
        out['label_correct'] += int(ok)
        if expected in per_class:
            per_class[expected]['total'] += 1
            per_class[expected]['correct'] += int(ok)
        if predicted == 'aggregate_total' and expected != 'aggregate_total':
            out['false_aggregate'] += 1
        if predicted == 'aggregate_total':
            out['native_aggregate_total'] += 1
            out['native_aggregate_correct'] += int(bool(case.get('native_ok')))
        if predicted == 'standard_query' and case.get('native_ok') is not None:
            out['native_standard_total'] += 1
            out['native_standard_correct'] += int(bool(case.get('native_ok')))
        if expected == 'unknown_request':
            out['unknown_total'] += 1
            out['unknown_correct'] += int(predicted == 'unknown_request')
    return out


def report(folder, data):
    lines = [
        f"# {VERSION} — {data.get('status')}", '',
        'Production promotion — none.',
        'NEXUS-147D: B2 redesign with per-case observability, internet ablation, '
        'held-out natural phrasings and preregistered gate criteria.', '',
        f"capability_result — `{data.get('capability_result', 'UNKNOWN')}`",
        f"provenance_status — `{data.get('provenance_status', 'UNKNOWN')}`",
        f"promotion — `{data.get('promotion', 'NONE')}`.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    gates = data.get('gates') or {}
    if gates:
        lines += ['## Gates', '']
        for k, v in gates.items():
            lines.append(f'- {k}: `{v}`')
        lines.append('')
    lines += ['## Preregistration', '',
              f"- Hash: `{data.get('preregistration_sha256')}`",
              f"- File: `{folder / 'PREREGISTRATION.md'}`", '',
              '## T1 metrics', '',
              f"`{json.dumps(data.get('t1_metrics'), ensure_ascii=True, sort_keys=True)}`", '',
              '## T2 metrics', '',
              f"`{json.dumps(data.get('t2_metrics'), ensure_ascii=True, sort_keys=True)}`", '',
              '## Overlap audit', '',
              f"`{json.dumps(data.get('overlap'), ensure_ascii=True, sort_keys=True)}`", '',
              '## Observability', '',
              f"- Metrics recomputed from saved cases: `{data.get('observability', {}).get('all_match')}`",
              f"- Details: `{json.dumps(data.get('observability'), ensure_ascii=True, sort_keys=True)}`", '',
              '## Scope and limits', '',
              '- T1 labels remain a declared weighted synthetic trust policy over real public provider packs; not external web truth. Rule baseline and internet ablation are explicit validity controls.',
              '- T2 exam uses manually authored held-out natural phrasings with zero exact train-text overlap; exact/token overlap is reported; bounded template/vocabulary distribution, not open-domain NLU.',
              '- Per-case predictions/features are persisted for audit; no external LLM; promotion NONE; human semantic audit pending.', '']
    (folder / 'REPORT.md').write_text('\n'.join(lines) + '\n',
                                       encoding='utf-8', newline='\n')


def archive(folder):
    with ZipFile(folder / 'results.zip', 'x', ZIP_DEFLATED,
                 compresslevel=5) as bundle:
        for path in sorted(folder.rglob('*')):
            if path.is_file() and path.suffix != '.zip':
                bundle.write(path, 'run/' + path.relative_to(folder).as_posix(),
                             compress_type=(ZIP_STORED if path.suffix == '.pt'
                                            else ZIP_DEFLATED))
        for path in HERE.iterdir():
            if path.suffix in ('.py', '.md'):
                bundle.write(path, 'source/' + VERSION + '/' + path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--checkpoints', type=Path, default=None)
    parser.add_argument('--hrl-seed', type=int, default=146001)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--snapshot-dir', type=Path)
    parser.add_argument('--t1-steps', type=int, default=600)
    parser.add_argument('--t2-steps', type=int, default=400)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-147D/runs')
    if args.live == bool(args.snapshot_dir):
        parser.error('choose exactly one of --live or --snapshot-dir')
    args.fit_dir = args.fit_dir.resolve()
    if args.snapshot_dir is not None:
        args.snapshot_dir = args.snapshot_dir.resolve()
    from study091r4 import setup
    out.mkdir(parents=True, exist_ok=False)
    emit = _runner.log(out, True)
    result = dict(version=VERSION, status='FAIL', capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE',
                  command=[sys.executable, *sys.argv])
    started = time.monotonic()
    try:
        prereg_sha = _sha_text(PREREG_TEXT)
        (out / 'PREREGISTRATION.md').write_text(PREREG_TEXT, encoding='utf-8',
                                                newline='\n')
        _write(out / 'preregistration.json',
               dict(version=VERSION, sha256=prereg_sha, text=PREREG_TEXT))
        _write(out / 'manifest.json', dict(
            version=VERSION, fit_dir=str(args.fit_dir),
            source={p.name: _sha(p) for p in HERE.iterdir()
                    if p.suffix in ('.py', '.md')}))
        inventory = build_inventory147a(ROOT, args.fit_dir)
        _write(out / 'inventory.json', inventory)
        (out / 'INVENTORY_STEP_A.md').write_text(
            inventory_markdown(inventory), encoding='utf-8', newline='\n')
        emit('STEP_A', components=inventory.get('component_count'),
             all_components_present=inventory.get('all_components_present'),
             all_markers_ok=inventory.get('all_markers_ok'),
             all_checkpoints_unchanged=inventory.get('all_checkpoints_unchanged'))

        all_terms = (list(t1_147d.TRAIN_TERMS) + list(t1_147d.DEV_TERMS)
                     + list(t1_147d.EXAM_TERMS))
        acquisition = gateway147b2.acquire_terms(
            all_terms, out / 'internet-cache', live=args.live,
            snapshot_dir=args.snapshot_dir)
        _write(out / 'internet-evidence.json', dict(
            mode=acquisition['mode'], cache_dir=acquisition['cache_dir'],
            requests=acquisition['requests'], records=acquisition['records']))
        raw_verify = _verify_raw(acquisition)
        split_map = {t: 'train' for t in t1_147d.TRAIN_TERMS}
        split_map.update({t: 'dev' for t in t1_147d.DEV_TERMS})
        split_map.update({t: 'exam' for t in t1_147d.EXAM_TERMS})
        term_rows = []
        coverage_ok = True
        providers_seen = set()
        for term in all_terms:
            providers = acquisition['records'][term]
            valid = [p for p, row in providers.items() if row.get('ok')]
            providers_seen.update(valid)
            if len(valid) < 2:
                coverage_ok = False
            term_rows.append(dict(
                term=term, split=split_map[term], valid_providers=valid,
                errors={p: row.get('error') for p, row in providers.items()
                        if not row.get('ok') and row.get('error')}))
        internet = dict(
            mode=acquisition['mode'], requests=acquisition['requests'],
            cache_dir=acquisition['cache_dir'],
            raw_verified=raw_verify['all_verified'],
            raw_checked=raw_verify['checked'], raw_bad=raw_verify['bad'],
            term_rows=term_rows,
            provider_coverage={r['term']: len(r['valid_providers'])
                               for r in term_rows})
        emit('INTERNET', mode=acquisition['mode'],
             requests=acquisition['requests'], coverage_ok=coverage_ok,
             raw_verified=raw_verify['all_verified'])

        release, core, base, lexical, family, head = setup(args.device)
        model, info = _runner._load_direct_frozen(core, args.fit_dir)
        selector = _runner.FrontierEvidenceSelector(
            device=args.device, checkpoints=args.checkpoints,
            seed=args.hrl_seed)
        config = selector.config()
        device = core.rt.d

        # T1
        t1_train_x, t1_train_y, t1_train_meta = t1_147d.build_examples(
            acquisition['records'], t1_147d.TRAIN_TERMS)
        t1_dev_x, t1_dev_y, t1_dev_meta = t1_147d.build_examples(
            acquisition['records'], t1_147d.DEV_TERMS)
        t1_exam_x, t1_exam_y, t1_exam_meta = t1_147d.build_examples(
            acquisition['records'], t1_147d.EXAM_TERMS)
        t1_train = t1_147d.train_model(
            t1_train_x, t1_train_y, t1_dev_x, t1_dev_y, device,
            out / 'models' / 't1_adjudicator.pt', steps=args.t1_steps)
        t1_train_eval = t1_147d.evaluate_details(
            t1_train['model'], t1_train_x, t1_train_y, device)
        t1_dev_eval = t1_147d.evaluate_details(
            t1_train['model'], t1_dev_x, t1_dev_y, device)
        t1_exam_eval = t1_147d.evaluate_details(
            t1_train['model'], t1_exam_x, t1_exam_y, device)
        t1_metrics = dict(
            train=_t1_metrics(t1_train_eval, t1_train_y),
            dev=_t1_metrics(t1_dev_eval, t1_dev_y),
            exam=_t1_metrics(t1_exam_eval, t1_exam_y))
        rule_preds = [t1_147d.rule_predict(row)
                      for row in t1_exam_x.cpu().tolist()]
        labels = t1_exam_y.cpu().tolist()
        rule_accuracy = sum(a == b for a, b in zip(rule_preds, labels)) / len(labels)
        ablation_loss, ablation_correct, ablation_pred = t1_147d._eval(
            t1_train['model'], t1_147d.ablate_provider_features(t1_exam_x),
            t1_exam_y, device)
        ablation_accuracy = ablation_correct / len(labels)
        t1_case_rows = []
        for split_name, meta, y, pred in (
                ('train', t1_train_meta, t1_train_y,
                 t1_train_eval['predictions']),
                ('dev', t1_dev_meta, t1_dev_y, t1_dev_eval['predictions']),
                ('exam', t1_exam_meta, t1_exam_y,
                 t1_exam_eval['predictions'])):
            for row, label, guess in zip(meta, y.cpu().tolist(), pred):
                t1_case_rows.append(dict(
                    split=split_name, term=row['term'], features=row,
                    label=label, prediction=guess))
        for row, label, rp, ap in zip(t1_exam_meta, labels, rule_preds,
                                      ablation_pred.tolist()):
            for target in t1_case_rows:
                if (target['split'] == 'exam' and target['term'] == row['term']
                        and target['features'] == dict(row)):
                    target['rule_prediction'] = rp
                    target['ablation_prediction'] = ap
                    break
        _write(out / 't1-case-results.json', dict(
            labels=t1_147d.LABELS, cases=t1_case_rows))
        t1_results = dict(
            parameters=t1_train['parameters'],
            training=t1_train['train'], dev=t1_train['dev'],
            early_stop=t1_train['early_stop'], logs=t1_train['logs'],
            metrics=t1_metrics, rule_accuracy=rule_accuracy,
            ablation_accuracy=ablation_accuracy,
            ablation_loss=ablation_loss, checkpoint=t1_train['checkpoint'],
            case_results='t1-case-results.json')
        _write(out / 't1-results.json', t1_results)

        # T2 held-out natural exam
        t2_train_rows = t2_147d.build_cases(
            t2_147d.AGG_FRAMES_TRAIN, t2_147d.STD_FRAMES_TRAIN,
            t2_147d.UNKNOWN_TRAIN, t2_147d.COLORS_TRAIN,
            t2_147d.ITEMS_TRAIN)
        t2_dev_rows = t2_147d.build_cases(
            t2_147d.AGG_FRAMES_DEV, t2_147d.STD_FRAMES_DEV,
            t2_147d.UNKNOWN_DEV, t2_147d.COLORS_DEV, t2_147d.ITEMS_DEV)
        t2_exam_rows = t2_147d.build_exam_cases()
        t2_train = t2_147d.train_model(
            t2_train_rows, t2_dev_rows, device,
            out / 'models' / 't2_query_intent.pt', steps=args.t2_steps)
        t2_case_rows = []
        for case in t2_exam_rows:
            prediction = t2_147d.predict(t2_train['model'], case['text'],
                                         device)
            predicted_label = prediction['index']
            native_ok = None
            native_answer = None
            if predicted_label == 0:
                owner = prediction.get('owner') or case.get('owner')
                execution = native_aggregate147b2.execute_aggregate_total(
                    case.get('world') or [],
                    dict(op='aggregate_total', owner=owner))
                native_ok = bool(execution['executed'] and
                                 execution.get('answer') == case.get('expected_answer'))
                native_answer = execution.get('answer')
            elif predicted_label == 1 and 'world' in case:
                objective, _c, _all = _runner.select_objective(
                    model, None, case['text'], 'frozen')
                execution = (_runner._native_evaluate(
                    core, dict(world=case['world']), objective)
                    if objective is not None else
                    dict(executed=False, answer=None, status=None, issue=None))
                native_ok = bool(
                    execution['executed']
                    and execution.get('answer') == case.get('expected_answer')
                    and objective == case.get('expected_objective'))
                native_answer = execution.get('answer')
            t2_case_rows.append(dict(
                id=case['id'], text=case['text'],
                expected_label=t2_147d.CLASSES[case['expected_label']],
                predicted=prediction['label'],
                probabilities=prediction['probabilities'],
                owner=prediction.get('owner'), label_ok=bool(
                    predicted_label == case['expected_label']),
                native_ok=native_ok, native_answer=native_answer,
                expected_answer=case.get('expected_answer')))
        t2_metrics = _t2_metrics(t2_case_rows)
        train_texts = {row['text'] for row in t2_train_rows}
        exam_texts = [case['text'] for case in t2_exam_rows]
        overlap_exact = sum(1 for t in exam_texts if t in train_texts)
        train_tokens = set()
        for row in t2_train_rows:
            train_tokens.update(t2_147d.tokens(row['text']))
        overlap_by_class = {}
        for name in t2_147d.CLASSES:
            texts = [case['text'] for case in t2_exam_rows
                     if t2_147d.CLASSES[case['expected_label']] == name]
            et = set()
            for t in texts:
                et.update(t2_147d.tokens(t))
            overlap_by_class[name] = dict(
                exam_cases=len(texts),
                exact_in_train=sum(1 for t in texts if t in train_texts),
                token_coverage=(len(et & train_tokens) / len(et) if et else None))
        overlap = dict(exact_text_overlap=overlap_exact,
                       by_class=overlap_by_class)
        t2_results = dict(
            parameters=t2_train['parameters'], training=t2_train['train'],
            dev=t2_train['dev'], early_stop=t2_train['early_stop'],
            logs=t2_train['logs'], metrics=t2_metrics,
            aggregate_selfcheck=native_aggregate147b2.selfcheck(),
            early_selfcheck=early_stop147b2.selfcheck(),
            overlap=overlap, checkpoint=t2_train['checkpoint'],
            case_results='t2-case-results.json')
        _write(out / 't2-case-results.json', dict(cases=t2_case_rows))
        _write(out / 't2-results.json', t2_results)
        emit('T1', accuracy=t1_metrics['exam']['accuracy'],
             rule_accuracy=rule_accuracy,
             ablation_accuracy=ablation_accuracy,
             early_stop=t1_train['early_stop'])
        emit('T2', accuracy=(t2_metrics['label_correct'] / t2_metrics['total']),
             overlap=overlap_exact, early_stop=t2_train['early_stop'])

        # Observability self-recompute from persisted case files.
        t1_saved = json.loads((out / 't1-case-results.json').read_text(encoding='utf-8'))
        t1_exam_cases = [c for c in t1_saved['cases'] if c['split'] == 'exam']
        t1_re_accuracy = sum(c['prediction'] == c['label']
                             for c in t1_exam_cases) / len(t1_exam_cases)
        t1_re_false_accept = sum(
            1 for c in t1_exam_cases
            if c['prediction'] == 0 and c['label'] != 0)
        t1_re_rule = sum(c['rule_prediction'] == c['label']
                         for c in t1_exam_cases) / len(t1_exam_cases)
        t1_re_ablation = sum(c['ablation_prediction'] == c['label']
                             for c in t1_exam_cases) / len(t1_exam_cases)
        t2_saved = json.loads((out / 't2-case-results.json').read_text(encoding='utf-8'))
        t2_re = _t2_metrics(t2_saved['cases'])
        obs_checks = dict(
            t1_accuracy=abs(t1_re_accuracy - t1_metrics['exam']['accuracy']) < 1e-12,
            t1_false_accept=t1_re_false_accept == t1_metrics['exam']['false_accept'],
            t1_rule=abs(t1_re_rule - rule_accuracy) < 1e-12,
            t1_ablation=abs(t1_re_ablation - ablation_accuracy) < 1e-12,
            t2_metrics=(t2_re == {k: v for k, v in t2_metrics.items()
                                  if k in t2_re}))
        observability = dict(checks=obs_checks,
                             all_match=all(obs_checks.values()))

        # Native gates
        access_emit = lambda event, payload: emit(
            'ARCHITECTURAL_GATE', gate_event=event,
            gate_id=payload.get('id'), passed=payload.get('passed'))
        tests = release.run_architecture(
            core, base, lexical, family, access_emit, head)
        _write(out / 'native-access.json', dict(tests=tests))
        native_access_pass = bool(
            len(tests) == 11 and all(t.get('passed') for t in tests))
        retained = release.old.retention(core, out)
        retention = {k: list(v) for k, v in retained.items()}
        retention_match = retention == dict(
            inventory=[48, 48], relation=[32, 32], conversation=[28, 28],
            math=[5, 5], transformations=[43, 43])
        checkpoints = _runner._checkpoints_integrity(args.fit_dir)
        checkpoint_integrity = all(item['unchanged']
                                   for item in checkpoints.values())
        checkpoint_unchanged = bool(
            info['integrity'] and _sha(Path(info['path'])) == info['sha256'])
        historical_unchanged = bool(core.unchanged())
        hrl_frozen = bool(config.get('frozen') is True
                          and config.get('new_parameters') == 0
                          and config.get('weight_updates') == 0)
        t1_accuracy = t1_metrics['exam']['accuracy']
        t2_class_acc = {
            name: (t2_metrics['per_class'][name]['correct']
                   / max(1, t2_metrics['per_class'][name]['total']))
            for name in t2_147d.CLASSES}
        gates = dict(
            all_components_present=inventory.get('all_components_present'),
            all_interface_markers=inventory.get('all_markers_ok'),
            checkpoint_integrity=bool(checkpoint_integrity and checkpoint_unchanged),
            historical_core_unchanged=historical_unchanged,
            native_access_regressions=native_access_pass,
            native_retention=retention_match,
            hrl_frontier_frozen=hrl_frozen,
            preregistration_present=bool(prereg_sha),
            t1_provider_coverage=bool(coverage_ok and len(providers_seen) >= 2),
            t1_raw_evidence_verified=bool(raw_verify['all_verified']),
            t1_live_acquisition=(acquisition['mode'] == 'live_https'),
            t1_exam_accuracy=bool(t1_accuracy >= 0.98),
            t1_false_accept_zero=bool(t1_metrics['exam']['false_accept'] == 0),
            t1_rule_baseline_lower=bool(rule_accuracy <= t1_accuracy - 0.05),
            t1_internet_ablation_drop=bool(
                t1_accuracy - ablation_accuracy >= 0.15),
            t1_early_stop_respected=bool(
                t1_train['dev']['accuracy'] < 1.0 - 1e-12
                or t1_train['early_stop'].get('stopped_early')),
            t1_parameters_bounded=bool(t1_train['parameters'] <= 100000),
            t2_aggregate_selfcheck=bool(
                all(native_aggregate147b2.selfcheck()['checks'].values())),
            t2_early_stop_selfcheck=bool(
                early_stop147b2.selfcheck()['stopped_early']),
            t2_early_stop_respected=bool(
                t2_train['dev']['accuracy'] < 1.0 - 1e-12
                or t2_train['early_stop'].get('stopped_early')),
            t2_aggregate_recall=bool(t2_class_acc['aggregate_total'] >= 0.85),
            t2_standard_accuracy=bool(t2_class_acc['standard_query'] >= 0.85),
            t2_unknown_accuracy=bool(t2_class_acc['unknown_request'] >= 0.85),
            t2_no_false_aggregate=bool(t2_metrics['false_aggregate'] == 0),
            t2_native_aggregate_correct=bool(
                t2_metrics['native_aggregate_total'] > 0
                and t2_metrics['native_aggregate_correct']
                == t2_metrics['native_aggregate_total']),
            t2_native_standard_correct=bool(
                t2_metrics['native_standard_total'] > 0
                and t2_metrics['native_standard_correct']
                == t2_metrics['native_standard_total']),
            t2_zero_exact_train_overlap=bool(overlap_exact == 0),
            t2_parameters_bounded=bool(t2_train['parameters'] <= 100000),
            observability_recomputed_from_saved_cases=bool(
                observability['all_match']),
        )
        all_pass = all(gates.values())
        historical_provenance = bool(
            inventory.get('all_components_present')
            and inventory.get('all_markers_ok')
            and inventory.get('all_checkpoints_unchanged')
            and checkpoint_integrity and checkpoint_unchanged
            and historical_unchanged)
        provenance_ok = bool(
            historical_provenance and raw_verify['all_verified']
            and acquisition['mode'] == 'live_https')
        result.update(
            status='DIAGNOSTIC' if all_pass else 'PARTIAL_OR_FAILED',
            capability_result='PASS' if all_pass else 'PARTIAL',
            provenance_status='VERIFIED' if provenance_ok else 'UNKNOWN',
            inventory=dict(
                component_count=inventory.get('component_count'),
                all_components_present=inventory.get('all_components_present'),
                all_markers_ok=inventory.get('all_markers_ok'),
                all_checkpoints_unchanged=inventory.get('all_checkpoints_unchanged')),
            checkpoint=info, checkpoint_unchanged=checkpoint_unchanged,
            historical_unchanged=historical_unchanged,
            hrl_config=config, internet=internet,
            preregistration_sha256=prereg_sha,
            t1_metrics=t1_metrics, t1_rule_accuracy=rule_accuracy,
            t1_ablation_accuracy=ablation_accuracy,
            t1_early_stop=t1_train['early_stop'],
            t1_parameters=t1_train['parameters'],
            t2_metrics=t2_metrics, t2_early_stop=t2_train['early_stop'],
            t2_parameters=t2_train['parameters'], overlap=overlap,
            observability=observability, gates=gates,
            native_access_total=len(tests),
            native_access_passed=sum(1 for t in tests if t.get('passed')),
            retention=retention, retention_match=retention_match,
            note=('NEXUS-147D observability + gate-validity-corrected B2; '
                  'no LLM; promotion NONE.'))
        emit('EVALUATED', gates=gates,
             capability_result=result['capability_result'],
             provenance_status=result['provenance_status'])
    except Exception:
        result.update(status='FAIL', capability_result='FAIL',
                      provenance_status='UNKNOWN',
                      error=traceback.format_exc())
        emit('ERROR', detail=result['error'])
    result['seconds'] = time.monotonic() - started
    _write(out / 'summary.json', result)
    report(out, result)
    emit('DONE', status=result['status'], folder=str(out))
    archive(out)
    return int('error' in result)


if __name__ == '__main__':
    raise SystemExit(main())
