"""NEXUS-117R2 model adapter.

Reuses the validated NEXUS-117R1 Factor117 hierarchical category model
without changing its architecture. The new version changes only the
curriculum schedule and reuses the decomposed faithful realizer.
"""

from model117r1 import (Factor117, ITEM_CATEGORY_LABELS, TYPE_CATEGORY_LABELS,
                        _summary, parse_metrics, semantic_key)


class Factor117R2(Factor117):
    pass


__all__ = [
    'Factor117R2', 'ITEM_CATEGORY_LABELS', 'TYPE_CATEGORY_LABELS',
    'parse_metrics', 'semantic_key', '_summary',
]
