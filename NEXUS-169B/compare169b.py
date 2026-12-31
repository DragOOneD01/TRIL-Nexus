"""NEXUS-169B read-only matched comparison helpers.

Loads frozen 164B/166B historical Transformer result rows and the historical
native real-language 167R2 result rows on the identical salt=NEXUS-158A
ASDiv/MAWPS split; verifies per-row replay against stored aggregates; builds
per-split metrics and paired comparisons. Does not read raw question text
(only question_sha256 keys, statuses, exact-match flags and aggregate metrics)
and performs no Transformer inference/training. `promotion=NONE`.
"""

import json
from pathlib import Path


SPLITS = ('dev', 'sealed', 'svamp', 'exposed50')
SPLIT_FILES = {
    'dev': 'dev-extraction-eval.json',
    'sealed': 'sealed-extraction-eval.json',
    'svamp': 'svamp-results.json',
    'exposed50': 'exposed50-results.json',
}
SUMMARY_EXTRACTION_KEY = {
    'dev': 'dev_extraction',
    'sealed': 'sealed_extraction',
    'svamp': 'svamp_extraction',
    'exposed50': 'exposed50_extraction',
}
SUMMARY_END2END_KEY = {
    'dev': 'dev_end2end',
    'sealed': 'sealed_end2end',
    'svamp': 'svamp_end2end',
    'exposed50': 'exposed50_end2end',
}
EXPECTED_SPLIT_SIZES = {
    'dev': 233,
    'sealed': 271,
    'svamp': 1000,
    'exposed50': 50,
}


def _read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def row_key(row):
    key = row.get('question_sha256')
    return str(key if key is not None else row.get('id'))


def load_split(run_dir, split):
    path = Path(run_dir) / SPLIT_FILES[split]
    payload = _read(path)
    rows = payload.get('rows') or []
    keyed = {}
    duplicate_keys = 0
    for row in rows:
        key = row_key(row)
        if key in keyed:
            duplicate_keys += 1
        keyed[key] = row
    return dict(path=str(path), split=split, payload=payload, rows=rows,
                keyed=keyed, total=len(rows),
                unique_keys=len(keyed),
                duplicate_keys=duplicate_keys)


def replay_split(loaded):
    rows = loaded['rows']
    payload = loaded['payload']
    extraction = payload.get('extraction') or {}
    end2end = payload.get('end2end') or {}
    total = len(rows)
    computed_extraction = dict(
        total=total,
        schema_valid=sum(1 for row in rows
                         if row.get('extraction_schema_ok')),
        extraction_exact=sum(1 for row in rows
                             if row.get('extraction_exact')),
        roles_exact=sum(1 for row in rows if row.get('roles_exact')),
        relations_exact=sum(1 for row in rows
                            if row.get('relations_exact')),
        goal_exact=sum(1 for row in rows if row.get('goal_exact')))
    correct = sum(1 for row in rows if row.get('exact_match') is True)
    abstained = sum(1 for row in rows
                    if row.get('status') == 'abstained')
    answered_rows = [row for row in rows
                     if row.get('status') != 'abstained']
    wrong = sum(1 for row in answered_rows
                if row.get('exact_match') is not True)
    computed_end2end = dict(
        total=total, correct=correct, wrong=wrong,
        active_abstentions=abstained,
        answered=len(answered_rows),
        exact_accuracy=(correct / total) if total else 0.0,
        answered_accuracy=((correct / len(answered_rows))
                           if answered_rows else None))
    checks = dict(
        total=bool(total == EXPECTED_SPLIT_SIZES.get(
            loaded.get('split'), total)),
        unique_keys=bool(loaded['duplicate_keys'] == 0
                         and loaded['unique_keys'] == total),
        extraction_total=bool(
            extraction.get('total') == total == computed_extraction['total']),
        extraction_schema_valid=bool(
            extraction.get('schema_valid')
            == computed_extraction['schema_valid']),
        extraction_exact=bool(
            extraction.get('extraction_exact')
            == computed_extraction['extraction_exact']),
        extraction_roles_exact=bool(
            extraction.get('roles_exact')
            == computed_extraction['roles_exact']),
        extraction_relations_exact=bool(
            extraction.get('relations_exact')
            == computed_extraction['relations_exact']),
        extraction_goal_exact=bool(
            extraction.get('goal_exact')
            == computed_extraction['goal_exact']),
        end2end_total=bool(
            end2end.get('total') == total == computed_end2end['total']),
        end2end_correct=bool(
            end2end.get('correct') == computed_end2end['correct']),
        end2end_wrong=bool(
            end2end.get('wrong') == computed_end2end['wrong']),
        end2end_active_abstentions=bool(
            end2end.get('active_abstentions')
            == computed_end2end['active_abstentions']),
        end2end_accuracy=bool(
            abs(float(end2end.get('exact_accuracy', -1.0))
                - computed_end2end['exact_accuracy']) <= 1e-12),
    )
    return dict(checks=checks, all_ok=all(checks.values()),
                computed_extraction=computed_extraction,
                computed_end2end=computed_end2end)


