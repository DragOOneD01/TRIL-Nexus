"""Reproduce the 081 crash and check repair wiring with stubbed neural I/O."""
from types import SimpleNamespace
from unittest.mock import patch

import torch

import bridge081 as bridge
import nexus009 as native


def main():
    source, terminal, relay = native.SYMBOLS[:3]
    verifier_calls = []

    def stub_propose(_core, jobs, _device, _batch):
        return [
            [native.IDX[next(v for u, v in row.graph if u == start)]]
            for row, _step, start in jobs
        ]

    def stub_verify(_verifier, jobs, candidates, _device, _batch):
        results = []
        for (row, step, start), choices in zip(jobs, candidates):
            verifier_calls.append((len(row.operations), step, start, tuple(choices)))
            results.append([8. if (start, native.SYMBOLS[i]) in row.graph else -8. for i in choices])
        return results

    def stub_rollout(model, rows, _device, _arm):
        assert rows[0].hops == 2
        for _ in range(3):
            model.blocks[0](torch.zeros((1, 5, 4)))
        logits = torch.zeros((1, 2, 128))
        logits[0, 0, ord(source)] = 7.  # Invalid first step deliberately exercises repair.
        logits[0, 1, ord(terminal)] = 7.
        return logits[:, -1], logits

    model = SimpleNamespace(blocks=torch.nn.ModuleList([torch.nn.Identity()]),
                            token=torch.nn.Embedding(128, 4), position=torch.nn.Embedding(5, 4))
    runtime = SimpleNamespace(r9=native, models={'core': None, 'verifier': None},
                              a=SimpleNamespace(seed=0, batch=4), d=torch.device('cpu'),
                              vth=0., arm='soft_corrupt', r6=model)
    composer = SimpleNamespace(paths=lambda *_: ([{'distance': 2}], 1))
    cognitive = SimpleNamespace(rt=runtime, engine=SimpleNamespace(core=SimpleNamespace(composer=composer)))
    with (patch.object(native, 'propose', stub_propose), patch.object(native, 'verify', stub_verify),
          patch.object(native.r6, 'rollout', stub_rollout)):
        with patch.object(bridge, 'replace', lambda original, **_: original):
            try:
                bridge.relation_trial(cognitive, 'Ari', 'Mia', recurrence=True)
            except ValueError as exc:
                assert str(exc) == 'bad initial traces'
            else:
                raise AssertionError('The original contract error was not reproduced')

        for feedback in (True, False):
            verifier_calls.clear()
            result = bridge.relation_trial(cognitive, 'Ari', 'Mia', recurrence=True, verified_feedback=feedback)
            assert [(length, step, start) for length, step, start, _ in verifier_calls] == [
                (2, 0, source), (2, 1, relay), (1, 0, source), (1, 0, source), (1, 0, relay)
            ]
            assert verifier_calls[-1][3] == (native.IDX[terminal],)
            assert result['status'] == 'VERIFIED'
            trace = result['r6']
            assert trace['accepted'] and trace['verified_hop'] == relay
            assert trace['reinjected_mass'] == (1. if feedback else trace['base_mass'])
            assert len(trace['input_state_hashes']) == 2
    print('Original error reproduced; native repair and both feedback modes passed the wiring check.')


if __name__ == '__main__':
    main()
