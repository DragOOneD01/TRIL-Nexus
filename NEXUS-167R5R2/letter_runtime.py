"""NEXUS-167R5R2 letter_runtime wrapper: fixes selfcheck fixture only.

R5 runtime logic is preserved read-only. The R5R1 selfcheck fixture proposed
candidate ['a','g'] where 'g' was never taught, so reconstruct correctly failed
closed with unknown_candidate_form. R5R2 uses only taught forms ('a','t') in
the fixture; no runtime/exam behavior changes.
"""

import importlib.util
from pathlib import Path

_legacy_path = (
    Path(__file__).resolve().parent.parent / 'NEXUS-167R5' / 'letter_runtime.py')
_spec = importlib.util.spec_from_file_location(
    '_nexus167r5_legacy_letter_runtime_r2', _legacy_path)
_legacy = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_legacy)

for _name in dir(_legacy):
    if not _name.startswith('__'):
        globals()[_name] = getattr(_legacy, _name)


def selfcheck():
    space = LetterConceptSpace()
    space.acquire('a', 0)
    space.acquire('A', 0)
    conflict = space.acquire('a', 1)
    space.acquire('t', 19)
    binder = PositionBinder()
    composer = OrderComposer()
    memory = OrthographicMemory()
    runtime = LetterRuntime(space, binder, composer, memory)
    taught = memory.teach('m1', space, ['a', 't'])
    predictions = runtime.predict(dict(
        L1_identity=[dict(id='i1', form='A')],
        L1_discrimination=[dict(id='d1', form_a='a', form_b='A')],
        L2_binding=[dict(id='b1', type='positions_of',
                         sequence=['a', 't'], query_form='t')],
        L3_composition=[dict(id='c1', type='compose',
                             sequence=['a', 't'], operation='reverse')],
        L4_memory=dict(
            recall=[dict(id='r1', seq_id='m1')],
            reconstruct=[dict(id='q1', partial=['a', None],
                              candidates=[['a', 't'], ['t', 't']])],
            verify_repair=[dict(id='v1', observed=['a', 't'],
                                candidates=[['a', 't'], ['t', 't']])])))
    checks = dict(
        association_resolved=bool(predictions['i1'] ==
                                  dict(status='ok', concept=0)),
        discrimination_case=bool(predictions['d1'] ==
                                 dict(status='ok', same=True)),
        conflict_fail_closed=bool(conflict.get('status') == 'conflict'
                                  and space.resolve('a') == 0),
        position_binding=bool(
            predictions['L2_binding']['b1'] ==
            dict(status='ok', positions=[2])),
        composition=bool(
            predictions['L3_composition']['c1'] ==
            dict(status='ok', sequence=[19, 0])),
        memory_recall=bool(
            predictions['L4_memory']['recall']['r1']['status'] == 'ok'),
        reconstruction=bool(
            predictions['L4_memory']['reconstruct']['q1']
            == dict(status='ok', sequence=[0, 19])),
        verify=bool(
            predictions['L4_memory']['verify_repair']['v1']
            == dict(status='ok', verification='valid', sequence=[0, 19])),
        taught=bool(taught.get('status') == 'ok'),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
