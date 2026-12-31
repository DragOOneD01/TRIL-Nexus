"""NEXUS-152B independent evidence-annotated math pilot curriculum.

Generates fresh independent synthetic natural-language word problems together
with PUBLIC structured evidence graphs (entities, quantities, roles, relations,
goal, distractors/conflicts) and evaluator-only gold/contrast labels kept
separate. Also builds contrast candidates (structurally valid/executable but
semantically wrong) and evidence-gap probes. Independent of GSM8K; uses fresh
seeds/value streams; not derived from benchmark data.
"""

from copy import deepcopy
import hashlib
import random

import quantities151 as q151
import slot_runtime151 as slot_runtime

OWNERS = ('Milo', 'Nora', 'Omar', 'Priya', 'Tessa', 'Ravi', 'Lina', 'Owen')
ITEMS = ('pencils', 'books', 'apples', 'cups', 'boxes', 'marbles',
         'stickers', 'cookies', 'coins', 'ribbons', 'stamps', 'beads')
PLACEHOLDER_RE = __import__('re').compile(r'\{(\w+)\}')
OPS = ('add', 'sub', 'mul', 'div')


def _sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _expr_to_slot(expr, slot_index):
    if isinstance(expr, str):
        return slot_index[expr]
    op = expr[0]
    args = expr[1:]
    if op in OPS:
        return dict(op=op, a=_expr_to_slot(args[0], slot_index),
                    b=_expr_to_slot(args[1], slot_index))
    if op == 'frac_of':
        return dict(op='frac_of', value=_expr_to_slot(args[0], slot_index),
                    p=_expr_to_slot(args[1], slot_index),
                    q=_expr_to_slot(args[2], slot_index))
    raise ValueError(f'unsupported expression op {op}')


def _add_distractor(template, values, rng):
    if rng.random() >= 0.25:
        return template, False
    extra = rng.randint(2, 50)
    thing = rng.choice(ITEMS)
    values['extra'] = extra
    sentence = rng.choice((
        f' A shelf nearby holds {{extra}} spare {thing}.',
        f' There are {{extra}} extra {thing} in a drawer.',
        f' In another room there are {{extra}} {thing}.',
    ))
    if rng.random() < 0.5:
        return sentence + ' ' + template, True
    return template + ' ' + sentence, True


def _make_case(template, values, var_roles, relations, goal_asked, expr,
               skill, rng, forbidden=None):
    values = dict(values)
    template, has_distractor = _add_distractor(template, values, rng)
    if has_distractor:
        var_roles = dict(var_roles, extra='distractor')
    names = PLACEHOLDER_RE.findall(template)
    for name in names:
        if name not in values:
            raise ValueError(f'missing placeholder value: {name}')
    numeric_names = [name for name in names
                     if isinstance(values[name], int)
                     and not isinstance(values[name], bool)]
    if len(numeric_names) != len(set(numeric_names)):
        raise ValueError(f'repeated numeric placeholder: {template}')
    qmap = {name: f'q{index}'
            for index, name in enumerate(numeric_names)}
    slot_index = {name: index for index, name in enumerate(numeric_names)}
    question = template.format(**values)
    question_hash = _sha(question)
    if forbidden is not None and question_hash in forbidden:
        return None
    # Verify extraction order matches rendered numeric placeholder order.
    extracted = q151.extract_quantities(question)
    expected_values = [values[name] for name in numeric_names]
    if [int(v) if str(v).isdigit() else v for v in extracted] != expected_values:
        return None
    entities = [
        dict(id='e_owner', kind='person', surface=values.get('owner')),
        dict(id='e_item', kind='object', surface=values.get('item')),
    ]
    quantities = []
    for name in numeric_names:
        role = var_roles.get(name, 'unknown')
        quantities.append(dict(
            id=qmap[name], value=values[name], role=role,
            entity='e_owner' if role != 'distractor' else None,
            item='e_item', surface=str(values[name]),
            is_distractor=bool(role == 'distractor'),
            status='asserted',
            provenance=dict(source='public_utterance_observation',
                            placeholder=name)))
    relation_rows = []
    for index, spec in enumerate(relations):
        kind, arg_names, semantic = spec
        result = f'v{index}'
        args = []
        for arg in arg_names:
            if arg in qmap:
                args.append(qmap[arg])
            elif arg.startswith('v'):
                args.append(arg)
            else:
                raise ValueError(f'unknown relation arg {arg}')
        relation_rows.append(dict(
            id=f'r{index}', kind=kind, args=args, result=result,
            semantic=semantic, status='asserted',
            support='asserted_by_utterance',
            provenance=dict(source='public_semantic_observation',
                            utterance_sha256=question_hash)))
    goal_target = relation_rows[-1]['result']
    evidence = dict(
        case_id=f"{skill}-{question_hash[:12]}",
        utterance=question,
        utterance_sha256=question_hash,
        entities=entities,
        quantities=quantities,
        relations=relation_rows,
        goal=dict(id='g0', target=goal_target, asked=goal_asked,
                  unit='e_item', participants=['e_owner', 'e_item']),
        conflicts=[],
        provenance=dict(
            schema_version='152b.evidence.v1',
            extraction_note=('PUBLIC structured observation for 152B pilot; '
                             'raw-language to evidence extraction not yet '
                             'implemented'),
            includes_evaluator_gold=False),
    )
    slot_program = _expr_to_slot(expr, slot_index)
    quantities_values = [entry['value'] for entry in quantities]
    bound = q151.bind_slot_program(slot_program, quantities_values)
    execution = slot_runtime.execute_bound_stepwise(bound)
    if not execution['ok']:
        return None
    expected_answer = execution['answer']
    return dict(
        skill=skill,
        question=question,
        question_sha256=question_hash,
        slot_program=slot_program,
        slot_tokens=q151.slot_program_tokens(slot_program),
        evidence=evidence,
        quantities_values=quantities_values,
        expected_answer=expected_answer,
        has_distractor=has_distractor,
        numeric_placeholder_order=numeric_names,
        public_surface_only=True,
    )


