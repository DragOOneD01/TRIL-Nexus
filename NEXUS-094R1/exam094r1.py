"""NEXUS-094R1 cold examination adapter reusing NEXUS-094 examination logic.

The examination code is unchanged from NEXUS-094 except for the model restore,
parent baseline and vocabulary expansion bindings, plus the reopen child path
which points to this version's run.py.
"""

from pathlib import Path

import exam094 as _base
import language094r1 as _language
import train094r1 as _train


_base.restore = _train.restore
_base.parent = _train.parent
_base.protected_copy = _train.protected_copy
_base.expanded = _language.expanded
_base.__file__ = str(Path(__file__).resolve())

preflight = _base.preflight
examine = _base.examine
