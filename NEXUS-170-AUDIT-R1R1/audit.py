"""NEXUS-170-AUDIT-R1R1 owner entry: syntax-fix wrapper for R1 audit.

Revision of NEXUS-170-AUDIT-R1 (not an edit of it). The base audit failed at
import with `SyntaxError: unterminated string literal` at line 545 because a
string was split across lines without closing before the newline. This wrapper
reads the base source read-only, applies a single in-memory source correction
to that string literal, compiles/executes it with fresh HERE/VERSION/TITLE
bound to NEXUS-170-AUDIT-R1R1, and runs the unchanged audit logic. Earlier
version/run artifacts remain untouched; no training/inference/network.
"""

import types
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BASE = ROOT / 'NEXUS-170-AUDIT-R1' / 'audit.py'
VERSION = 'NEXUS-170-AUDIT-R1R1'
TITLE = 'NEXUS-170-AUDIT-R1R1 — Cognitive Educational Interface Inventory'


def _load_base():
    source = BASE.read_text(encoding='utf-8')
    old_chunk = (
        "                   'hypothesis formulation/verification, feedback/contradiction/\n"
        "                   'recovery, persistence/isolation; complements '\n")
    new_chunk = (
        "                   'hypothesis formulation/verification, '\n"
        "                   'feedback/contradiction/recovery, persistence/isolation; complements '\n")
    if source.count(old_chunk) != 1:
        raise RuntimeError(
            'R1R1 syntax-fix target not found exactly once; refusing to run')
    source = source.replace(old_chunk, new_chunk, 1)
    module = types.ModuleType('_nexus170_audit_r1r1_base')
    module.__file__ = str(HERE / 'audit.py')
    exec(compile(source, str(HERE / 'audit.py'), 'exec'), module.__dict__)
    module.HERE = HERE
    module.ROOT = ROOT
    module.VERSION = VERSION
    module.TITLE = TITLE
    return module


def main():
    module = _load_base()
    return module.main()


if __name__ == '__main__':
    raise SystemExit(main())
