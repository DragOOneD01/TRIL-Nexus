"""NEXUS-120 frozen task oracle and public examples.

The target functions and holdout values are test oracle data only. The solver
receives `visible` input/output examples; `holdout` is used only after a
candidate is selected, never during synthesis or library learning.
"""


def _task(task_id, fn, visible_inputs, holdout_inputs, description):
    return dict(
        id=task_id,
        description=description,
        visible=[(x, fn(x)) for x in visible_inputs],
        holdout=[(x, fn(x)) for x in holdout_inputs],
    )


VISIBLE_INPUTS = (0, 1, 2, 3, 4)
HOLDOUT_INPUTS = (5, 6, 7, 8)

TASKS = [
    _task('shift2', lambda x: x + 2, VISIBLE_INPUTS, HOLDOUT_INPUTS,
          'add two'),
    _task('shift3', lambda x: x + 3, VISIBLE_INPUTS, HOLDOUT_INPUTS,
          'add three'),
    _task('double', lambda x: 2 * x, VISIBLE_INPUTS, HOLDOUT_INPUTS,
          'twice the input'),
    _task('triple', lambda x: 3 * x, VISIBLE_INPUTS, HOLDOUT_INPUTS,
          'three times the input'),
    _task('double_plus_one', lambda x: 2 * x + 1, VISIBLE_INPUTS, HOLDOUT_INPUTS,
          'twice the input plus one'),
    _task('triple_plus_one', lambda x: 3 * x + 1, VISIBLE_INPUTS, HOLDOUT_INPUTS,
          'three times the input plus one'),
    _task('four_x', lambda x: 4 * x, VISIBLE_INPUTS, HOLDOUT_INPUTS,
          'four times the input'),
    _task('double_plus_three', lambda x: 2 * x + 3, VISIBLE_INPUTS, HOLDOUT_INPUTS,
          'twice the input plus three'),
]