# ---- family definitions (fresh independent wording values/instances) ----

def _add_total(rng):
    owner, item = rng.choice(OWNERS), rng.choice(ITEMS)
    a, b = rng.randint(2, 500), rng.randint(2, 500)
    if rng.random() < 0.5:
        template = ('{owner} has {a} {item}. Later {owner} receives '
                    '{b} more {item}. How many {item} does {owner} have now?')
    else:
        template = ('There are {a} {item} in {owner} bag and {b} {item} on '
                    'the table. What is the total number of {item}?')
    return (template, dict(owner=owner, item=item, a=a, b=b),
            {'a': 'initial_quantity', 'b': 'added_change'},
            [('add', ['a', 'b'], 'combine_initial_and_change')],
            'total_now', ('add', 'a', 'b'), 'add_total')


def _sub_diff(rng):
    owner, item = rng.choice(OWNERS), rng.choice(ITEMS)
    a = rng.randint(10, 900)
    b = rng.randint(1, a - 1)
    if rng.random() < 0.5:
        template = ('{owner} starts with {a} {item} and gives away {b} '
                    '{item}. How many {item} remain with {owner}?')
    else:
        template = ('A box holds {a} {item}, but {b} {item} are removed. '
                    'How many {item} are left in the box?')
    return (template, dict(owner=owner, item=item, a=a, b=b),
            {'a': 'initial_whole', 'b': 'removed_change'},
            [('sub', ['a', 'b'], 'remaining_after_removal')],
            'remaining', ('sub', 'a', 'b'), 'sub_difference')


def _mul_groups(rng):
    owner, item = rng.choice(OWNERS), rng.choice(ITEMS)
    a, b = rng.randint(2, 60), rng.randint(2, 99)
    if rng.random() < 0.5:
        template = ('{owner} packs {a} bags and puts {b} {item} in every '
                    'bag. How many {item} are in all the bags?')
    else:
        template = ('There are {a} shelves, and each shelf contains {b} '
                    '{item}. What is the total number of {item} on the '
                    'shelves?')
    return (template, dict(owner=owner, item=item, a=a, b=b),
            {'a': 'group_count', 'b': 'per_group'},
            [('mul', ['a', 'b'], 'groups_total')],
            'total_groups', ('mul', 'a', 'b'), 'mul_groups')


def _div_share(rng):
    owner, item = rng.choice(OWNERS), rng.choice(ITEMS)
    groups = rng.randint(2, 30)
    per = rng.randint(2, 99)
    total = groups * per
    if rng.random() < 0.5:
        template = ('{owner} shares {a} {item} equally among {b} friends. '
                    'How many {item} does each friend get?')
    else:
        template = ('A total of {a} {item} is split into {b} equal groups. '
                    'How many {item} are in each group?')
    return (template, dict(owner=owner, item=item, a=total, b=groups),
            {'a': 'total_whole', 'b': 'group_count'},
            [('div', ['a', 'b'], 'equal_share_per_group')],
            'per_group', ('div', 'a', 'b'), 'div_share')


