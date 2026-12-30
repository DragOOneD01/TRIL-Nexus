"""NEXUS-122 frozen task oracle and public examples.

Continuation of the NEXUS-121 whole-root procedure-library order experiment.
The target functions and holdout values are test oracle data only. The solver
receives `visible` input/output examples; `holdout` is scored only after a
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
    _task('shift4', lambda x: x + 4, VISIBLE_INPUTS, HOLDOUT_INPUTS,
          'add four'),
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
    _task('double_plus_five', lambda x: 2 * x + 5, VISIBLE_INPUTS, HOLDOUT_INPUTS,
          'twice the input plus five'),
    _task('five_x', lambda x: 5 * x, VISIBLE_INPUTS, HOLDOUT_INPUTS,
          'five times the input'),
    _task('quadruple_plus_one', lambda x: 4 * x + 1, VISIBLE_INPUTS, HOLDOUT_INPUTS,
          'four times the input plus one'),
    _task('quadruple_plus_two', lambda x: 4 * x + 2, VISIBLE_INPUTS, HOLDOUT_INPUTS,
          'four times the input plus two'),
    _task('six_x', lambda x: 6 * x, VISIBLE_INPUTS, HOLDOUT_INPUTS,
          'six times the input'),
    _task('eight_x', lambda x: 8 * x, VISIBLE_INPUTS, HOLDOUT_INPUTS,
          'eight times the input'),
    _task('five_x_plus_one', lambda x: 5 * x + 1, VISIBLE_INPUTS, HOLDOUT_INPUTS,
          'five times the input plus one'),
]
