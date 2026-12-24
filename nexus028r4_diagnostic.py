"""Run the frozen 028R3 candidate on paired English and native requests."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parent
EXAM = ROOT / 'nexus028r4_diagnostic_exam.json'
CANDIDATE = ROOT / ('runs/NEXUS-028R3-ENGLISH-HRL-TRANSLATOR/'
                    '1797515583584891200/translator.pt')
NAME = 'NEXUS-028R4-DIFFERENTIAL-DIAGNOSTIC'


def canonical_tree(plan):
    """Normalize operand order for commutative operations, preserving units."""
    if not isinstance(plan, dict) or plan.get('kind') != 'quantity':
        return None
    stack = []
    for step in plan['steps']:
        if 'op' not in step:
            stack.append(('operand', step['unit'], str(step['value'])))
            continue
        right, left = stack.pop(), stack.pop()
        operation = step['op']
        if operation in ('mul', 'add'):
            left, right = sorted((left, right))
        stack.append((operation, left, right))
    return plan['unit'], stack[0]


def native_pass(actual, expected):
    result = actual.get('native') or {}
    return actual.get('status') == expected['status'] and all(
        key in result and result[key] == value for key, value in expected['native'].items())


def english_pass(actual, expected):
    def words(value):
        return re.findall(r'\w+|[^\w\s]', value.casefold())

    text = (actual.get('realization') or {}).get('text')
    return bool(text and any(words(text) == words(reference) for reference in expected['realization']))


def read_pairs(path):
    with EXAM.open(encoding='utf-8') as file:
        cases = {case['id']: case for case in json.load(file)}
    with path.open(encoding='utf-8') as file:
        attempts = {row['id']: row for row in map(json.loads, file)}
    pairs = []
    for name in sorted(name[:-8] for name in cases if name.endswith('-english')):
        typed_id, text_id = name + '-typed', name + '-english'
        if typed_id not in attempts or text_id not in attempts or any(
                not attempts[key]['turns'] for key in (typed_id, text_id)):
            pairs.append({'id': name, 'diagnosis': 'incomplete'})
            continue
        typed = attempts[typed_id]['turns'][0]['actual']
        text = attempts[text_id]['turns'][0]['actual']
        typed_expected = cases[typed_id]['turns'][0]['expect']
        text_expected = cases[text_id]['turns'][0]['expect']
        native_control = native_pass(typed, typed_expected)
        forward = canonical_tree(text.get('plan')) == canonical_tree(text_expected['plan'])
        english_native = native_pass(text, text_expected)
        reverse = english_pass(typed, typed_expected) if native_control else None
        if not native_control:
            diagnosis = 'typed_control_failed'
        elif not forward:
            diagnosis = 'english_plan_mismatch'
        elif not english_native:
            diagnosis = 'native_result_after_translation_failed'
        elif not reverse:
            diagnosis = 'reverse_english_failed'
        else:
            diagnosis = 'pair_passed'
        pairs.append({'id': name, 'diagnosis': diagnosis, 'typed_native': native_control,
                      'english_plan': forward, 'english_native': english_native, 'typed_reverse': reverse,
                      'expected_answer': typed_expected['native']['answer'],
                      'actual_typed_answer': (typed.get('native') or {}).get('answer'),
                      'actual_english_plan': text.get('plan'),
                      'actual_english_answer': (text.get('native') or {}).get('answer')})
    return pairs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', default=CANDIDATE, type=Path)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    a = parser.parse_args()
    command = [sys.executable, '-B', str(ROOT / 'nexus028r3.py'), '--device', a.device,
               '--candidate', str(a.candidate.resolve()), '--exam', str(EXAM)]
    environment = dict(os.environ, PYTHONIOENCODING='utf-8')
    summary = None
    reports = (ROOT / 'runs' / 'NEXUS-028R3-ENGLISH-HRL-TRANSLATOR').resolve()
    with subprocess.Popen(command, cwd=ROOT, env=environment, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, encoding='utf-8') as child:
        for line in child.stdout:
            print(line, end='', flush=True)
            match = re.fullmatch(r'[A-Z_]+ (runs[\\/].+summary\.json)\s*', line)
            if match:
                target = (ROOT / match[1]).resolve()
                if target.is_relative_to(reports):
                    summary = target
        status = child.wait()
    if summary is None or not summary.is_file():
        print('The candidate produced no readable run summary.', flush=True)
        return status or 2
    report = json.loads(summary.read_bytes())
    details = summary.with_name('exam.jsonl')
    pairs = read_pairs(details) if details.is_file() else []
    folder = ROOT / 'runs' / NAME / str(time.time_ns())
    folder.mkdir(parents=True, exist_ok=False)
    artifact = folder / 'summary.json'
    with artifact.open('x', encoding='utf-8') as file:
        json.dump({'stage': NAME, 'candidate_run': str(summary.relative_to(ROOT)), 'exit_code': status,
                   'candidate_sha256': report.get('loaded_candidate_sha256'),
                   'candidate_status': report['status'], 'gates': report['gates'],
                   'exam_groups': report.get('exam', {}).get('groups'),
                   'exam_sha256': report.get('exam', {}).get('sha256'), 'pairs': pairs,
                   'promotion': {'approved': False}}, file, indent=2, ensure_ascii=False)
    for pair in pairs:
        print(f'{pair["id"]}: {pair["diagnosis"]}')
    print(f'Differential report: {artifact}', flush=True)
    return status


if __name__ == '__main__':
    raise SystemExit(main())
