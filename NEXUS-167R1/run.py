"""NEXUS-167R1 owner entry: fresh fix wrapper for NEXUS-167.

Fixes the import-time NameError in delivered NEXUS-167/run.py
(`Path(curriculum153cr3...)` after importing `curriculum153cr3 as curriculum`).
The delivered NEXUS-167 source is read and compiled in memory with only that
one check corrected; no earlier file is modified. HERE/VERSION are switched to
the fresh R1 folder so all outputs, cold-reload child and source ZIP use R1.
"""

import sys
import types
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _entry in (str(ROOT / 'NEXUS-167'), str(ROOT), str(HERE)):
    if _entry in sys.path:
        sys.path.remove(_entry)
for _entry in (str(ROOT / 'NEXUS-167'), str(ROOT), str(HERE)):
    sys.path.insert(0, _entry)

_source_path = ROOT / 'NEXUS-167' / 'run.py'
_source = _source_path.read_text(encoding='utf-8')
_old_check = (
    "if Path(curriculum153cr3.__file__).resolve().parent.name != "
    "'NEXUS-153CR3R1':")
_new_check = (
    "if Path(curriculum.__file__).resolve().parent.name != "
    "'NEXUS-153CR3R1':")
if _source.count(_old_check) != 1:
    raise RuntimeError('NEXUS-167 fix target not found exactly once')

_module = types.ModuleType('_nexus167r1_runner')
_module.__file__ = str(HERE / 'run.py')
exec(compile(_source.replace(_old_check, _new_check),
             str(HERE / 'run.py'), 'exec'), _module.__dict__)
_module.VERSION = 'NEXUS-167R1'

if __name__ == '__main__':
    raise SystemExit(_module.main())
