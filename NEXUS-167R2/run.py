"""NEXUS-167R2 owner entry: fresh fix wrapper for NEXUS-167.

Fixes two startup blockers without editing earlier files:
1) delivered NEXUS-167/run.py referenced undefined curriculum153cr3 in its
   import check (fixed in memory to `curriculum`);
2) delivered 167 curriculum selfcheck compared an all-ones probability fixture
   against a partial multi-label gold vector, making metrics_exact false;
   NEXUS-167R2/curriculum167.py reexports old curriculum logic and fixes only
   selfcheck; the run.py module check is corrected in memory to accept the R2
   wrapper module.
HERE/VERSION switch to the fresh R2 folder; all stage/Academy/control logic
remains the NEXUS-167 implementation.
"""

import sys
import types
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _entry in (str(HERE), str(ROOT / 'NEXUS-167'), str(ROOT)):
    if _entry in sys.path:
        sys.path.remove(_entry)
for _entry in (str(HERE), str(ROOT / 'NEXUS-167'), str(ROOT)):
    sys.path.insert(0, _entry)

_source_path = ROOT / 'NEXUS-167' / 'run.py'
_source = _source_path.read_text(encoding='utf-8')
_replacements = [
    ("if Path(curriculum153cr3.__file__).resolve().parent.name != "
     "'NEXUS-153CR3R1':",
     "if Path(curriculum.__file__).resolve().parent.name != "
     "'NEXUS-153CR3R1':"),
    ("if Path(curriculum167.__file__).resolve().parent.name != 'NEXUS-167':",
     "if Path(curriculum167.__file__).resolve().parent.name not in "
     "('NEXUS-167', 'NEXUS-167R2'):"),
]
for _old, _new in _replacements:
    if _source.count(_old) != 1:
        raise RuntimeError('NEXUS-167R2 fix target missing or ambiguous: '
                           + _old)
    _source = _source.replace(_old, _new)

_module = types.ModuleType('_nexus167r2_runner')
_module.__file__ = str(HERE / 'run.py')
exec(compile(_source, str(HERE / 'run.py'), 'exec'), _module.__dict__)
_module.VERSION = 'NEXUS-167R2'

if __name__ == '__main__':
    raise SystemExit(_module.main())