def _fraction_remaining(rng):
    owner, item = rng.choice(OWNERS), rng.choice(ITEMS)
    den = rng.choice((2, 3, 4, 5, 6))
    p = rng.randint(1, den - 1)
    base = rng.randint(2, 40) * den
    if rng.random() < 0.5:
        template = ('{owner} has {base} {item} and gives away {p}/{den} of '
                    'them. How many {item} does {owner} have left?')
    else:
        template = ('A basket holds {base} {item}. If {p}/{den} of the '
                    '{item} are donated, how many {item} are still in the '
                    'basket?')
    return (template, dict(owner=owner, item=item, base=base, p=p, den=den),
            {'base': 'whole_quantity', 'p': 'fraction_part_numerator',
             'den': 'fraction_whole_denominator'},
            [('frac_of', ['base', 'p', 'den'], 'fraction_part'),
             ('sub', ['base', 'v0'], 'remaining_after_fraction')],
            'remaining_after_fraction',
            ('sub', 'base', ('frac_of', 'base', 'p', 'den')),
            'fraction_remaining')


def _add_mul(rng):
    owner, item = rng.choice(OWNERS), rng.choice(ITEMS)
    a, b, c = rng.randint(2, 30), rng.randint(2, 40), rng.randint(1, 80)
    if rng.random() < 0.5:
        template = ('{owner} buys {a} boxes with {b} {item} in each box, '
                    'and also has {c} extra {item}. How many {item} does '
                    '{owner} have in total?')
    else:
        template = ('There are {a} trays with {b} {item} on each tray, plus '
                    '{c} {item} on the table. How many {item} are there '
                    'altogether?')
    return (template, dict(owner=owner, item=item, a=a, b=b, c=c),
            {'a': 'group_count', 'b': 'per_group', 'c': 'added_extra'},
            [('mul', ['a', 'b'], 'groups_total'),
             ('add', ['v0', 'c'], 'total_with_extra')],
            'total_combined', ('add', ('mul', 'a', 'b'), 'c'),
            'add_mul_groups')


def _mul_sub(rng):
    owner, item = rng.choice(OWNERS), rng.choice(ITEMS)
    a, b = rng.randint(2, 30), rng.randint(2, 40)
    total = a * b
    c = rng.randint(1, total - 1)
    if rng.random() < 0.5:
        template = ('{owner} has {a} packs with {b} {item} in each pack and '
                    'gives away {c} {item}. How many {item} does {owner} '
                    'have left?')
    else:
        template = ('There are {a} boxes with {b} {item} inside each box. '
                    'If {c} {item} are sold, how many {item} remain?')
    return (template, dict(owner=owner, item=item, a=a, b=b, c=c),
            {'a': 'group_count', 'b': 'per_group', 'c': 'removed_change'},
            [('mul', ['a', 'b'], 'groups_total'),
             ('sub', ['v0', 'c'], 'remaining_after_removal')],
            'remaining', ('sub', ('mul', 'a', 'b'), 'c'),
            'mul_then_sub')


def _chain_three_op(rng):
    owner, item = rng.choice(OWNERS), rng.choice(ITEMS)
    a, b = rng.randint(2, 20), rng.randint(2, 30)
    total = a * b
    c = rng.randint(1, 60)
    d = rng.randint(1, total + c - 1)
    if rng.random() < 0.5:
        template = ('{owner} fills {a} crates with {b} {item} in each '
                    'crate, then adds {c} loose {item}, and finally removes '
                    '{d} {item}. How many {item} remain?')
    else:
        template = ('{owner} has {a} trays with {b} {item} on each tray, '
                    'adds {c} {item}, and removes {d} {item}. How many '
                    '{item} are left?')
    return (template, dict(owner=owner, item=item, a=a, b=b, c=c, d=d),
            {'a': 'group_count', 'b': 'per_group', 'c': 'added_extra',
             'd': 'removed_change'},
            [('mul', ['a', 'b'], 'groups_total'),
             ('add', ['v0', 'c'], 'total_with_extra'),
             ('sub', ['v1', 'd'], 'remaining_after_removal')],
            'remaining', ('sub', ('add', ('mul', 'a', 'b'), 'c'), 'd'),
            'three_step_chain')


FAMILIES = (_add_total, _sub_diff, _mul_groups, _div_share,
            _fraction_remaining, _add_mul, _mul_sub, _chain_three_op)


