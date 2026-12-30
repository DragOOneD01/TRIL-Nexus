"""NEXUS-147B-2 new versioned native aggregate operation extension.

Adds the new operation `aggregate_total` WITHOUT modifying historical core or
checkpoints. It sums current quantities across all item/attribute groups for an
owner on a supplied world using the same bounded inventory transition semantics
(init/amend/add/sub); missing inventory or underflow fail closed.

This is a new versioned evaluator extension, not a claim that the historical
native VM/grammar already contained the operation.
"""


def execute_aggregate_total(world, objective):
    if not isinstance(objective, dict) or objective.get('op') != 'aggregate_total':
        return dict(executed=False, answer=None, status=None,
                    issue=dict(kind='invalid_objective'))
    owner = objective.get('owner')
    if not owner:
        return dict(executed=False, answer=None, status=None,
                    issue=dict(kind='missing_owner'))
    state = {}
    for op in world or []:
        if op.get('owner') != owner:
            continue
        kind = op.get('op')
        item = op.get('item')
        attr = op.get('attribute')
        key = (item, attr)
        if kind in ('init', 'amend'):
            if item is None or not isinstance(op.get('quantity'), int):
                return dict(executed=False, answer=None, status=None,
                            issue=dict(kind='malformed_initial_inventory'))
            state[key] = int(op['quantity'])
        elif kind == 'add':
            if item is None or not isinstance(op.get('quantity'), int):
                return dict(executed=False, answer=None, status=None,
                            issue=dict(kind='malformed_transition'))
            state[key] = state.get(key, 0) + int(op['quantity'])
        elif kind == 'sub':
            if item is None or not isinstance(op.get('quantity'), int):
                return dict(executed=False, answer=None, status=None,
                            issue=dict(kind='malformed_transition'))
            current = state.get(key, 0) - int(op['quantity'])
            if current < 0:
                return dict(executed=False, answer=None, status=None,
                            issue=dict(kind='inventory_underflow'))
            state[key] = current
        elif kind in ('current', 'initial', 'aggregate_total'):
            continue
        else:
            return dict(executed=False, answer=None, status=None,
                        issue=dict(kind='unsupported_world_operation',
                                   operation=kind))
    if not state:
        return dict(executed=False, answer=None, status=None,
                    issue=dict(kind='missing_world_knowledge'))
    answer = sum(int(value) for value in state.values())
    return dict(
        executed=True, answer=answer, status='EXECUTED', issue=None,
        objective=objective, groups=[dict(item=item, attribute=attr,
                                          quantity=value)
                                     for (item, attr), value in sorted(state.items())])


def selfcheck():
    world = [
        dict(op='init', owner='aster', item='pens', attribute='blue', quantity=2),
        dict(op='init', owner='aster', item='cups', attribute='red', quantity=3),
        dict(op='add', owner='aster', item='cups', attribute='red', quantity=2),
        dict(op='init', owner='bella', item='pens', attribute='blue', quantity=9),
    ]
    objective = dict(op='aggregate_total', owner='aster')
    ok = execute_aggregate_total(world, objective)
    under = execute_aggregate_total(
        world + [dict(op='sub', owner='aster', item='cups',
                      attribute='red', quantity=99)], objective)
    missing = execute_aggregate_total(
        world, dict(op='aggregate_total', owner='nobody'))
    checks = dict(
        aggregate_answer=bool(ok['executed'] and ok['answer'] == 7),
        underflow_fail_closed=bool(
            not under['executed']
            and under['issue']['kind'] == 'inventory_underflow'),
        missing_fail_closed=bool(
            not missing['executed']
            and missing['issue']['kind'] == 'missing_world_knowledge'),
    )
    return dict(checks=checks, answer=ok.get('answer'),
                groups=ok.get('groups'))
