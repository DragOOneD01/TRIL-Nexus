"""NEXUS-125 frozen task oracle: seed, strategic-multiplicity targets, transfer.

The target functions and holdout values are test oracle data only. The solver
receives visible input/output examples; holdout values are scored only after a
candidate is selected. Transfer tasks are never passed to the HRL selector.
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
    _task('ten_x', lambda x: 10 * x, 'ten times the input'),
    _task('eleven_x', lambda x: 11 * x, 'eleven times the input'),
    _task('thirteen_x', lambda x: 13 * x, 'thirteen times the input'),
    _task('twenty_x', lambda x: 20 * x, 'twenty times the input'),
]

TRANSFER_TASKS = [
    _task('twelve_x', lambda x: 12 * x, 'independent transfer: twelve times'),
    _task('fifteen_x', lambda x: 15 * x, 'independent transfer: fifteen times'),
    _task('eighteen_x', lambda x: 18 * x, 'independent transfer: eighteen times'),
]

SELECTION_CASES = [
    dict(
        id='unique_fourteen_x',
        category='single_valid_h',
        target_id='fourteen_x',
        description='One valid intermediate procedure; HRL Frontier selects it.',
    ),
    dict(
        id='multi_ten_x',
        category='strategic_multiplicity',
        target_id='ten_x',
        description='Several distinct intermediate procedures enable the target.',
    ),
    dict(
        id='multi_eleven_x',
        category='strategic_multiplicity',
        target_id='eleven_x',
        description='Several distinct intermediate procedures enable the target.',
    ),
    dict(
        id='multi_thirteen_x',
        category='strategic_multiplicity',
        target_id='thirteen_x',
        description='Several distinct intermediate procedures enable the target.',
    ),
    dict(
        id='abstain_twenty_x',
        category='no_grounded_hypothesis',
        target_id='twenty_x',
        description='No intermediate in the bounded pool reaches the target.',
    ),
]

ALL_TASKS = {task['id']: task for task in [*SEED_TASKS, *TARGET_TASKS, *TRANSFER_TASKS]}
