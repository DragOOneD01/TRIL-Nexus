"""NEXUS-116 model adapter: same architecture as NEXUS-115, mutual learning is training-time."""

from model115 import (Factor115, evaluate_beam, parse_metrics)

__all__ = ['Factor116', 'evaluate_beam', 'parse_metrics']


class Factor116(Factor115):
    """Factor115 architecture used by NEXUS-116 conservative mutual learning."""

    pass
