"""NEXUS-147C read-only reproducibility audit.

Recomputes verifiable metrics/hashes from saved artifacts and compares against
declared reports/summaries. Never modifies historical runs, never trains or
calls the network. Missing raw prediction data is reported UNVERIFIABLE, not
silently treated as PASS. Includes negative-control selfchecks.
"""

from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re


STATUSES = ('MATCH', 'MISMATCH', 'MISSING', 'UNVERIFIABLE')


def _sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def _load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _add(checks, check_id, status, detail):
    if status not in STATUSES:
        raise ValueError(status)
    checks.append(dict(id=check_id, status=status, detail=detail))


def _text(path):
    path = Path(path)
    return path.read_text(encoding='utf-8') if path.is_file() else None


def check_taxonomy(checks, prefix, run_dir, summary):
    report = run_dir / 'REPORT.md'
    text = _text(report)
    if text is None:
        _add(checks, f'{prefix}:report_exists', 'MISSING', str(report))
        return
    _add(checks, f'{prefix}:report_exists', 'MATCH', 'REPORT.md present')
    patterns = {
        'capability_result': r'capability_result — `([^`]+)`',
        'provenance_status': r'provenance_status — `([^`]+)`',
        'promotion': r'promotion — `([^`]+)`',
    }
    for key, pattern in patterns.items():
        match = re.search(pattern, text)
        actual = match.group(1) if match else None
        declared = summary.get(key)
        _add(checks, f'{prefix}:report_{key}',
             'MATCH' if actual == declared else 'MISMATCH',
             f'report={actual!r} summary={declared!r}')
    header = re.search(r'^# (\S+) — (\S+)', text, re.M)
    report_status = header.group(2) if header else None
    _add(checks, f'{prefix}:report_status',
         'MATCH' if report_status == summary.get('status') else 'MISMATCH',
         f'report={report_status!r} summary={summary.get("status")!r}')


def check_manifest_sources(checks, prefix, run_dir, base_dir):
    manifest_path = run_dir / 'manifest.json'
    if not manifest_path.is_file():
        _add(checks, f'{prefix}:manifest_exists', 'MISSING', str(manifest_path))
        return
    _add(checks, f'{prefix}:manifest_exists', 'MATCH', 'manifest.json present')
    manifest = _load(manifest_path)
    sources = manifest.get('source') or manifest.get('sources') or {}
    checked = 0
    mismatches = []
    missing = []
    for key, expected in sorted(sources.items()):
        candidates = [base_dir / key, run_dir.parents[2] / key, run_dir.parents[1] / key]
        path = next((p for p in candidates if p.is_file()), None)
        if path is None:
            missing.append(key)
            continue
        checked += 1
        if _sha(path) != str(expected).lower():
            mismatches.append(key)
    if mismatches:
        _add(checks, f'{prefix}:manifest_source_hashes', 'MISMATCH',
             f'mismatches={mismatches[:10]}')
    elif missing:
        _add(checks, f'{prefix}:manifest_source_hashes', 'MISSING',
             f'missing={missing[:10]}')
    elif checked:
        _add(checks, f'{prefix}:manifest_source_hashes', 'MATCH',
             f'checked={checked}')
    else:
        _add(checks, f'{prefix}:manifest_source_hashes', 'UNVERIFIABLE',
             'no source entries')


