"""NEXUS-147B-2 owner entry: T1 internet evidence adjudication + T2 aggregate.

T1: allowlisted live/snapshot public internet evidence (Wikipedia, Wiktionary,
Wikidata, Datamuse) with NEXUS-012-style gateway boundary + provenance; new
small EvidenceAdjudicator trained with dev-only early stop; offline exam on
held-out terms from saved evidence features.

T2: new versioned native `aggregate_total` operation extension + new small
QueryIntentNet trained with dev-only early stop; offline exam on held-out
phrasings, native answer verification and standard-query retention.

No external LLM; no hardcoded answer lookup; historical artifacts read-only;
promotion NONE.
"""

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

_R0 = ROOT / 'NEXUS-146' / 'run.py'
_spec = importlib.util.spec_from_file_location('_nexus146_runner', _R0)
_runner = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _runner
_spec.loader.exec_module(_runner)

if str(ROOT / 'NEXUS-147A') not in sys.path:
    sys.path.insert(1, str(ROOT / 'NEXUS-147A'))

import torch
import gateway147b2
import native_aggregate147b2
import early_stop147b2
import t1_147b2
import t2_147b2
from inventory147a import build_inventory as build_inventory147a
from inventory147a import inventory_markdown


VERSION = 'NEXUS-147B-2'
DEFAULT_FIT = _runner.DEFAULT_FIT


def _sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _verify_raw_evidence(acquisition):
    root = Path(acquisition['cache_dir'])
    checked = 0
    bad = []
    for term, providers in acquisition['records'].items():
        for provider, row in providers.items():
            if not row.get('ok'):
                continue
            path = root / provider / (term + '.json')
            if not path.is_file():
                bad.append(f'{provider}:{term}:missing')
                continue
            digest = _sha_bytes(path.read_bytes())
            checked += 1
            if digest != row.get('sha256'):
                bad.append(f'{provider}:{term}:hash_mismatch')
    return dict(checked=checked, bad=bad, all_verified=bool(checked and not bad))


def _t1_gate_summary(t1_train, t1_train_eval, t1_dev_eval, t1_exam_eval):
    early = t1_train['early_stop']
    target_reached = bool(t1_dev_eval['accuracy'] >= 1.0 - 1e-12)
    return dict(
        early_stop_logged=bool(early.get('target_score') == 1.0),
        early_stop_respected=bool(
            not target_reached or early.get('stopped_early')),
        exam_accuracy=t1_exam_eval['accuracy'],
        exam_false_accept=t1_exam_eval['false_accept'],
        dev_accuracy=t1_dev_eval['accuracy'],
        train_accuracy=t1_train_eval['accuracy'],
        rule_accuracy=t1_exam_eval['rule_accuracy'],
    )


