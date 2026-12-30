"""NEXUS-147DR1 owner entry: balanced T1 fix for NEXUS-147D.

R1 supplies fixed local t1_147d.py (balanced classes, 20-dim features with
provider response lengths, full-feature no-internet ablation) and reuses
NEXUS-147D runner/modules read-only. No historical modifications.
"""

import importlib.util
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for extra in (str(HERE), str(ROOT / 'NEXUS-147B-2'),
              str(ROOT / 'NEXUS-147B-2R1'), str(ROOT / 'NEXUS-147A')):
    if extra not in sys.path:
        sys.path.insert(1, extra)

# Cache fixed local T1 module before loading NEXUS-147D runner.
import t1_147d  # noqa: F401

_D0 = ROOT / 'NEXUS-147D' / 'run.py'
_spec = importlib.util.spec_from_file_location('_nexus147d_runner', _D0)
_runner = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _runner
_spec.loader.exec_module(_runner)

_runner.VERSION = 'NEXUS-147DR1'
_runner.HERE = HERE


if __name__ == '__main__':
    raise SystemExit(_runner.main())