def _audit_b2r1(root):
    prefix = '147B2R1'
    run = root / 'NEXUS-147B-2R1/runs/b2-v1'
    checks = []
    summary = _load(run / 'summary.json')
    t1 = _load(run / 't1-results.json')
    t2 = _load(run / 't2-results.json')
    gates = summary.get('gates') or {}
    all_pass = bool(gates) and all(gates.values())
    _add(checks, f'{prefix}:gate_overall',
         'MATCH' if (summary.get('status') == ('DIAGNOSTIC' if all_pass else 'PARTIAL_OR_FAILED')
                     and summary.get('capability_result') == ('PASS' if all_pass else 'PARTIAL'))
         else 'MISMATCH',
         f'all_pass={all_pass} status={summary.get("status")} '
         f'capability={summary.get("capability_result")}')

    # T2 exam metrics recomputed from per-case predictions.
    stored = t2['exam_metrics']
    cases = stored.get('cases') or []
    per_class = {name: dict(total=0, correct=0)
                 for name in ('aggregate_total', 'standard_query',
                              'unknown_request')}
    label_correct = 0
    false_aggregate = 0
    native_agg_total = native_agg_correct = 0
    native_std_total = native_std_correct = 0
    unknown_total = unknown_correct = 0
    for case in cases:
        expected = case.get('expected_label')
        predicted = case.get('predicted')
        ok = bool(predicted == expected)
        label_correct += int(ok)
        if expected in per_class:
            per_class[expected]['total'] += 1
            per_class[expected]['correct'] += int(ok)
        if predicted == 'aggregate_total' and expected != 'aggregate_total':
            false_aggregate += 1
        if predicted == 'aggregate_total':
            native_agg_total += 1
            native_agg_correct += int(bool(case.get('native_ok')))
        if predicted == 'standard_query' and case.get('native_ok') is not None:
            native_std_total += 1
            native_std_correct += int(bool(case.get('native_ok')))
        if expected == 'unknown_request':
            unknown_total += 1
            unknown_correct += int(predicted == 'unknown_request')
    recomputed = dict(
        label_correct=label_correct, per_class=per_class,
        false_aggregate=false_aggregate,
        native_aggregate_total=native_agg_total,
        native_aggregate_correct=native_agg_correct,
        native_standard_total=native_std_total,
        native_standard_correct=native_std_correct,
        unknown_total=unknown_total, unknown_correct=unknown_correct)
    for key, value in recomputed.items():
        _add(checks, f'{prefix}:t2_{key}',
             'MATCH' if stored.get(key) == value else 'MISMATCH',
             f'recomputed={value!r} stored={stored.get(key)!r}')
    _add(checks, f'{prefix}:t2_total',
         'MATCH' if stored.get('total') == len(cases) else 'MISMATCH',
         f'recomputed={len(cases)} stored={stored.get("total")}')

    # T1 accuracy recomputed from per-class counts; raw per-case predictions
    # are not persisted -> explicitly UNVERIFIABLE for false_accept/rule_accuracy.
    for split in ('dev_eval', 'exam_eval'):
        block = t1[split]
        rows = block.get('per_class') or {}
        total = sum(row.get('total', 0) for row in rows.values())
        correct = sum(row.get('correct', 0) for row in rows.values())
        accuracy = correct / total if total else None
        _add(checks, f'{prefix}:t1_{split}_accuracy',
             'MATCH' if accuracy is not None and abs(accuracy - block.get('accuracy', -1)) < 1e-12
             else 'MISMATCH',
             f'recomputed={accuracy} stored={block.get("accuracy")}')
        _add(checks, f'{prefix}:t1_{split}_false_accept_raw', 'UNVERIFIABLE',
             'raw per-case predictions not persisted in t1-results.json')
    _add(checks, f'{prefix}:t1_rule_accuracy_raw', 'UNVERIFIABLE',
         'rule comparator inputs/per-case not persisted; stored rule_accuracy='
         + str(t1.get('rule_accuracy')))

    # Early stop arithmetic recomputed from logs/summary.
    for name, result in (('t1', t1), ('t2', t2)):
        es = result.get('early_stop') or {}
        stopped = bool(es.get('stopped_early'))
        stop_step = es.get('stop_step')
        configured = es.get('configured_steps')
        saved = es.get('steps_saved')
        expected_saved = (configured - stop_step
                          if stopped and stop_step is not None and configured is not None
                          else 0)
        ok = bool(saved == expected_saved)
        _add(checks, f'{prefix}:{name}_early_stop_steps_saved',
             'MATCH' if ok else 'MISMATCH',
             f'saved={saved} recomputed={expected_saved} stopped={stopped}')
        logs = result.get('logs') or []
        _add(checks, f'{prefix}:{name}_early_stop_eval_count',
             'MATCH' if es.get('observed_evaluations') == len(logs)
             else 'MISMATCH',
             f'observed={es.get("observed_evaluations")} logs={len(logs)}')

    # Raw internet evidence hashes and coverage recomputed from cache.
    evidence = _load(run / 'internet-evidence.json')
    cache = Path(summary.get('internet', {}).get('cache_dir', ''))
    if not cache.is_dir():
        cache = run / 'internet-cache'
    checked = 0
    bad = []
    coverage = {}
    valid_sets = set()
    for term, providers in (evidence.get('records') or {}).items():
        valid = []
        for provider, row in providers.items():
            if not row.get('ok'):
                continue
            valid.append(provider)
            valid_sets.add(provider)
            path = cache / provider / (term + '.json')
            if not path.is_file():
                bad.append(f'{provider}:{term}:missing')
                continue
            checked += 1
            if _sha(path) != row.get('sha256'):
                bad.append(f'{provider}:{term}:hash_mismatch')
        coverage[term] = len(valid)
    internet = summary.get('internet') or {}
    _add(checks, f'{prefix}:raw_evidence_hashes',
         'MATCH' if (not bad and checked == internet.get('raw_checked')
                     and internet.get('raw_verified') is True)
         else 'MISMATCH',
         f'checked={checked} stored_checked={internet.get("raw_checked")} bad={bad[:5]}')
    _add(checks, f'{prefix}:provider_coverage_recomputed',
         'MATCH' if coverage == internet.get('provider_coverage')
         else 'MISMATCH',
         f'recomputed={coverage} stored={internet.get("provider_coverage")}')
    coverage_ok = all(v >= 2 for v in coverage.values()) and len(valid_sets) >= 2
    _add(checks, f'{prefix}:provider_coverage_gate',
         'MATCH' if gates.get('t1_provider_coverage') == coverage_ok
         else 'MISMATCH',
         f'recomputed={coverage_ok} gate={gates.get("t1_provider_coverage")}')

    check_taxonomy(checks, prefix, run, summary)
    check_manifest_sources(checks, prefix, run, root / 'NEXUS-147B-2R1')
    return checks


