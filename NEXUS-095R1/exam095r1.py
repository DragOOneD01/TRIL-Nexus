"""NEXUS-095R1 cold-exam adapter reusing NEXUS-094 examination logic."""

from pathlib import Path

import exam094 as _base
import train094 as _train094
import train095r1 as _train095


_base.restore = _train095.restore
_base.parent = _train094.parent
_base.__file__ = str(Path(__file__).resolve())

examine = _base.examine
