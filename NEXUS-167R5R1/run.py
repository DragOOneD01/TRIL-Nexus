"""NEXUS-167R5R1 owner entry: fresh fix wrapper for NEXUS-167R5.

Executes NEXUS-167R5/run.py read-only with HERE/VERSION switched to R5R1; the
local letter_runtime wrapper fixes selfcheck key lookup; exams167r5 and all
other modules are loaded read-only from NEXUS-167R5.
"""

import sys
import types
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _entry in (str(HERE), str(ROOT / 'NEXUS-167R5'), str(ROOT)):
    if _entry in sys.path:
        sys.path.remove(_entry)
for _entry in (str(HERE), str(ROOT / 'NEXUS-167R5'), str(ROOT)):
    sys.path.insert(0, _entry)

_source = (ROOT / 'NEXUS-167R5' / 'run.py').read_text(encoding='utf-8')
_module = types.ModuleType('_nexus167r5r1_runner')
_module.__file__ = str(HERE / 'run.py')
exec(compile(_source, str(HERE / 'run.py'), 'exec'), _module.__dict__)
_module.VERSION = 'NEXUS-167R5R1'

if __name__ == '__main__':
    raise SystemExit(_module.main())
