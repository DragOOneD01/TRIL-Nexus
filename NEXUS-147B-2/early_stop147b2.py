"""Early-stop utility for bounded NEXUS-147B-2 training loops.

Monitors only the dev/selection metric at evaluation milestones. Stops when the
dev score reaches the configured target (default 1.0 = 100%) for `patience`
consecutive evaluations; restores the best dev checkpoint. Never reads exam
labels or exam metrics. Logs the stop reason/step for audit.
"""

import copy


class EarlyStopTracker:
    def __init__(self, target_score=1.0, patience=1, min_steps=0,
                 metric='dev_accuracy'):
        if not 0 < target_score <= 1.0:
            raise ValueError('target_score must be in (0, 1]')
        if patience < 1:
            raise ValueError('patience must be >= 1')
        self.target_score = float(target_score)
        self.patience = int(patience)
        self.min_steps = int(min_steps)
        self.metric = metric
        self.best_score = None
        self.best_loss = None
        self.best_step = None
        self.best_state = None
        self.hits = 0
        self.stop_step = None
        self.stop_reason = None
        self.observed = 0

    def observe(self, step, score, loss, state_snapshot):
        step = int(step)
        score = float(score)
        loss = float(loss)
        self.observed += 1
        improved = (
            self.best_score is None
            or score > self.best_score + 1e-12
            or (abs(score - self.best_score) <= 1e-12
                and loss < self.best_loss - 1e-12))
        if improved:
            self.best_score = score
            self.best_loss = loss
            self.best_step = step
            self.best_state = copy.deepcopy(state_snapshot)
        if score >= self.target_score - 1e-12:
            self.hits += 1
        else:
            self.hits = 0
        stop = bool(
            step >= self.min_steps and self.hits >= self.patience)
        if stop and self.stop_step is None:
            self.stop_step = step
            self.stop_reason = (
                f'{self.metric} reached {score:.6f} >= '
                f'{self.target_score:.6f} for {self.hits} check(s)')
        return stop

    def summary(self, configured_steps):
        return dict(
            metric=self.metric,
            target_score=self.target_score,
            patience=self.patience,
            min_steps=self.min_steps,
            configured_steps=int(configured_steps),
            observed_evaluations=self.observed,
            best_step=self.best_step,
            best_score=self.best_score,
            best_loss=self.best_loss,
            stopped_early=bool(self.stop_step is not None),
            stop_step=self.stop_step,
            stop_reason=self.stop_reason,
            steps_saved=(int(configured_steps) - int(self.stop_step)
                         if self.stop_step is not None else 0),
        )


def selfcheck():
    """Pure utility check: stops on target without touching any exam data."""
    tracker = EarlyStopTracker(target_score=1.0, patience=2)
    states = []
    for step, score, loss in ((10, 0.8, 0.5), (20, 1.0, 0.2),
                              (30, 1.0, 0.18), (40, 0.9, 0.1)):
        stopped = tracker.observe(step, score, loss, {'step': step})
        states.append((step, stopped))
    summary = tracker.summary(configured_steps=100)
    return dict(
        stopped_at_expected_step=bool(states[2][1] and
                                      not any(s for _, s in states[:2])),
        stopped_early=bool(summary['stopped_early']),
        stop_step=summary['stop_step'],
        best_step=summary['best_step'],
        steps_saved=summary['steps_saved'],
        best_state=tracker.best_state,
        summary=summary,
    )
