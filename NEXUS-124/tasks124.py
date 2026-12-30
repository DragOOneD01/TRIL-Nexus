"""NEXUS-124 frozen task oracle: seed competencies, gap cases and transfer.

The target functions and holdout values are test oracle data only. The solver
receives visible input/output examples; holdout values are scored only after a
candidate is selected. No prerequisite map or target solution is supplied to
the discovery mechanism.
"""


def _task(task_id, fn, description):
    return dict(
        id=task_id,
        description=description,
        visible=[(x, fn(x)) for x in (0, 1, 2, 3, 4)],
        holdout=[(x, fn(x)) for x in (5, 6, 7, 8)],
    )


SEED_TASKS = [
    _task('shift2', lambda x: x + 2, 'add two'),
    _task('double', lambda x: 2 * x, 'twice the input'),
    _task('triple', lambda x: 3 * x, 'three times the input'),
]

TARGET_TASKS = [
    _task('fourteen_x', lambda x: 14 * x, 'fourteen times the input'),
    _task('twelve_x_transfer', lambda x: 12 * x,
          'twelve times the input; independent transfer target'),
    _task('ten_x', lambda x: 10 * x, 'ten times the input'),
    _task('twenty_x', lambda x: 20 * x, 'twenty times the input'),
    _task('square', lambda x: x * x, 'input squared (outside affine grammar)'),
]

CONTROL_CASES = [
    dict(
        id='identifiable_fourteen_x',
        category='identifiable_gap',
        target_id='fourteen_x',
        transfer_id='twelve_x_transfer',
        description='A bounded intermediate procedure should bridge the gap.',
    ),
    dict(
        id='ambiguous_ten_x',
        category='ambiguous_hypotheses',
        target_id='ten_x',
        description='Several distinct intermediate procedures enable the target.',
    ),
    dict(
        id='unsolvable_square',
        category='insufficient_or_unsolvable',
        target_id='square',
        description='Target is inconsistent with the affine grammar family.',
    ),
    dict(
        id='unreachable_twenty_x',
        category='insufficient_or_unsolvable',
        target_id='twenty_x',
        description='No intermediate within the bounded auxiliary pool reaches it.',
    ),
]

ALL_TASKS = {task['id']: task for task in [*SEED_TASKS, *TARGET_TASKS]}
