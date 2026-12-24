"""Frozen cartography, R3 checkpoint re-assessment and historical replay."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys

import torch

from bridge081 import ROOT, execute, group, inventory_plan, relation_trial, write
import nexus019r1 as geometry

R3 = ROOT / 'NEXUS-080-C-R3/runs/1797714700931871500'


def cartography(cognitive, folder, args, report):
    rt = cognitive.rt
    a, b, c, d = rt.r9.SYMBOLS[:4]
    graph = ((a, b), (b, c), (d, b))
    variants = [
        ('original', graph, a, 'forward', c),
        ('reordered-premises', tuple(reversed(graph)), a, 'forward', c),
        ('minimal-source', graph, d, 'forward', c),
        ('direction', graph, c, 'inverse', None),
        ('minimal-destination', ((a, b), (b, d), (c, b)), a, 'forward', d),
    ]
    rows = []
    logits = []
    for name, edges, start, direction, expected in variants:
        query = geometry.native(edges, start, direction, 2)
        with torch.no_grad():
            end, hops = rt.r9.r6.rollout(rt.r6, [query], rt.d, rt.arm)
        final = end[0].detach().cpu()
        logits.append(final)
        rows.append(dict(id=name, edges=edges, start=start, direction=direction, expected=expected,
                         prediction=chr(int(final.argmax())), hop_argmax=[chr(int(x)) for x in hops[0].argmax(-1)]))
    for row, vector in zip(rows, logits):
        row['native_distance_from_anchor_l2'] = float((vector - logits[0]).norm())
    bank = geometry.encode(rt.r6, [(a,b), (b,a), (a,c), (d,b)], rt.d, 4)['last']
    geometry_distances = {f'{x}{y}': float((hidden - bank[(a,b)]).norm()) for (x,y), hidden in bank.items()}
    plan = inventory_plan([group('Ari', 'bolts', 8), group('Mia', 'pins', 11)],
                          [dict(op='sub', target=0, quantity=3, after=[],
                                guard=dict(left=1, op='>', threshold=9))], after=1)
    control = deepcopy(plan)
    control['groups'].reverse()
    control['query']['targets'] = [1]
    control['events'][0]['target'] = 1
    control['events'][0]['guard']['left'] = 0
    cases = [('base', plan), ('slots-reordered', control)]
    for axis, keys, value in [
        ('entity', ('groups',0,'entity'), 'Sami'),
        ('property', ('groups',0,'item'), 'rivets'),
        ('quantity', ('groups',0,'quantity'), 9),
        ('condition', ('events',0,'guard','threshold'), 12),
        ('goal', ('query','after'), 0),
    ]:
        alt = deepcopy(plan)
        target = alt
        for key in keys[:-1]:
            target = target[key]
        target[keys[-1]] = value
        cases.append((axis, alt))
    outcomes = [dict(id=name, plan=task, native=cognitive.run(task)) for name, task in cases]
    observed = [row['native'].get('answer') for row in outcomes]
    relations = [relation_trial(cognitive, 'Ari', 'Mia'), relation_trial(cognitive, 'Mia', 'Ari')]
    public = [('@stock', 'Ari', 'bolts', 8, True)]
    independent = execute(cognitive, [('@count', 'Ari', 'bolts')], public)
    write(folder/'native_cartography.json', dict(r6=rows, r6_edge_activation_distances=geometry_distances,
                                              inventory=outcomes, relations=relations,
                                              independently_composed_query=independent))
    report.update(status='MEASURED', native_inventory=dict(observed=observed, expected=[5,5,5,5,6,8,8]),
                  relation_role_distinguished=relations[0]['graph'] != relations[1]['graph'],
                  edge_order_invariance=rows[0]['prediction'] == rows[1]['prediction'],
                  expected_edges_correct=sum(row['expected'] == row['prediction'] for row in rows
                                             if row['expected'] is not None))


def reassess(cognitive, folder, args, report):
    import experiment as original
    public = json.loads((R3/'sealed_public_exam.json').read_text(encoding='utf-8'))
    model = original.model_for(cognitive)
    rows = []
    for training in ('supervised', 'grounded'):
        for step in (1, 192):
            path = R3 / f'{training}_step_{step:04d}.pt'
            state = torch.load(path, map_location='cpu', weights_only=True)
            if (state['version'], state['arm'], state['step']) != ('NEXUS-080-C-R3', training, step):
                raise ValueError(f'Unexpected R3 checkpoint metadata {path}')
            model.load_state_dict(state['model'])
            model.eval()
            arm = f'{training}-{step:04d}-integrated'
            print('R3 frozen checkpoint', arm, flush=True)
            for request in public:
                output = original.infer(model, cognitive, request['text'], use_memory=True, feedback='on')
                rows.append(dict(id=request['id'], arm=arm, output=output))
    write(folder/'sealed_r3_predictions.json', rows)
    private = json.loads((R3/'grader_only.json').read_text(encoding='utf-8'))
    grade = original.grade_sealed(cognitive, private, rows)
    write(folder/'sealed_r3_grades.json', grade)
    report.update(status='MEASURED', original_run=str(R3), total_cases=len(public), reassessment=grade['counts'])


def retention(cognitive, folder, args, report):
    import nexus076r2_validate
    native = {'retention': {}}
    nexus076r2_validate.retain(cognitive.engine.core, folder, native)
    write(folder/'official_native_retention.json', native)
    commands = [('078','NEXUS-078/run.py',['--mechanism-only']),
                ('079','NEXUS-079/run.py',['--mechanism-only']),
                ('080-A/B','NEXUS-080/run.py',['--mechanism-only']),
                ('080-C','NEXUS-080-C/run.py',['--mode','pilot'])]
    suites = {}
    for name, stage, flags in commands:
        command = [sys.executable,'-B',str(ROOT/stage),'--device',args.device,*flags]
        print('Retention', name, flush=True)
        try:
            completed = subprocess.run(command, cwd=ROOT, capture_output=True, encoding='utf-8',
                                       errors='replace', timeout=1200)
        except subprocess.TimeoutExpired:
            suites[name] = dict(status='TIMEOUT', command=command)
            continue
        log = name.replace('/', '-')
        with (folder/f'retention-{log}.log').open('x',encoding='utf-8') as fp:
            fp.write(completed.stdout + completed.stderr)
        candidates = [Path(line.split(' ',1)[1])/'summary.json' for line in completed.stdout.splitlines()
                      if line.startswith(('PARTIAL ', 'PASS ', 'FAIL ', 'BLOCKED ')) and ':\\' in line]
        saved = next((p for p in reversed(candidates) if p.is_file()), None)
        suites[name] = dict(command=command, returncode=completed.returncode, report=str(saved) if saved else None)
        if saved:
            saved_data = json.loads(saved.read_text(encoding='utf-8'))
            write(folder/f'retention-{log}.json', saved_data)
            suites[name]['historical_status'] = saved_data.get('status')
    report.update(status='MEASURED', native_retention=native.get('retention', native),
                  suites=suites, unresolved_historical='P6 remains reported separately in native retention')