def metrics(payload):
    extraction = payload.get('extraction') or {}
    end2end = payload.get('end2end') or {}
    return dict(
        extraction=dict(
            total=extraction.get('total'),
            schema_valid=extraction.get('schema_valid'),
            schema_valid_rate=extraction.get('schema_valid_rate'),
            extraction_exact=extraction.get('extraction_exact'),
            extraction_exact_rate=extraction.get('extraction_exact_rate'),
            roles_exact=extraction.get('roles_exact'),
            roles_exact_rate=extraction.get('roles_exact_rate'),
            relations_exact=extraction.get('relations_exact'),
            relations_exact_rate=extraction.get('relations_exact_rate'),
            goal_exact=extraction.get('goal_exact'),
            goal_exact_rate=extraction.get('goal_exact_rate')),
        end2end=dict(
            total=end2end.get('total'),
            correct=end2end.get('correct'),
            wrong=end2end.get('wrong'),
            active_abstentions=end2end.get('active_abstentions'),
            answered=end2end.get('answered'),
            exact_accuracy=end2end.get('exact_accuracy'),
            answered_accuracy=end2end.get('answered_accuracy'),
            status_counts=end2end.get('status_counts'),
            abstention_reasons=end2end.get('abstention_reasons')))


def summary_matches_payload(summary, split, payload):
    extraction = summary.get(SUMMARY_EXTRACTION_KEY[split])
    end2end = summary.get(SUMMARY_END2END_KEY[split])
    checks = {}
    if isinstance(extraction, dict):
        stored = payload.get('extraction') or {}
        checks['summary_extraction'] = bool(
            extraction.get('total') == stored.get('total')
            and extraction.get('extraction_exact')
            == stored.get('extraction_exact')
            and extraction.get('schema_valid') == stored.get('schema_valid'))
    if isinstance(end2end, dict):
        stored = payload.get('end2end') or {}
        checks['summary_end2end'] = bool(
            end2end.get('total') == stored.get('total')
            and end2end.get('correct') == stored.get('correct')
            and end2end.get('wrong') == stored.get('wrong')
            and abs(float(end2end.get('exact_accuracy', -1.0))
                    - float(stored.get('exact_accuracy', -2.0))) <= 1e-12)
    return bool(checks) and all(checks.values()), checks


def paired(rows_a, rows_b):
    keys = sorted(set(rows_a) & set(rows_b))
    if set(rows_a) != set(rows_b):
        raise ValueError('paired item key sets differ')
    total = len(keys)
    correct_a = {key for key in keys if rows_a[key].get('exact_match') is True}
    correct_b = {key for key in keys if rows_b[key].get('exact_match') is True}
    extract_a = {key for key in keys
                 if rows_a[key].get('extraction_exact') is True}
    extract_b = {key for key in keys
                 if rows_b[key].get('extraction_exact') is True}
    acc_a = len(correct_a) / total if total else 0.0
    acc_b = len(correct_b) / total if total else 0.0
    ext_a = len(extract_a) / total if total else 0.0
    ext_b = len(extract_b) / total if total else 0.0
    return dict(
        total=total,
        first_correct=len(correct_a),
        second_correct=len(correct_b),
        both_correct=len(correct_a & correct_b),
        first_only_correct=len(correct_a - correct_b),
        second_only_correct=len(correct_b - correct_a),
        delta_e2e_pp=(acc_a - acc_b) * 100.0,
        first_extraction_exact=len(extract_a),
        second_extraction_exact=len(extract_b),
        both_extraction_exact=len(extract_a & extract_b),
        delta_extraction_pp=(ext_a - ext_b) * 100.0)


def selfcheck():
    rows_a = {
        'a': dict(question_sha256='a', status='verified_answer',
                  exact_match=True, extraction_exact=True),
        'b': dict(question_sha256='b', status='abstained',
                  exact_match=False, extraction_exact=False),
    }
    rows_b = {
        'a': dict(question_sha256='a', status='abstained',
                  exact_match=False, extraction_exact=False),
        'b': dict(question_sha256='b', status='verified_answer',
                  exact_match=True, extraction_exact=True),
    }
    pair = paired(rows_a, rows_b)
    checks = dict(
        split_sizes=bool(
            EXPECTED_SPLIT_SIZES == {'dev': 233, 'sealed': 271,
                                     'svamp': 1000, 'exposed50': 50}),
        paired_overlap=bool(
            pair['total'] == 2 and pair['both_correct'] == 0
            and pair['first_only_correct'] == 1
            and pair['second_only_correct'] == 1),
        paired_delta_zero=bool(abs(pair['delta_e2e_pp']) <= 1e-12),
        row_key_hex=bool(row_key(
            {'question_sha256': 'abc'}) == 'abc'),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