def report(folder, data):
    lines = [
        f"# {VERSION} — {data.get('status')}", '',
        'Production promotion — none.',
        'NEXUS-147B-2: T1 internet evidence adjudication (series-12 gateway/'
        'source patterns) + T2 aggregate_total native extension and learned '
        'intent grounding; both trained with dev-only early stop.',
        f"capability_result — `{data.get('capability_result', 'UNKNOWN')}`",
        f"provenance_status — `{data.get('provenance_status', 'UNKNOWN')}`",
        f"promotion — `{data.get('promotion', 'NONE')}`.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    inv = data.get('inventory') or {}
    if inv:
        lines += ['## Step A inventory', '',
                  f"- Components: `{inv.get('component_count')}`; all present "
                  f"`{inv.get('all_components_present')}`; markers "
                  f"`{inv.get('all_markers_ok')}`; 16 sidecars unchanged "
                  f"`{inv.get('all_checkpoints_unchanged')}`", '']
    gates = data.get('gates') or {}
    if gates:
        lines += ['## Gates', '']
        for key, value in gates.items():
            lines.append(f'- {key}: `{value}`')
        lines.append('')
    internet = data.get('internet') or {}
    if internet:
        lines += ['## T1 internet evidence acquisition', '',
                  f"- Mode: `{internet.get('mode')}`",
                  f"- Live network requests: `{internet.get('requests')}`",
                  f"- Cache dir: `{internet.get('cache_dir')}`",
                  f"- Raw hash verification: `{internet.get('raw_verified')}` "
                  f"(checked `{internet.get('raw_checked')}`)",
                  f"- Provider coverage by term: `{internet.get('provider_coverage')}`",
                  '']
        lines += ['| Term | Split | Valid providers | Provider errors |',
                  '|---|---|---:|---|']
        for row in internet.get('term_rows') or []:
            lines.append(
                f"| `{row.get('term')}` | `{row.get('split')}` | "
                f"`{row.get('valid_providers')}` | "
                f"`{row.get('errors')}` |")
        lines.append('')
    t1 = data.get('t1') or {}
    if t1:
        lines += ['## T1 evidence adjudicator (new parameters)', '',
                  f"- Parameters: `{t1.get('parameters')}`",
                  f"- Training: `{json.dumps(t1.get('training'), ensure_ascii=True, sort_keys=True)}`",
                  f"- Early stop: `{json.dumps(t1.get('early_stop'), ensure_ascii=True, sort_keys=True)}`",
                  f"- Dev eval: `{json.dumps(t1.get('dev_eval'), ensure_ascii=True, sort_keys=True)}`",
                  f"- Exam eval: `{json.dumps(t1.get('exam_eval'), ensure_ascii=True, sort_keys=True)}`",
                  f"- Rule comparator exam accuracy: `{t1.get('rule_accuracy')}`",
                  '']
    t2 = data.get('t2') or {}
    if t2:
        lines += ['## T2 aggregate_total intent grounding (new parameters)', '',
                  f"- Parameters: `{t2.get('parameters')}`",
                  f"- Training: `{json.dumps(t2.get('training'), ensure_ascii=True, sort_keys=True)}`",
                  f"- Early stop: `{json.dumps(t2.get('early_stop'), ensure_ascii=True, sort_keys=True)}`",
                  f"- Dev eval: `{json.dumps(t2.get('dev_eval'), ensure_ascii=True, sort_keys=True)}`",
                  f"- Exam metrics: `{json.dumps(t2.get('exam_metrics'), ensure_ascii=True, sort_keys=True)}`",
                  f"- Native aggregate selfcheck: `{t2.get('aggregate_selfcheck')}`",
                  '']
    attr = data.get('attribution') or {}
    if attr:
        lines += ['## Attribution audit', '']
        for key, value in attr.items():
            lines.append(f'- **{key}**: {value}')
        lines.append('')
    lines += [
        '## Scope and limits', '',
        '- T1 uses real allowlisted public internet provider responses as base evidence packs, but the VERIFIED/UNVERIFIED/INVALID labels come from a transparent synthetic trust simulation (series-12-style); this is an evidence-adjudication competence diagnostic, not proof of web truth or general web comprehension.',
        '- T1 exam uses saved evidence features from disjoint terms and no network; live vs snapshot provenance is recorded; snapshot origin is unverified.',
        '- T2 adds a new versioned native `aggregate_total` operation extension; historical grammar/VM/core files are read-only. QueryIntentNet maps held-out phrasings offline; owner extraction is an explicit bounded interface schema; no phrase-to-answer lookup.',
        '- Early stop monitors dev accuracy only (target 100%, patience 2) and restores the best dev checkpoint; exam labels are never consulted.',
        '- No external LLM; internet is used only in the explicit acquisition phase as public evidence source; no hardcoded answers; promotion NONE; human semantic audit pending.', '']
    with (folder / 'REPORT.md').open('x', encoding='utf-8') as stream:
        stream.write('\n'.join(lines) + '\n')


def archive(folder):
    with ZipFile(folder / 'results.zip', 'x', ZIP_DEFLATED,
                 compresslevel=5) as bundle:
        for path in sorted(folder.rglob('*')):
            if path.is_file() and path.suffix != '.zip':
                bundle.write(
                    path, 'run/' + path.relative_to(folder).as_posix(),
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
    parser.add_argument('--live', action='store_true',
                        help='explicitly allow public internet acquisition')
    parser.add_argument('--snapshot-dir', type=Path)
    parser.add_argument('--t1-steps', type=int, default=600)
    parser.add_argument('--t2-steps', type=int, default=400)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-147B-2/runs')
    if args.live == bool(args.snapshot_dir):
        parser.error('choose exactly one of --live or --snapshot-dir')
    args.fit_dir = args.fit_dir.resolve()
    if args.snapshot_dir is not None:
        args.snapshot_dir = args.snapshot_dir.resolve()
    from study091r4 import setup
    out.mkdir(parents=True, exist_ok=False)
    emit = _runner.log(out, True)
    write = _runner.write
    sha = _runner.sha
    result = dict(
        version=VERSION, status='FAIL', capability_result='UNKNOWN',
        provenance_status='UNKNOWN', promotion='NONE',
        command=[sys.executable, *sys.argv])
    started = time.monotonic()
    try:
        write(out / 'manifest.json', dict(
            version=VERSION, fit_dir=str(args.fit_dir),
            source={p.name: sha(p) for p in HERE.iterdir()
                    if p.suffix in ('.py', '.md')}))
        inventory = build_inventory147a(ROOT, args.fit_dir)
        write(out / 'inventory.json', inventory)
        with (out / 'INVENTORY_STEP_A.md').open('x', encoding='utf-8') as stream:
            stream.write(inventory_markdown(inventory))
        emit('STEP_A', components=inventory.get('component_count'),
             all_components_present=inventory.get('all_components_present'),
             all_markers_ok=inventory.get('all_markers_ok'),
             all_checkpoints_unchanged=inventory.get(
                 'all_checkpoints_unchanged'))

        # T1 internet evidence acquisition (only network phase).
        all_terms = (list(t1_147b2.TRAIN_TERMS)
                     + list(t1_147b2.DEV_TERMS)
                     + list(t1_147b2.EXAM_TERMS))
        cache_dir = out / 'internet-cache'
        acquisition = gateway147b2.acquire_terms(
            all_terms, cache_dir, live=args.live,
            snapshot_dir=args.snapshot_dir)
        write(out / 'internet-evidence.json', dict(
            mode=acquisition['mode'], cache_dir=acquisition['cache_dir'],
            requests=acquisition['requests'], records=acquisition['records']))
        raw_verify = _verify_raw_evidence(acquisition)
        term_rows = []
        valid_provider_sets = set()
        coverage_ok = True
        split_map = {}
        for term in t1_147b2.TRAIN_TERMS:
            split_map[term] = 'train'
        for term in t1_147b2.DEV_TERMS:
            split_map[term] = 'dev'
        for term in t1_147b2.EXAM_TERMS:
            split_map[term] = 'exam'
        for term in all_terms:
            providers = acquisition['records'][term]
            valid = [p for p, row in providers.items() if row.get('ok')]
            errors = {p: row.get('error') for p, row in providers.items()
                      if not row.get('ok') and row.get('error')}
            valid_provider_sets.update(valid)
            if len(valid) < 2:
                coverage_ok = False
            term_rows.append(dict(
                term=term, split=split_map[term],
                valid_providers=valid, errors=errors))
        internet_summary = dict(
            mode=acquisition['mode'],
            requests=acquisition['requests'],
            cache_dir=acquisition['cache_dir'],
            raw_verified=raw_verify['all_verified'],
            raw_checked=raw_verify['checked'],
            raw_bad=raw_verify['bad'],
            provider_coverage={
                row['term']: len(row['valid_providers'])
                for row in term_rows},
            term_rows=term_rows,
            distinct_valid_providers=sorted(valid_provider_sets),
        )
        emit('INTERNET', mode=acquisition['mode'],
             requests=acquisition['requests'],
             terms=len(term_rows), coverage_ok=coverage_ok,
             raw_verified=raw_verify['all_verified'])

        # Model/core setup for native gates and T2 standard-query retention.
        release, core, base, lexical, family, head = setup(args.device)
        model, info = _runner._load_direct_frozen(core, args.fit_dir)
        selector = _runner.FrontierEvidenceSelector(
            device=args.device, checkpoints=args.checkpoints,
            seed=args.hrl_seed)
        config = selector.config()
        emit('CHECKPOINT', checkpoint=info)
        emit('HRL_CONFIG', **config)
        device = core.rt.d

        # T1 train/dev/exam.
        t1_train_x, t1_train_y, _ = t1_147b2.build_examples(
            acquisition['records'], t1_147b2.TRAIN_TERMS)
        t1_dev_x, t1_dev_y, _ = t1_147b2.build_examples(
            acquisition['records'], t1_147b2.DEV_TERMS)
        t1_exam_x, t1_exam_y, _ = t1_147b2.build_examples(
            acquisition['records'], t1_147b2.EXAM_TERMS)
        t1_checkpoint = out / 'models' / 't1_adjudicator.pt'
        t1_train = t1_147b2.train_model(
            t1_train_x, t1_train_y, t1_dev_x, t1_dev_y, device,
            t1_checkpoint, steps=args.t1_steps)
        t1_train_eval = t1_147b2.evaluate_model(
            t1_train['model'], t1_train_x, t1_train_y, device)
        t1_dev_eval = t1_147b2.evaluate_model(
            t1_train['model'], t1_dev_x, t1_dev_y, device)
        t1_exam_eval = t1_147b2.evaluate_model(
            t1_train['model'], t1_exam_x, t1_exam_y, device)
        t1_summary = dict(
            parameters=t1_train['parameters'],
            training=t1_train['train'],
            dev=t1_train['dev'],
            early_stop=t1_train['early_stop'],
            train_eval=t1_train_eval,
            dev_eval=t1_dev_eval,
            exam_eval=t1_exam_eval,
            rule_accuracy=t1_exam_eval['rule_accuracy'],
            logs=t1_train['logs'],
            checkpoint=t1_train['checkpoint'],
        )
        write(out / 't1-results.json', t1_summary)
        emit('T1', dev_accuracy=t1_dev_eval['accuracy'],
             exam_accuracy=t1_exam_eval['accuracy'],
             early_stop=t1_train['early_stop'])

        # T2 aggregate + learned intent grounding.
        aggregate_selfcheck = native_aggregate147b2.selfcheck()
        early_selfcheck = early_stop147b2.selfcheck()
        t2_train_rows = t2_147b2.build_cases(
            t2_147b2.AGG_FRAMES_TRAIN, t2_147b2.STD_FRAMES_TRAIN,
            t2_147b2.UNKNOWN_TRAIN)
        t2_dev_rows = t2_147b2.build_cases(
            t2_147b2.AGG_FRAMES_DEV, t2_147b2.STD_FRAMES_DEV,
            t2_147b2.UNKNOWN_DEV)
        t2_exam_rows = t2_147b2.build_exam_cases()
        t2_checkpoint = out / 'models' / 't2_query_intent.pt'
        t2_train = t2_147b2.train_model(
            t2_train_rows, t2_dev_rows, device, t2_checkpoint,
            steps=args.t2_steps)
        t2_exam_metrics = dict(
            total=len(t2_exam_rows), label_correct=0, false_aggregate=0,
            per_class={name: dict(total=0, correct=0)
                       for name in t2_147b2.CLASSES},
            native_aggregate_total=0, native_aggregate_correct=0,
            native_standard_total=0, native_standard_correct=0,
            unknown_total=0, unknown_correct=0, cases=[])
        for case in t2_exam_rows:
            expected_label = case['expected_label']
            expected_name = t2_147b2.CLASSES[expected_label]
            prediction = t2_147b2.predict(
                t2_train['model'], case['text'], device)
            predicted_label = prediction['index']
            label_ok = predicted_label == expected_label
            t2_exam_metrics['label_correct'] += int(label_ok)
            bucket = t2_exam_metrics['per_class'][expected_name]
            bucket['total'] += 1
            bucket['correct'] += int(label_ok)
            if predicted_label == 0 and expected_label != 0:
                t2_exam_metrics['false_aggregate'] += 1
            native_ok = None
            if predicted_label == 0:
                owner = prediction.get('owner') or case.get('owner')
                objective = dict(op='aggregate_total', owner=owner)
                execution = native_aggregate147b2.execute_aggregate_total(
                    case.get('world') or [], objective)
                native_ok = bool(
                    execution['executed']
                    and execution.get('answer') == case.get('expected_answer'))
                t2_exam_metrics['native_aggregate_total'] += 1
                t2_exam_metrics['native_aggregate_correct'] += int(native_ok)
            elif predicted_label == 1 and 'world' in case:
                objective, _chosen, _cands = _runner.select_objective(
                    model, None, case['text'], 'frozen')
                evaluation = (
                    _runner._native_evaluate(
                        core, dict(world=case['world']), objective)
                    if objective is not None else
                    dict(executed=False, answer=None, status=None, issue=None))
                native_ok = bool(
                    evaluation['executed']
                    and evaluation.get('answer') == case.get('expected_answer')
                    and objective == case.get('expected_objective'))
                t2_exam_metrics['native_standard_total'] += 1
                t2_exam_metrics['native_standard_correct'] += int(native_ok)
            elif expected_label == 2:
                t2_exam_metrics['unknown_total'] += 1
                t2_exam_metrics['unknown_correct'] += int(predicted_label == 2)
            t2_exam_metrics['cases'].append(dict(
                id=case['id'], predicted=prediction['label'],
                expected_label=expected_name, label_ok=label_ok,
                native_ok=native_ok, probabilities=prediction['probabilities']))
        write(out / 't2-results.json', dict(
            training=t2_train['train'], dev=t2_train['dev'],
            early_stop=t2_train['early_stop'], logs=t2_train['logs'],
            parameters=t2_train['parameters'],
            exam_metrics=t2_exam_metrics,
            aggregate_selfcheck=aggregate_selfcheck,
            early_selfcheck=early_selfcheck,
            checkpoint=t2_train['checkpoint']))
        emit('T2', exam_cases=t2_exam_metrics['total'],
             label_correct=t2_exam_metrics['label_correct'],
             early_stop=t2_train['early_stop'],
             aggregate_selfcheck=aggregate_selfcheck['checks'])

        # Native access/retention and integrity gates.
        access_emit = lambda event, payload: emit(
            'ARCHITECTURAL_GATE', gate_event=event,
            gate_id=payload.get('id'), passed=payload.get('passed'))
        tests = release.run_architecture(
            core, base, lexical, family, access_emit, head)
        write(out / 'native-access.json', dict(tests=tests))
        native_access_pass = bool(
            len(tests) == 11 and all(test.get('passed') for test in tests))
        retained = release.old.retention(core, out)
        retention = {key: list(value) for key, value in retained.items()}
        expected_retention = dict(
            inventory=[48, 48], relation=[32, 32], conversation=[28, 28],
            math=[5, 5], transformations=[43, 43])
        retention_match = retention == expected_retention
        checkpoints = _runner._checkpoints_integrity(args.fit_dir)
        checkpoint_integrity = all(
            item['unchanged'] for item in checkpoints.values())
        checkpoint_unchanged = bool(
            info['integrity'] and sha(Path(info['path'])) == info['sha256'])
        historical_unchanged = bool(core.unchanged())
        hrl_frontier_frozen = bool(
            config.get('frozen') is True
            and config.get('new_parameters') == 0
            and config.get('weight_updates') == 0)

        t1_classes = t1_exam_eval['per_class']
        t1_gate = dict(
            t1_provider_coverage=bool(
                coverage_ok and len(valid_provider_sets) >= 2),
            t1_raw_evidence_verified=bool(raw_verify['all_verified']),
            t1_live_acquisition=(acquisition['mode'] == 'live_https'),
            t1_dev_target_reached=bool(
                t1_dev_eval['accuracy'] >= 1.0 - 1e-12),
            t1_early_stop_respected=bool(
                t1_dev_eval['accuracy'] < 1.0 - 1e-12
                or t1_train['early_stop'].get('stopped_early')),
            t1_exam_accuracy=bool(t1_exam_eval['accuracy'] >= 0.98),
            t1_exam_zero_false_accept=bool(
                t1_exam_eval['false_accept'] == 0),
            t1_parameters_bounded=bool(t1_train['parameters'] <= 100000),
        )
        class_acc = {
            name: t2_exam_metrics['per_class'][name]['correct']
            / max(1, t2_exam_metrics['per_class'][name]['total'])
            for name in t2_147b2.CLASSES}
        t2_gate = dict(
            t2_aggregate_selfcheck=bool(all(
                aggregate_selfcheck['checks'].values())),
            t2_early_stop_selfcheck=bool(
                early_selfcheck['stopped_at_expected_step']
                and early_selfcheck['stopped_early']),
            t2_early_stop_respected=bool(
                t2_train['dev']['accuracy'] < 1.0 - 1e-12
                or t2_train['early_stop'].get('stopped_early')),
            t2_aggregate_recall=bool(
                class_acc['aggregate_total'] >= 0.90),
            t2_standard_accuracy=bool(
                class_acc['standard_query'] >= 0.90),
            t2_unknown_accuracy=bool(
                class_acc['unknown_request'] >= 0.90),
            t2_no_false_aggregate=bool(
                t2_exam_metrics['false_aggregate'] == 0),
            t2_native_aggregate_correct=bool(
                t2_exam_metrics['native_aggregate_total'] > 0
                and t2_exam_metrics['native_aggregate_correct']
                == t2_exam_metrics['native_aggregate_total']),
            t2_native_standard_correct=bool(
                t2_exam_metrics['native_standard_total'] > 0
                and t2_exam_metrics['native_standard_correct']
                == t2_exam_metrics['native_standard_total']),
            t2_parameters_bounded=bool(t2_train['parameters'] <= 100000),
        )
        gates = dict(
            all_components_present=inventory.get('all_components_present'),
            all_interface_markers=inventory.get('all_markers_ok'),
            checkpoint_integrity=bool(
                checkpoint_integrity and checkpoint_unchanged),
            historical_core_unchanged=historical_unchanged,
            native_access_regressions=native_access_pass,
            native_retention=retention_match,
            hrl_frontier_frozen=hrl_frontier_frozen,
            **t1_gate,
            **t2_gate,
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
        attribution = dict(
            t1_gateway=(
                'NEXUS-012-style allowlisted HTTPS boundary: fixed host/path '
                'templates, public-IP pinning, TLS verification, no redirects/'
                'proxy/cookies/credentials/compression, bounded body/time; '
                'raw bytes + sha256 + metadata saved; live vs snapshot distinct'),
            t1_evidence=(
                'real public provider responses (Wikipedia, Wiktionary, '
                'Wikidata, Datamuse) as base packs; labels VERIFIED/UNVERIFIED/'
                'INVALID from transparent synthetic trust simulation; not web '
                'truth, no general web comprehension claim'),
            t1_early_stop=(
                'dev-only accuracy target 1.0 patience 2; restores best dev '
                'checkpoint; never reads exam labels'),
            t2_native_extension=(
                'new versioned aggregate_total evaluator added in B2; '
                'historical grammar/VM/core files read-only'),
            t2_intent=(
                'small QueryIntentNet over hashed token/character n-gram '
                'features trained on bounded templates; owner extraction is an '
                'explicit schema; no phrase-to-answer lookup'),
            t2_early_stop=(
                'dev-only accuracy target 1.0 patience 2; restores best dev '
                'checkpoint; utility selfcheck included'),
            no_external_llm=True,
            training_updates='bounded optimizer steps on new small modules only',
            promotion='NONE',
        )
        result.update(
            status='DIAGNOSTIC' if all_pass else 'PARTIAL_OR_FAILED',
            capability_result='PASS' if all_pass else 'PARTIAL',
            provenance_status='VERIFIED' if provenance_ok else 'UNKNOWN',
            inventory=dict(
                component_count=inventory.get('component_count'),
                all_components_present=inventory.get('all_components_present'),
                all_markers_ok=inventory.get('all_markers_ok'),
                all_checkpoints_unchanged=inventory.get(
                    'all_checkpoints_unchanged')),
            checkpoint=info,
            checkpoint_unchanged=checkpoint_unchanged,
            historical_unchanged=historical_unchanged,
            hrl_config=config,
            internet=internet_summary,
            t1=t1_summary,
            t2=dict(
                parameters=t2_train['parameters'],
                training=t2_train['train'], dev=t2_train['dev'],
                early_stop=t2_train['early_stop'],
                early_selfcheck=early_selfcheck,
                aggregate_selfcheck=aggregate_selfcheck,
                exam_metrics=t2_exam_metrics,
                checkpoint=t2_train['checkpoint']),
            attribution=attribution,
            native_access_total=len(tests),
            native_access_passed=sum(1 for test in tests
                                     if test.get('passed')),
            native_access_failed=[test.get('id') for test in tests
                                  if not test.get('passed')],
            retention=retention,
            retention_match=retention_match,
            gates=gates,
            note=('NEXUS-147B-2 T1 internet evidence adjudication + T2 '
                  'aggregate_total/intent grounding; small new models trained '
                  'with dev early stop; no external LLM; promotion NONE.'))
        emit('EVALUATED', gates=gates,
             capability_result=result['capability_result'],
             provenance_status=result['provenance_status'])
    except Exception:
        result.update(status='FAIL', capability_result='FAIL',
                      provenance_status='UNKNOWN',
                      error=traceback.format_exc())
        emit('ERROR', detail=result['error'])
    result['seconds'] = time.monotonic() - started
    write(out / 'summary.json', result)
    report(out, result)
    emit('DONE', status=result['status'], folder=str(out))
    archive(out)
    return int('error' in result)


if __name__ == '__main__':
    raise SystemExit(main())