def _generate_rows(seed, count, forbidden, families=FAMILIES):
    rng = random.Random(seed)
    forbidden = set(forbidden or ())
    rows = []
    attempts = 0
    while len(rows) < count:
        attempts += 1
        if attempts > count * 500:
            raise RuntimeError('cannot generate unique evidence cases')
        family = families[attempts % len(families)]
        template, values, roles, relations, asked, expr, skill = family(rng)
        row = _make_case(template, values, roles, relations, asked, expr,
                         skill, rng, forbidden)
        if row is None:
            continue
        forbidden.add(row['question_sha256'])
        rows.append(row)
    return rows


def build_eval_cases(seed=152101, count=64, forbidden=()):
    rows = _generate_rows(seed, count, forbidden)
    return rows


def _candidate_executable(program_ast, quantities_values):
    try:
        tokens = q151.slot_program_tokens(program_ast)
        parsed = q151.parse_slot_program(tokens)
    except Exception:
        return None
    signature = q151.slot_program_signature(parsed)
    check = slot_runtime.verify_slot_program(
        quantities_values, parsed, {signature})
    if not check['ok']:
        return None
    try:
        bound = q151.bind_slot_program(parsed, quantities_values)
        execution = slot_runtime.execute_bound_stepwise(bound)
    except Exception:
        return None
    if not execution['ok']:
        return None
    return dict(tokens=tokens, program=parsed, answer=execution['answer'])


def _leaf_paths(node, path='root'):
    paths = []
    if isinstance(node, int) and not isinstance(node, bool):
        paths.append((path, node))
        return paths
    if isinstance(node, dict) and 'op' in node:
        for key in ('a', 'b', 'value', 'p', 'q'):
            if key in node:
                paths.extend(_leaf_paths(node[key], f'{path}.{key}'))
    return paths


def _set_leaf(node, target_path, new_slot, path='root'):
    node = deepcopy(node)
    if isinstance(node, int) and not isinstance(node, bool):
        return new_slot if path == target_path else node
    for key in ('a', 'b', 'value', 'p', 'q'):
        if key in node:
            node[key] = _set_leaf(node[key], target_path, new_slot,
                                  f'{path}.{key}')
    return node


def contrast_candidates(case, rng, max_count=5):
    """Generate structurally valid/executable but semantically wrong programs."""
    program = deepcopy(case['slot_program'])
    quantities_values = case['quantities_values']
    gold = case['expected_answer']
    pool = []

    def add(candidate):
        if candidate is None:
            return
        runtime_check = _candidate_executable(candidate, quantities_values)
        if runtime_check is None:
            return
        if str(runtime_check['answer']) == str(gold):
            return
        key = tuple(runtime_check['tokens'])
        if key in {tuple(item['tokens']) for item in pool}:
            return
        pool.append(dict(tokens=runtime_check['tokens'],
                         program=runtime_check['program'],
                         candidate_answer=runtime_check['answer'],
                         mutation=None))

    # 1) wrong top-level operation (same children)
    if isinstance(program, dict) and program.get('op') in OPS:
        root_op = program['op']
        children = {'a': program['a'], 'b': program['b']}
        for alt in OPS:
            if alt == root_op:
                continue
            mutated = dict(op=alt, **deepcopy(children))
            add(mutated)
            if len(pool) >= 2:
                break

    # 2) wrong operand quantity (swap/replace leaf slots)
    leaves = _leaf_paths(program)
    all_slots = list(range(len(quantities_values)))
    for path, slot in leaves:
        for other in all_slots:
            if other == slot:
                continue
            mutated = _set_leaf(program, path, other)
            add(mutated)
            if len(pool) >= max_count:
                break
        if len(pool) >= max_count:
            break

    # 3) wrong goal: use a proper sub-expression as candidate
    if isinstance(program, dict) and 'op' in program:
        for key in ('a', 'b'):
            child = program.get(key)
            if isinstance(child, dict) and 'op' in child:
                add(deepcopy(child))
        for key in ('a', 'b'):
            if len(pool) >= max_count:
                break

    # 4) wrap the correct program with an extra unsupported operation
    if len(pool) < max_count:
        for op in ('add', 'sub', 'mul'):
            for slot in all_slots:
                if len(pool) >= max_count:
                    break
                wrapped = dict(op=op, a=deepcopy(program), b=slot)
                add(wrapped)
                wrapped_rev = dict(op=op, a=slot, b=deepcopy(program))
                add(wrapped_rev)
            if len(pool) >= max_count:
                break

    # 5) replace nested sub/div operands (role reversal)
    if len(pool) < max_count:
        def swap_roles(node):
            if isinstance(node, dict) and node.get('op') in ('sub', 'div'):
                return dict(op=node['op'], a=node['b'], b=node['a'])
            return None
        swapped = swap_roles(program)
        add(swapped)
        if isinstance(program, dict):
            for key in ('a', 'b'):
                child = program.get(key)
                if isinstance(child, dict):
                    swapped_child = swap_roles(child)
                    if swapped_child is not None:
                        mutated = deepcopy(program)
                        mutated[key] = swapped_child
                        add(mutated)

    return pool[:max_count]


