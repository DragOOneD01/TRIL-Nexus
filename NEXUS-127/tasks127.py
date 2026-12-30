"""NEXUS-127 fresh independent transfer suite (not used in 124/125/126)."""


def _task(task_id, fn, description):
    return dict(
        id=task_id,
        description=description,
        visible=[(x, fn(x)) for x in (0, 1, 2, 3, 4)],
        holdout=[(x, fn(x)) for x in (5, 6, 7, 8)],
    )


TRANSFER_TASKS = [
    _task('nine_x_plus_one', lambda x: 9 * x + 1,
          'fresh NEXUS-127 transfer: nine times plus one'),
    _task('ten_x_plus_two', lambda x: 10 * x + 2,
          'fresh NEXUS-127 transfer: ten times plus two'),
    _task('six_x_plus_three', lambda x: 6 * x + 3,
          'fresh NEXUS-127 transfer: six times plus three'),
]
