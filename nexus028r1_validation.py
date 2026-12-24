"""Owner-supplied exam and archived retention; graders never feed inference."""

import json
import time
from pathlib import Path
from types import SimpleNamespace

import nexus021r1 as composition
import nexus028 as old


GROUPS = ('forward_math', 'forward_class', 'forward_road', 'reverse', 'bidirectional',
          'counterfactual', 'recovery', 'missing')
BASELINE = Path('runs/NEXUS-027-COGNITIVE-TRANSLATOR/1797450315155314800')
b, ir = old.b, old.ir


def canonical_plan(plan):
    if not isinstance(plan, dict):
        return plan
    kind = plan.get('kind')
    if kind in ('class', 'road'):
        facts = sorted(set(map(tuple, plan['facts'])))
        queries = (sorted(set(plan['queries'])) if kind == 'class'
                   else [tuple(pair) for pair in plan['queries']])
        return {**plan, 'facts': facts, 'queries': queries}
    return plan


def realization_matches(realization, references):
    if not realization or not realization.get('copy_conserved'):
        return False
    tokens = realization['tokens']
    for reference in references:
        expected = old.tokens(reference)
        if len(tokens) == len(expected) and all(
            actual['copy'] == word if isinstance(actual, dict) else actual.casefold() == word.casefold()
            for actual, word in zip(tokens, expected)
        ):
            return True
    return False


def compare(actual, expected):
    """Check explicit fields and leave execution traces available for inspection."""
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return False
        for key, value in expected.items():
            if key not in actual:
                return False
            if key == 'realization':
                equal = realization_matches(actual[key], value)
            elif key == 'plan':
                equal = canonical_plan(actual[key]) == canonical_plan(value)
            elif key == 'answer' and actual.get('kind') == 'class' and isinstance(value, list):
                equal = isinstance(actual[key], list) and sorted(actual[key]) == sorted(value)
            elif key == 'unresolved_queries' and isinstance(value, list):
                equal = isinstance(actual[key], list) and sorted(actual[key]) == sorted(value)
            else:
                equal = compare(actual[key], value)
            if not equal:
                return False
        return True
    return type(actual) is type(expected) and actual == expected


