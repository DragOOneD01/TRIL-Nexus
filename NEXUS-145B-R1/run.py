"""NEXUS-145B-R1 owner entry: fix expected-status fields in probes.

R1 fix: NEXUS-145B stage `expected_status` used `category_resolved` while the
actual `status` field is the surface-resolution status (`partial`,
`resolved_unique`, `effect_resolved`) and category identity is checked
separately in `category_status`/`category`. All runtime behavior/outcomes were
already correct (category/effects/surfaces/commit/retraction/query/cold-reload
gates all passed). R1 supplies corrected probes145b expected_status values and
reuses NEXUS-145B harness/runner modules read-only.

Not NEXUS-144; natural-language line version NEXUS-145B-R1; no training,
no external LLM, no internet; historical artifacts read-only; promotion NONE.
"""

import importlib.util
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

_R0 = ROOT / 'NEXUS-145B' / 'run.py'
_spec = importlib.util.spec_from_file_location('_nexus145b_runner', _R0)
_runner = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _runner
_spec.loader.exec_module(_runner)

_runner.VERSION = 'NEXUS-145B-R1'
_runner.HERE = HERE
_runner.REUSED_FILES = tuple(_runner.REUSED_FILES) + (
    ROOT / 'NEXUS-145B' / 'harness145b.py',
)

if __name__ == '__main__':
    raise SystemExit(_runner.main())
