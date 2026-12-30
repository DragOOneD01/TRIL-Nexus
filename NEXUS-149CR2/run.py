"""NEXUS-149CR2 owner entry: fix module priority (149BR1 fixed modules first).

R1 loaded old NEXUS-149B curriculum149b/math_runtime149b because
curriculum149c inserted NEXUS-149B ahead of NEXUS-149BR1 on sys.path:
- curriculum_unique false (old duplicate-hash curriculum);
- all answers 0 because old math_runtime rejected scalar literals.
R2 preloads fixed NEXUS-149BR1 modules and local fixed curriculum149c, keeps
CUBLAS env first, reuses NEXUS-149C runner read-only, fresh output.
"""

import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
# Put fixed 149BR1 explicitly ahead; do NOT put old 149B ahead.
order = [str(HERE), str(ROOT / 'NEXUS-149BR1'),
         str(ROOT / 'NEXUS-149C'), str(ROOT / 'NEXUS-147B-2'),
         str(ROOT / 'NEXUS-146')]
for entry in reversed(order):
    if entry in sys.path:
        sys.path.remove(entry)
for entry in order:
    sys.path.insert(0, entry)
# Ensure no old NEXUS-149B path is preferred for module names.
sys.path = [p for p in sys.path
            if not (p.replace('\\', '/').endswith('NEXUS-149B'))]

import math_runtime149b
import curriculum149b
import curriculum149c

# Confirm fixed modules loaded from NEXUS-149BR1 / R2.
fixed_runtime = Path(math_runtime149b.__file__).resolve().parent.name == 'NEXUS-149BR1'
fixed_curriculum = Path(curriculum149b.__file__).resolve().parent.name == 'NEXUS-149BR1'
if not (fixed_runtime and fixed_curriculum):
    raise RuntimeError('fixed 149BR1 modules were not loaded')

_C0 = ROOT / 'NEXUS-149C' / 'run.py'
_spec = importlib.util.spec_from_file_location('_nexus149c_runner', _C0)
_runner = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _runner
_spec.loader.exec_module(_runner)

_runner.VERSION = 'NEXUS-149CR2'
_runner.HERE = HERE

if __name__ == '__main__':
    raise SystemExit(_runner.main())
