"""NEXUS-147CR1 owner entry: fix NEXUS-147C gate_validity syntax error.

R1 fix: NEXUS-147C/gate_validity147c.py ended `return dict(...)` with `}`
instead of `)`, causing SyntaxError before running. This shim preloads the fixed
local gate_validity147c.py and reuses the rest of NEXUS-147C read-only.
"""

import importlib.util
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(ROOT / 'NEXUS-147B-2') not in sys.path:
    sys.path.insert(1, str(ROOT / 'NEXUS-147B-2'))

import gate_validity147c  # noqa: F401  fixed local module cached first

_C0 = ROOT / 'NEXUS-147C' / 'run.py'
_spec = importlib.util.spec_from_file_location('_nexus147c_runner', _C0)
_runner = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _runner
_spec.loader.exec_module(_runner)

_runner.VERSION = 'NEXUS-147CR1'
_runner.HERE = HERE


if __name__ == '__main__':
    raise SystemExit(_runner.main())
