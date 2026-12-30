"""NEXUS-146R1 owner entry: fix presentation generation for non-action sentence.

R1 fix: NEXUS-146 `probes146.py` matched the relation control surface (`beside`)
with the action-presentation branch and tried to read a digit quantity from an
utterance that has none (`StopIteration`). R1 supplies a fixed local probes146
and reuses NEXUS-146 run/language/inventory modules read-only.
"""

import importlib.util
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

_R0 = ROOT / 'NEXUS-146' / 'run.py'
_spec = importlib.util.spec_from_file_location('_nexus146_runner', _R0)
_runner = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _runner
_spec.loader.exec_module(_runner)

_runner.VERSION = 'NEXUS-146R1'
_runner.HERE = HERE
_runner.REUSED_FILES = tuple(_runner.REUSED_FILES) + (
    ROOT / 'NEXUS-146' / 'run.py',
    ROOT / 'NEXUS-146' / 'language146.py',
    ROOT / 'NEXUS-146' / 'inventory146.py',
)

if __name__ == '__main__':
    raise SystemExit(_runner.main())
