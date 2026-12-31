"""NEXUS-167R11R1 owner entry: fresh missing-import fix wrapper for R11.

Reads NEXUS-167R11/run.py read-only in memory, injects the missing
`import subprocess` (used by the cold-reload child), switches HERE/VERSION to
R11R1, and delegates to main(). No earlier file modified; all other R11
logic unchanged.
"""

import sys
import types
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _entry in (str(HERE), str(ROOT / 'NEXUS-167R11'), str(ROOT)):
    if _entry in sys.path:
        sys.path.remove(_entry)
for _entry in (str(ROOT), str(ROOT / 'NEXUS-167R11'), str(HERE)):
    sys.path.insert(0, _entry)

_source = (ROOT / 'NEXUS-167R11' / 'run.py').read_text(encoding='utf-8')
_old = 'import re\n'
_new = 'import re\nimport subprocess\n'
if _source.count(_old) != 1:
    raise RuntimeError(
        'NEXUS-167R11R1 subprocess-import fix target not found exactly once')
_source = _source.replace(_old, _new)

_module = types.ModuleType('_nexus167r11r1_runner')
_module.__file__ = str(HERE / 'run.py')
exec(compile(_source, str(HERE / 'run.py'), 'exec'), _module.__dict__)
_module.VERSION = 'NEXUS-167R11R1'

if __name__ == '__main__':
    raise SystemExit(_module.main())
