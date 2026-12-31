"""NEXUS-166A-3R1 owner entry: fresh fix wrapper for NEXUS-166A-3.

Reuses the delivered NEXUS-166A-3 runner read-only via importlib import,
switches its probe builder to the R1 builder (only counterfactual world fixed
to <=4 native inventory groups), sets the new version/paths/imported-asset
hash list, and delegates to the same main.  No earlier file is modified.
"""

import importlib.util
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[1:1] = [str(HERE), str(ROOT)] + [
    str(ROOT / name) for name in (
        'NEXUS-166A-3', 'NEXUS-166A-2', 'NEXUS-166A-1')]

_spec = importlib.util.spec_from_file_location(
    '_nexus166a3r1_legacy_run', ROOT / 'NEXUS-166A-3' / 'run.py')
_legacy = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_legacy)

from probes166a3r1 import build_query_probes as _r1_build_query_probes

_legacy.HERE = HERE
_legacy.VERSION = 'NEXUS-166A-3R1'
_legacy.build_query_probes = _r1_build_query_probes
_legacy.IMPORTED_ASSETS = (
    ROOT / 'NEXUS-166A-1/probes166a.py',
    ROOT / 'NEXUS-166A-2/probes166a2.py',
    ROOT / 'NEXUS-166A-3/probes166a3.py',
    ROOT / 'NEXUS-166A-3/run.py',
    HERE / 'probes166a3r1.py',
)


if __name__ == '__main__':
    raise SystemExit(_legacy.main())
