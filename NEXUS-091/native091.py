"""Verify independently authored objectives with the historical native contracts."""

import importlib.util
import os
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
R1 = ROOT / 'NEXUS-090R1'
FIT = R1 / 'runs/train-1797877679021601600'


def setup(device):
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
    sys.path.insert(1, str(R1))
    spec = importlib.util.spec_from_file_location('nexus091_verified_frontier', R1 / 'run.py')
    release = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(release)
    release.verify_sources()
    core, base, lexical, family = release.setup(device)
    head = release.old.load_head(core, FIT)
    release.attach(core, base, lexical, family, head, 'C')
    return release, core, base, lexical, family, head


def grounding(core, world):
    target = world['target']
    if 'frames' in target:
        if target['frames'] == [['@unknown']]:
            epi = core.native.parent.epistemic
            possible = [i % 2 for i in range(8)]
            public = dict(n=[.5]*3, b=[.5]*3, preds=possible, wp=[possible]*3,
                          cards=[dict(certified=False, accuracy=.5)]*3)
            compatible = epi.allowed(public, {})
            posterior = epi.neural(core.engine.verifier, public, {}, core.rt.d)
            verdict = epi.consensus(public, compatible)
            return dict(status='ABSTAIN_VERIFIED' if verdict == epi.ABSTAIN and len(compatible) > 1 else 'FAILED',
                        compatible=compatible, posterior=posterior, verdict=verdict)
        return dict(status='REPRESENTATION_ONLY', reason='081 identity frame; no external class evidence')
    operations = [{k: v.casefold() if isinstance(v, str) else v for k, v in op.items()}
                  for op in target['operations']]
    background = [{k: v.casefold() if isinstance(v, str) else v for k, v in op.items()}
                  for op in world['background']]
    kind = operations[0]['op']
    if kind == 'edge':
        names = [operations[0]['source'], operations[0]['destination']]
        native, receipt = core.native.execute(names, dict(edges=[[0, 1]], query=[0, 1, 1], complete=True))
        return dict(status='NATIVE_VERIFIED' if native.get('status') == 'ANSWER' and native.get('distance') == 1
                    else 'FAILED', native=native, trace=receipt)
    if kind in ('attribute_query', 'negated_init'):
        return dict(status='REPRESENTATION_ONLY', reason=f'088 evidence-only contract {kind}')
    trial = core.try_native(operations, background, True)
    dispatch = core.explore([trial])
    native = trial.get('native', {})
    return dict(status='NATIVE_VERIFIED' if native.get('status') == 'EXECUTED' else 'FAILED',
                native=native, dispatch=dispatch, issue=trial.get('issue'))
