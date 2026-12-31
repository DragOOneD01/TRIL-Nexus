"""NEXUS-167R3R1 owner entry: fresh fix wrapper for NEXUS-167R3.

The delivered R3 runner is executed read-only with R3R1 HERE/VERSION; the R3
stage_l.py module is overridden by the R3R1 wrapper module (fixed selfcheck).
All Stage-L diagnostic logic and the hard no-W/P/C boundary remain unchanged.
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
_module = types.ModuleType('_nexus167r3r1_runner')
_module.__file__ = str(HERE / 'run.py')
exec(compile(_source, str(HERE / 'run.py'), 'exec'), _module.__dict__)
_module.VERSION = 'NEXUS-167R3R1'

if __name__ == '__main__':
    raise SystemExit(_module.main())
