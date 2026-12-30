"""NEXUS-149CR1 owner entry: fix deterministic CuBLAS env ordering.

R1 sets CUBLAS_WORKSPACE_CONFIG before importing torch / loading NEXUS-149C
runner (the 149C gate failure happened because study091r4/torch initialized
CUDA before NEXUS-146/run.py set the env var). Reuses NEXUS-149C modules
read-only; fresh output required.
"""

import os

# Must be set before any torch/CUDA initialization.
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import importlib.util
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for extra in (str(HERE), str(ROOT / 'NEXUS-149C'),
              str(ROOT / 'NEXUS-149BR1'), str(ROOT / 'NEXUS-147B-2'),
              str(ROOT / 'NEXUS-146')):
    if extra not in sys.path:
        sys.path.insert(1, extra)

_C0 = ROOT / 'NEXUS-149C' / 'run.py'
_spec = importlib.util.spec_from_file_location('_nexus149c_runner', _C0)
_runner = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _runner
_spec.loader.exec_module(_runner)

_runner.VERSION = 'NEXUS-149CR1'
_runner.HERE = HERE


if __name__ == '__main__':
    raise SystemExit(_runner.main())