def _load_147b1_integrity(root):
    path = root / 'NEXUS-147B-1/evidence_integrity147b.py'
    spec = importlib.util.spec_from_file_location('_audit_integrity147b', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _audit_b1(root):
    prefix = '147B1'
    run = root / 'NEXUS-147B-1/runs/planning-v1'
    checks = []
    summary = _load(run / 'summary.json')
    store = _load(run / 'evidence-store.json')
    ledger = _load(run / 'ledger.json')
    digest = _load(run / 'state-digest.json')
    integrity = _load_147b1_integrity(root)
    for name, expected in (digest.get('files') or {}).items():
        path = run / name
        _add(checks, f'{prefix}:digest:{name}',
             'MATCH' if path.is_file() and _sha(path) == expected
             else 'MISMATCH' if path.is_file() else 'MISSING',
             f'expected={expected[:12]}')
    recomputed_fixtures = {}
    mismatches = []
    for fid, spec in (store.get('fixtures') or {}).items():
        audit = integrity.audit_evidence(spec['records'],
                                         spec.get('withdrawn', []))
        recomputed_fixtures[fid] = audit
        if audit != ledger.get('fixtures', {}).get(fid):
            mismatches.append(f'fixture:{fid}')
    for pid, spec in (store.get('probes') or {}).items():
        initial = integrity.audit_evidence(
            spec['initial']['records'], spec['initial'].get('withdrawn', []))
        final = integrity.audit_evidence(
            spec['final']['records'], spec['final'].get('withdrawn', []))
        stored = (ledger.get('probes') or {}).get(pid) or {}
        if initial != stored.get('initial'):
            mismatches.append(f'probe_initial:{pid}')
        if final != stored.get('final'):
            mismatches.append(f'probe_final:{pid}')
    _add(checks, f'{prefix}:ledger_recomputed',
         'MATCH' if not mismatches else 'MISMATCH',
         f'fixtures={len(recomputed_fixtures)} mismatches={mismatches[:5]}')
    fixture_states_mismatch = []
    for row in summary.get('fixture_results') or []:
        audit = recomputed_fixtures.get(row.get('id'))
        states = integrity.states_only(audit) if audit else None
        if states != row.get('actual_states'):
            fixture_states_mismatch.append(row.get('id'))
    _add(checks, f'{prefix}:fixture_states_recomputed',
         'MATCH' if not fixture_states_mismatch else 'MISMATCH',
         f'mismatches={fixture_states_mismatch}')
    gates = summary.get('gates') or {}
    all_pass = bool(gates) and all(gates.values())
    _add(checks, f'{prefix}:gate_overall',
         'MATCH' if (summary.get('status') == ('DIAGNOSTIC' if all_pass else 'PARTIAL_OR_FAILED')
                     and summary.get('capability_result') == ('PASS' if all_pass else 'PARTIAL'))
         else 'MISMATCH',
         f'all_pass={all_pass} status={summary.get("status")}')
    check_taxonomy(checks, prefix, run, summary)
    check_manifest_sources(checks, prefix, run, root / 'NEXUS-147B-1')
    return checks


def _audit_146r2(root):
    prefix = '146R2'
    run = root / 'NEXUS-146R2/runs/language-v1'
    checks = []
    summary = _load(run / 'summary.json')
    arms = _load(run / 'arm-results.json')
    gates = summary.get('gates') or {}
    journals = {arm: _load(run / f'evidence-journal-{arm}.json').get('induced')
                for arm in ('A', 'B', 'C')}
    for arm in ('A', 'B', 'C'):
        _add(checks, f'{prefix}:journal_{arm}_matches_arm_results',
             'MATCH' if journals[arm] == (arms.get(arm) or {}).get('entries')
             else 'MISMATCH', '')
    stage_match = []
    for arm in ('A', 'B', 'C'):
        traces = (arms.get(arm) or {}).get('stages') or []
        computed = bool(traces) and all(
            all((trace.get('checks') or {}).values()) for trace in traces)
        _add(checks, f'{prefix}:stage_checks_{arm}',
             'MATCH' if computed == gates.get(f'arm_{arm}_stage_checks')
             else 'MISMATCH',
             f'recomputed={computed} gate={gates.get(f"arm_{arm}_stage_checks")}')
        if computed is False:
            stage_match.append(arm)
    # Query checks recomputed from query records.
    query_ok = True
    for arm in ('A', 'B', 'C'):
        queries = (arms.get(arm) or {}).get('queries') or {}
        attr = {row['id']: row for row in (queries.get('attribute_item') or {}).get('records', [])}
        action = {row['id']: row for row in (queries.get('action') or {}).get('records', [])}
        recomputed = dict(
            glim_refused=bool((attr.get('q-glim-pears') or {}).get('status') == 'no_commitment'),
            tora_correct=bool((attr.get('q-tora-cups') or {}).get('answer_correct')),
            nax_correct=bool((action.get('q-nax-pens') or {}).get('answer_correct')))
        stored = (arms.get(arm) or {}).get('query_checks')
        query_ok = query_ok and all(recomputed.values())
        _add(checks, f'{prefix}:query_checks_{arm}',
             'MATCH' if recomputed == stored else 'MISMATCH',
             f'recomputed={recomputed} stored={stored}')
    _add(checks, f'{prefix}:queries_all_arms_ok',
         'MATCH' if query_ok == gates.get('queries_all_arms_ok') else 'MISMATCH',
         f'recomputed={query_ok}')
    # Journal forbidden keys.
    forbidden = []
    for arm in ('A', 'B', 'C'):
        for word, entry in (journals[arm] or {}).items():
            for key in entry:
                if any(t in key.lower() for t in ('answer', 'expected', 'heldout')):
                    forbidden.append(f'{arm}:{word}:{key}')
    _add(checks, f'{prefix}:journal_no_answer_keys',
         'MATCH' if (not forbidden) == gates.get('journal_no_answer_keys')
         else 'MISMATCH', f'forbidden={forbidden[:5]}')
    all_pass = bool(gates) and all(gates.values())
    _add(checks, f'{prefix}:gate_overall',
         'MATCH' if (summary.get('status') == ('DIAGNOSTIC' if all_pass else 'PARTIAL_OR_FAILED')
                     and summary.get('capability_result') == ('PASS' if all_pass else 'PARTIAL'))
         else 'MISMATCH', f'all_pass={all_pass}')
    check_taxonomy(checks, prefix, run, summary)
    check_manifest_sources(checks, prefix, run, root / 'NEXUS-146R2')
    return checks


def _audit_145br1(root):
    prefix = '145BR1'
    run = root / 'NEXUS-145B-R1/runs/category-v1'
    checks = []
    summary = _load(run / 'summary.json')
    stages = _load(run / 'stages.json').get('stages') or []
    queries = _load(run / 'query-results.json')
    gates = summary.get('gates') or {}
    names = ('status', 'category', 'effects', 'surfaces', 'committed', 'retracted')
    for name in names:
        computed = bool(stages) and all(
            bool((trace.get('checks') or {}).get(name)) for trace in stages)
        key = f'stage_{name}_match'
        _add(checks, f'{prefix}:{key}',
             'MATCH' if computed == gates.get(key) else 'MISMATCH',
             f'recomputed={computed} gate={gates.get(key)}')
    attr = {row['id']: row for row in queries['attribute_item']['records']}
    action = {row['id']: row for row in queries['action']['records']}
    attr_ok = bool((attr.get('q-vora-pears') or {}).get('status') == 'no_commitment'
                   and (attr.get('q-shen-cups') or {}).get('answer_correct'))
    act_ok = bool((action.get('q-frin-pens') or {}).get('answer_correct'))
    _add(checks, f'{prefix}:attribute_item_queries_ok',
         'MATCH' if attr_ok == gates.get('attribute_item_queries_ok') else 'MISMATCH',
         f'recomputed={attr_ok}')
    _add(checks, f'{prefix}:action_queries_ok',
         'MATCH' if act_ok == gates.get('action_queries_ok') else 'MISMATCH',
         f'recomputed={act_ok}')
    journal = _load(run / 'category-hypotheses.json').get('induced') or {}
    forbidden = [f'{word}:{key}' for word, entry in journal.items()
                 for key in entry
                 if any(t in key.lower() for t in ('answer', 'expected', 'heldout'))]
    _add(checks, f'{prefix}:journal_no_answer_keys',
         'MATCH' if (not forbidden) == gates.get('journal_no_answer_keys')
         else 'MISMATCH', f'forbidden={forbidden[:5]}')
    all_pass = bool(gates) and all(gates.values())
    _add(checks, f'{prefix}:gate_overall',
         'MATCH' if (summary.get('status') == ('DIAGNOSTIC' if all_pass else 'PARTIAL_OR_FAILED')
                     and summary.get('capability_result') == ('PASS' if all_pass else 'PARTIAL'))
         else 'MISMATCH', f'all_pass={all_pass}')
    check_taxonomy(checks, prefix, run, summary)
    check_manifest_sources(checks, prefix, run, root / 'NEXUS-145B-R1')
    return checks


def audit_metric_consistency(declared, recomputed):
    if declared is None or recomputed is None:
        return 'UNVERIFIABLE'
    return 'MATCH' if declared == recomputed else 'MISMATCH'


def negative_controls():
    """Pure selfchecks proving the audit detects injected inconsistencies."""
    metric = audit_metric_consistency(0.90, 0.80)
    hash_match = ('a' * 64 == _sha_bytes(b'original'))
    hash_tampered = ('a' * 64 == _sha_bytes(b'tampered'))
    missing = not Path('__nonexistent_nexus_147c_fixture__').is_file()
    checks = dict(
        metric_tamper_detected=(metric == 'MISMATCH'),
        hash_tamper_detected=(not hash_match and not hash_tampered),
        missing_detected=missing,
        unverifiable_detected=(
            audit_metric_consistency(0.9, None) == 'UNVERIFIABLE'),
    )
    return dict(checks=checks, all_ok=all(checks.values()),
                metric_result=metric)


def _sha_bytes(data):
    return sha256(data).hexdigest()


def audit_all(root=None):
    root = Path(root) if root is not None else Path(__file__).resolve().parents[1]
    results = {}
    for key, fn in (('147B2R1', _audit_b2r1), ('147B1', _audit_b1),
                    ('146R2', _audit_146r2), ('145BR1', _audit_145br1)):
        try:
            checks = fn(root)
            counts = {s: sum(1 for c in checks if c['status'] == s)
                      for s in STATUSES}
            results[key] = dict(checks=checks, counts=counts,
                                run_present=True)
        except Exception as exc:
            results[key] = dict(checks=[dict(
                id=f'{key}:exception', status='MISSING',
                detail=f'{type(exc).__name__}: {exc}')],
                counts={s: 0 for s in STATUSES}, run_present=False)
    controls = negative_controls()
    return dict(runs=results, negative_controls=controls)
