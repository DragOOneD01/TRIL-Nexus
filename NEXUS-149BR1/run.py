"""NEXUS-149BR1 owner entry: fix 149B scalar evaluation + unique curriculum.

R1 supplies fixed local math_runtime149b.py (scalar literals accepted) and
curriculum149b.py (unique question hashes across splits) and reuses
NEXUS-149B runner read-only.
"""

import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import math_runtime149b  # noqa: F401
import curriculum149b  # noqa: F401

_B0 = ROOT / 'NEXUS-149B' / 'run.py'
_spec = importlib.util.spec_from_file_location('_nexus149b_runner', _B0)
_runner = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _runner
_spec.loader.exec_module(_runner)

_runner.VERSION = 'NEXUS-149BR1'
_runner.HERE = HERE

if __name__ == '__main__':
    raise SystemExit(_runner.main())
