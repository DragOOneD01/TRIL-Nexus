"""NEXUS-167R5R4 owner entry: fresh fix wrapper for NEXUS-167R5.

Executes NEXUS-167R5/run.py read-only with:
- missing `--fit-dir` CLI argument restored (from R5R3 fix);
- local exams167r5 wrapper fixing L1 prediction normalization and L2 gold
  position recomputation;
- R5R2 corrected letter_runtime selfcheck wrapper and R5 runtime/exams.
"""

import sys
import types
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _entry in (str(HERE), str(ROOT / 'NEXUS-167R5R2'),
               str(ROOT / 'NEXUS-167R5'), str(ROOT)):
    if _entry in sys.path:
        sys.path.remove(_entry)
for _entry in (str(ROOT), str(ROOT / 'NEXUS-167R5'),
               str(ROOT / 'NEXUS-167R5R2'), str(HERE)):
    sys.path.insert(0, _entry)

_source = (ROOT / 'NEXUS-167R5' / 'run.py').read_text(encoding='utf-8')
_old = "    parser.add_argument('--seed', type=int, default=167500)"
_new = ("    parser.add_argument('--seed', type=int, default=167500)\n"
        "    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)")
if _source.count(_old) != 1:
    raise RuntimeError('NEXUS-167R5R4 fit-dir fix target not found exactly once')
_source = _source.replace(_old, _new)

_module = types.ModuleType('_nexus167r5r4_runner')
_module.__file__ = str(HERE / 'run.py')
exec(compile(_source, str(HERE / 'run.py'), 'exec'), _module.__dict__)
_module.VERSION = 'NEXUS-167R5R4'

if __name__ == '__main__':
    raise SystemExit(_module.main())
