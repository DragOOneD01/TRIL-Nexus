"""NEXUS-147B-2R1 owner entry: rerun B2 with R1 gateway pacing/retry fix.

No metric was changed. R1 supplies fixed local gateway147b2.py (bounded per-host
pacing + retry on HTTP 429/503 honoring Retry-After) and fixes a report-only
display bug (T2 dev eval was shown as null). All other B2 modules are reused
read-only from NEXUS-147B-2 via sys.path. Fresh output required.
"""

import importlib.util
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

# Load the fixed gateway first and cache it in sys.modules before importing the
# B2 runner (which imports gateway147b2).
import gateway147b2  # noqa: F401

_B2 = ROOT / 'NEXUS-147B-2' / 'run.py'
_spec = importlib.util.spec_from_file_location('_nexus147b2_runner', _B2)
_b2 = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _b2
_spec.loader.exec_module(_b2)

_b2.VERSION = 'NEXUS-147B-2R1'
_b2.HERE = HERE

_orig_report = _b2.report


def _report(folder, data):
    data2 = dict(data)
    t2 = data2.get('t2')
    if isinstance(t2, dict) and 'dev_eval' not in t2:
        t2copy = dict(t2)
        t2copy['dev_eval'] = t2copy.get('dev')
        data2['t2'] = t2copy
    return _orig_report(folder, data2)


_b2.report = _report


def main():
    return _b2.main()


if __name__ == '__main__':
    raise SystemExit(main())
