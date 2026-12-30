"""NEXUS-138 owner entry: larger harder confirmation diagnostic.

Reuses NEXUS-137 inference/report runner read-only, with NEXUS-138 probes
(48 probes in 6 categories), on the same existing NEXUS-136R4 checkpoints.
No training, no checkpoint changes; promotion remains NONE.
"""

import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from probes138 import build_probes as build_probes_138

_R137 = ROOT / 'NEXUS-137' / 'run.py'
_spec = importlib.util.spec_from_file_location('_nexus137_runner', _R137)
_runner = importlib.util.module_from_spec(_spec)
_sys_modules = sys.modules
_sys_modules[_spec.name] = _runner
_spec.loader.exec_module(_runner)
_runner.HERE = HERE
_runner.VERSION = 'NEXUS-138'
_runner.build_probes = build_probes_138
_runner.REUSED_FILES = tuple(_runner.REUSED_FILES) + (
    ROOT / 'NEXUS-137/run.py',
    ROOT / 'NEXUS-137/probes137.py',
)

if __name__ == '__main__':
    raise SystemExit(_runner.main())
