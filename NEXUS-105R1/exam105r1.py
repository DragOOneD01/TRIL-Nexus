"""NEXUS-105R1 cold-exam adapter with Contact105 dialogue-history grounding."""

from pathlib import Path

import exam094 as _base
import train094 as _train094
import train105r1 as _train105r1
from cognition105 import Contact105


_base.restore = _train105r1.restore
_base.parent = _train094.parent
_base.Contact094 = Contact105
_base.__file__ = str(Path(__file__).resolve())

examine = _base.examine
