"""NEXUS-167R5R2 owner entry: fresh selfcheck-fixture fix wrapper for R5.

Executes NEXUS-167R5/run.py read-only with HERE/VERSION switched to R5R2;
local letter_runtime wrapper fixes only selfcheck candidate forms.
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
_module = types.ModuleType('_nexus167r5r2_runner')
_module.__file__ = str(HERE / 'run.py')
exec(compile(_source, str(HERE / 'run.py'), 'exec'), _module.__dict__)
_module.VERSION = 'NEXUS-167R5R2'

if __name__ == '__main__':
    raise SystemExit(_module.main())
