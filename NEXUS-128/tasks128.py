"""NEXUS-128 fresh independent transfer suite (not used in 124/125/126/127)."""


def _task(task_id, fn, description):
    return dict(
        id=task_id,
        description=description,
        visible=[(x, fn(x)) for x in (0, 1, 2, 3, 4)],
        holdout=[(x, fn(x)) for x in (5, 6, 7, 8)],
    )


TRANSFER_TASKS = [
    _task('nine_x_plus_two', lambda x: 9 * x + 2,
          'fresh NEXUS-128 transfer: nine times plus two'),
    _task('five_x_plus_four', lambda x: 5 * x + 4,
          'fresh NEXUS-128 transfer: five times plus four'),
    _task('six_x_plus_four', lambda x: 6 * x + 4,
          'fresh NEXUS-128 transfer: six times plus four'),
]