def composition_replay(x, a):
    args = SimpleNamespace(device=a.device, seed=composition.SEED, smoke=False,
                           checkpoints=a.checkpoints, formal_memory=None, batch=8)
    runtime = composition.base.Runtime(args, {})
    runtime.mem, runtime.nt = x.mem, x.nt
    cases = composition.base.cases(runtime.c, runtime.r9, 32, args.seed)
    for i in range(0, len(cases), 8):
        cases[i + 6], cases[i + 7] = cases[i + 7], cases[i + 6]
    runtime.index = runtime.memory.Index([
        runtime.memory.Record(row['public']['id'], 1, row['public']['key'], row['typed'], row['graph'])
        for row in cases
    ])
    composer = composition.Composer(runtime)
    results = []
    for i, row in enumerate(cases):
        public, gold = row['public'], row['gold']
        variant = i % 8
        goal = ('prefix', 'program', 'endpoint', 'cost', 'distance', 'formal_answer', 'cost', 'cost')[variant]
        short_expression = (i // 8) % 2
        expression = '2*3' if short_expression else '2+3*4'
        expected = {'prefix': gold['prefix'], 'program': gold['program'], 'endpoint': gold['typed_end'],
                    'distance': gold['distance'], 'formal_answer': 6 if short_expression else 14,
                    'cost': {'state': 'unreachable' if gold['cost'] is None else 'value', 'answer': gold['cost']}}[goal]
        missing, corrupt = variant == 6, variant in (2, 7)
        actual = composer.run(public, goal, expression, corrupt, 'neural', args.seed + i * 10007, missing)
        correct = composition.score(actual, runtime.r9, expected, missing)['correct']
        events = {event['selected']: event for event in actual['events'] if 'produced' in event}
        if 'soft_feedback' in events:
            correct = correct and events['soft_feedback']['path'] == gold['prefix']
        recovered = False
        if 'verify_repair' in events:
            wanted = runtime.r9.teacher_trace(row['typed'], gold['prefix'][-1],
                                              tuple((op, 'forward') for op in gold['program']))
            repaired = tuple(events['verify_repair']['trajectory']) == wanted
            correct = correct and repaired
            binding = events['typed_binding']
            recovered = bool(corrupt and repaired and binding['injection'] and tuple(binding['proposal']) != wanted
                             and events['verify_repair']['repair']['first_reject'] is not None)
        results.append({'id': public['id'], 'correct': correct, 'recovered': recovered,
                        'missing': missing, 'expected': expected, 'actual': actual})
    return {'correct': sum(row['correct'] for row in results), 'total': len(results),
            'recovered': sum(row['recovered'] for row in results),
            'missing_correct': sum(row['correct'] and row['missing'] for row in results), 'details': results}


def retention(x, a, historical):
    parent = BASELINE
    report_file = parent / 'summary.json'
    journal_file = parent / 'language_memory_final.jsonl'
    b.require(b.sha(report_file) == 'ce81a32733a28bcef9fb0a4f1b34b76a32f5205052ce0628c8f2c5d32dde47e2',
              '027 retention report identity mismatch')
    b.require(b.sha(journal_file) == 'bb53cc4e8d31f480e4c0157a265acc6b906c152a5095b9a35bfb35a8babb3a57',
              '027 retention journal identity mismatch')
    report = ir.c.read(report_file)
    native = b.native_baseline(x, a, historical)
    epistemic = {key: value for key, value in ir.synthetic(x, *ir.policies(a, x)).items() if key != 'details'}
    epistemic_baseline = {key: value for key, value in historical['global_stress'].items() if key != 'details'}
    composed = composition_replay(x, a)
    lexicon = b.Lexicon(x.mod, x.mod.Journal.restore(journal_file))
    results = []
    for row in report['exam']:
        text = ' '.join(row['clauses'])
        answer = b.interact(x, lexicon, text, row['input'], a)
        plan = tuple(row['expected_program'])
        wording = lexicon.reverse(answer['program']) if answer['program'] else None
        results.append({'actual': answer, 'expected': row['expected'], 'expected_plan': plan,
                        'forward': answer['program'] == plan and answer['answer'] == row['expected'],
                        'reverse': bool(wording) and lexicon.forward_text(' '.join(wording)) == plan})
    forward = sum(row['forward'] for row in results)
    reverse = sum(row['reverse'] for row in results)
    return {'native': native, 'IR3_synthetic_replay': epistemic, '021R1_replay': composed,
            '027_replay': {'forward': forward, 'reverse': reverse,
                                             'total': len(results), 'details': results},
            'passed': native == report['retention_after'] and forward == report['counts']['correct']
            and reverse == report['counts']['reverse'] and epistemic == epistemic_baseline
            and composed['correct'] == composed['total'] == 32 and composed['recovered'] == 8
            and composed['missing_correct'] == 4}


def validate_case(case):
    group = case['group']
    turns = case['turns']
    if group not in GROUPS or not isinstance(turns, list) or not 1 <= len(turns) <= 8:
        raise ValueError(f'Invalid group or turn count in {case["id"]}')
    expected = []
    for turn in turns:
        request, check = turn['request'], turn['expect']
        if not isinstance(request, dict) or set(request) - {'text', 'evidence'}:
            raise ValueError('Requests accept only text and evidence')
        if not isinstance(check, dict) or not isinstance(check.get('status'), str):
            raise ValueError('Each exam turn requires an expected status')
        if 'realization' in check and (not isinstance(check['realization'], list) or
                                      not check['realization'] or not all(isinstance(s, str) and s.strip()
                                                                          for s in check['realization'])):
            raise ValueError('Provide a list of acceptable realization strings')
        expected.append(check)
    if group.startswith('forward_') or group in ('bidirectional', 'counterfactual'):
        if not all(isinstance(item.get('plan'), dict) and 'answer' in item.get('native', {})
                   for item in expected):
            raise ValueError('Forward and paired cases require the complete plan and native answer')
    if group.startswith('forward_') and not all(item['plan'].get('kind') == group.removeprefix('forward_')
                                               for item in expected):
        raise ValueError('The forward plan kind must match the exam group')
    if group in ('reverse', 'bidirectional') and not all('realization' in item for item in expected):
        raise ValueError('Reverse and bidirectional cases require semantic response references')
    if group == 'counterfactual' and (len(expected) != 2 or
                                      expected[0]['native']['answer'] == expected[1]['native']['answer']):
        raise ValueError('A counterfactual pair requires two different expected answers')
    if group == 'recovery' and not any(turn['request'].get('text') and turn['request'].get('evidence')
                                       and check.get('path') == 'independent_evidence'
                                       and 'answer' in check.get('native', {})
                                       and 'plan' in check.get('proposal', {})
                                       for turn, check in zip(turns, expected)):
        raise ValueError('Recovery requires text, independent evidence, a checked proposal and a checked native answer')
    if group == 'missing' and not (expected[0]['status'] == 'MISSING_VALUE' and len(expected) >= 2 and
                                     expected[-1].get('path') == 'dialogue_operand'
                                     and 'answer' in expected[-1].get('native', {})):
        raise ValueError('Missing-value cases require an operand request and a checked follow-up answer')


def exam(path, new_session, folder, deadline):
    raw = path.read_bytes()
    if len(raw) > 2_000_000:
        raise ValueError('Exam exceeds the 2 MB input bound')
    cases = json.loads(raw.decode('utf-8-sig'))
    if not isinstance(cases, list) or not 1 <= len(cases) <= 256:
        raise ValueError('Exam requires a JSON list of 1–256 cases')
    ids = set()
    scores = {name: {'total': 0, 'attempted': 0, 'correct': 0} for name in GROUPS}
    for case in cases:
        ident = case['id']
        if not isinstance(ident, str) or not ident or ident in ids:
            raise ValueError('Exam case ids must be unique nonempty strings')
        ids.add(ident)
        validate_case(case)
        scores[case['group']]['total'] += 1
    complete = True
    with (folder / 'exam.jsonl').open('x', encoding='utf-8') as log:
        for case in cases:
            if time.monotonic() >= deadline:
                complete = False
                break
            session = new_session()
            details = []
            for turn in case['turns']:
                if time.monotonic() >= deadline:
                    complete = False
                    break
                try:
                    actual = session.turn(**turn['request'])
                except (ValueError, RuntimeError) as exc:
                    actual = {'status': 'ERROR', 'error': str(exc)}
                expected = turn['expect']
                details.append({'request': turn['request'], 'actual': actual, 'expected': expected,
                                'correct': actual['status'] != 'ERROR' and compare(actual, expected)})
            correct = len(details) == len(case['turns']) and all(row['correct'] for row in details)
            score = scores[case['group']]
            score['attempted'] += len(details) == len(case['turns'])
            score['correct'] += correct
            print(json.dumps({'id': case['id'], 'group': case['group'], 'correct': correct, 'turns': details},
                             ensure_ascii=False), file=log, flush=True)
    for group in scores.values():
        group['met_target'] = None if not group['total'] else (
            group['attempted'] == group['total'] and 10 * group['correct'] >= 9 * group['total'])
    return {'sha256': old.digest(raw), 'complete': complete, 'groups': scores,
            'passed': complete and all(group['met_target'] is True for group in scores.values())}
