"""NEXUS-167R5-AUDIT-R1 wrapper: fixes wrapper-symbol false positive.

The delivered audit AST-scanned NEXUS-167R2/curriculum167.py, which is a
runtime reexport wrapper around NEXUS-167/curriculum167.py, so concept_vector /
stage_subsets / word_type_split appeared statically missing. R1 audits the
actual definition file and expects the wrapper to define only selfcheck.
No other audit logic changed.
"""

import sys
import types
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _entry in (str(HERE), str(ROOT)):
    if _entry in sys.path:
        sys.path.remove(_entry)
for _entry in (str(HERE), str(ROOT)):
    sys.path.insert(0, _entry)

_source_path = ROOT / 'NEXUS-167R5-AUDIT' / 'audit.py'
_source = _source_path.read_text(encoding='utf-8')
_old = (
    "    ('NEXUS-167R2/curriculum167.py', '167 curriculum/concept labels',\n"
    "     ('concept_vector', 'stage_subsets', 'word_type_split')),")
_new = (
    "    ('NEXUS-167/curriculum167.py', '167 curriculum/concept labels',\n"
    "     ('concept_vector', 'stage_subsets', 'word_type_split')),\n"
    "    ('NEXUS-167R2/curriculum167.py', '167R2 fixed curriculum wrapper',\n"
    "     ('selfcheck',)),")
if _source.count(_old) != 1:
    raise RuntimeError('NEXUS-167R5-AUDIT-R1 target not found exactly once')
_source = _source.replace(_old, _new)

_module = types.ModuleType('_nexus167r5_audit_r1')
_module.__file__ = str(HERE / 'audit.py')
exec(compile(_source, str(HERE / 'audit.py'), 'exec'), _module.__dict__)
_module.VERSION = 'NEXUS-167R5-AUDIT-R1'

if __name__ == '__main__':
    raise SystemExit(_module.main())