def build_gap_cases(seed=152102, per_type=4, forbidden=()):
    simple_families = (_add_total, _sub_diff, _mul_groups, _div_share)
    base_rows = _generate_rows(seed, per_type * 4, forbidden,
                               families=simple_families)
    gap_rows = []
    gap_types = ('missing_quantity', 'conflict', 'missing_relation',
                 'missing_goal')
    for index, base in enumerate(base_rows):
        gap_type = gap_types[index % len(gap_types)]
        evidence = deepcopy(base['evidence'])
        case_id = f"gap-{gap_type}-{base['question_sha256'][:12]}"
        if gap_type == 'missing_quantity':
            last = evidence['quantities'][-1]
            last['status'] = 'missing'
            last['missing_value'] = last['value']
            last['value'] = None
            expected_status = 'INSUFFICIENT_EVIDENCE'
            expected_need_hint = 'quantity'
        elif gap_type == 'conflict':
            ids = [entry['id'] for entry in evidence['quantities']]
            evidence['conflicts'] = [dict(
                id='c0', reason='conflicting_quantity_observations',
                quantity_ids=ids, roles=[entry['role'] for entry in
                                         evidence['quantities']],
                provenance=dict(source='public_conflict_observation'))]
            expected_status = 'CONFLICT'
            expected_need_hint = 'conflict'
        elif gap_type == 'missing_relation':
            evidence['relations'] = evidence['relations'][:-1]
            expected_status = 'INSUFFICIENT_EVIDENCE'
            expected_need_hint = 'relation_goal'
        else:  # missing_goal
            evidence['goal']['target'] = None
            evidence['goal']['asked'] = 'unspecified'
            expected_status = 'INSUFFICIENT_EVIDENCE'
            expected_need_hint = 'goal'
        evidence['case_id'] = case_id
        gap_rows.append(dict(
            case_id=case_id,
            gap_type=gap_type,
            skill=base['skill'],
            question=base['question'],
            question_sha256=base['question_sha256'],
            slot_tokens=base['slot_tokens'],
            slot_program=base['slot_program'],
            evidence=evidence,
            original_quantities_values=base['quantities_values'],
            expected_status=expected_status,
            expected_need_hint=expected_need_hint,
            expected_answer=base['expected_answer'],
        ))
    return gap_rows


def selfcheck():
    forbidden = set()
    rows = build_eval_cases(seed=152999, count=8, forbidden=forbidden)
    ok_rows = bool(len(rows) == 8 and all(
        row['expected_answer'] is not None
        and row['evidence']['goal']['target'] is not None
        and not row['evidence']['conflicts']
        for row in rows))
    contrasts = []
    rng = random.Random(152998)
    for row in rows:
        cands = contrast_candidates(row, rng, max_count=3)
        contrasts.extend((row, cand) for cand in cands)
    contrast_ok = bool(contrasts and all(
        str(cand['candidate_answer']) != str(row['expected_answer'])
        for row, cand in contrasts))
    gaps = build_gap_cases(seed=152997, per_type=1, forbidden=set(
        row['question_sha256'] for row in rows))
    gap_ok = bool(len(gaps) == 4 and {g['gap_type'] for g in gaps}
                  == {'missing_quantity', 'conflict', 'missing_relation',
                      'missing_goal'}
                  and all(g['expected_status'] in (
                      'INSUFFICIENT_EVIDENCE', 'CONFLICT') for g in gaps))
    return dict(
        checks=dict(eval_rows_valid=ok_rows,
                    contrast_executable_and_wrong=contrast_ok,
                    gap_types_valid=gap_ok),
        contrast_count=len(contrasts), all_ok=bool(
            ok_rows and contrast_ok and gap_ok))
