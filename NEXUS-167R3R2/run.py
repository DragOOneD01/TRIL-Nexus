"""NEXUS-167R3R2 owner entry: fresh fix wrapper for NEXUS-167R3.

Executes NEXUS-167R3/run.py read-only with HERE/VERSION switched to R3R2; the
local R3R2 stage_l wrapper fixes masked-position prediction selection and
wires the corrected functions into the legacy module used by train_arm.
No W/P/C; mastery threshold unchanged.
"""

import sys
import types
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _entry in (str(HERE), str(ROOT / 'NEXUS-167R3'), str(ROOT)):
    if _entry in sys.path:
        sys.path.remove(_entry)
for _entry in (str(HERE), str(ROOT / 'NEXUS-167R3'), str(ROOT)):
    sys.path.insert(0, _entry)

_source_path = ROOT / 'NEXUS-167R3' / 'run.py'
_source = _source_path.read_text(encoding='utf-8')
_module = types.ModuleType('_nexus167r3r2_runner')
_module.__file__ = str(HERE / 'run.py')
exec(compile(_source, str(HERE / 'run.py'), 'exec'), _module.__dict__)
_module.VERSION = 'NEXUS-167R3R2'

if __name__ == '__main__':
    raise SystemExit(_module.main())
