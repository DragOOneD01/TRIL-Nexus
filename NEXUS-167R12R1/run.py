"""NEXUS-167R12R1 owner entry: R12 discovery with NEXUS-120 path fix.

Revision of NEXUS-167R12 (not an edit of it): reuses the NEXUS-167R12
runtime/exams/controls and base entry read-only, but adds the missing
NEXUS-120 sys.path entry required by the frozen HRL selector dependency chain
(relational128 -> relational127 -> structural126 -> synth120). All outputs use
fresh NEXUS-167R12R1 paths; NEXUS-167R12 source and run folder remain
untouched. No training/network/external LLM; promotion NONE.
"""

import importlib.util
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BASE_RUN = ROOT / 'NEXUS-167R12' / 'run.py'
MISSING_DEP = ROOT / 'NEXUS-120'

for entry in (str(MISSING_DEP), str(ROOT / 'NEXUS-167R12')):
    if entry not in sys.path:
        sys.path.insert(0, entry)


def _load_base():
    spec = importlib.util.spec_from_file_location(
        '_nexus167r12r1_base_run', BASE_RUN)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # The base entry computes HERE from its own __file__; rebind it to this
    # fresh version directory so output validation, cold-reload child,
    # manifest and results.zip all stay under NEXUS-167R12R1.
    module.HERE = HERE
    module.ROOT = ROOT
    module.VERSION = 'NEXUS-167R12R1'
    return module


def main():
    if str(MISSING_DEP) not in sys.path:
        sys.path.insert(0, str(MISSING_DEP))
    base = _load_base()
    return base.main()


if __name__ == '__main__':
    raise SystemExit(main())
