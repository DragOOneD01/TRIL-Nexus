"""NEXUS-126 fresh independent transfer suite.

Selection cases and seed competencies are reused read-only from NEXUS-125;
these transfer tasks were not used in NEXUS-124 or NEXUS-125.
"""


def _task(task_id, fn, description):
    return dict(
        id=task_id,
        description=description,
        visible=[(x, fn(x)) for x in (0, 1, 2, 3, 4)],
        holdout=[(x, fn(x)) for x in (5, 6, 7, 8)],
    )


TRANSFER_TASKS = [
    _task('ten_x_plus_one', lambda x: 10 * x + 1,
          'fresh transfer: ten times plus one'),
    _task('twelve_x_plus_one', lambda x: 12 * x + 1,
          'fresh transfer: twelve times plus one'),
    _task('twelve_x_plus_two', lambda x: 12 * x + 2,
          'fresh transfer: twelve times plus two'),
]
