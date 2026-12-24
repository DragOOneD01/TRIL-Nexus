"""Read-only interactive console for the original R6 rollout; no training.
Structured input only. Output is a trace of measured activations and native tokens.
"""
import argparse
import re
import time
import zipfile
from dataclasses import asdict
from pathlib import Path
import torch
import nexus018 as cart
import nexus005r6 as r6
from nexus.checkpoint import file_hash, load

ROOT = Path(__file__).resolve().parent
EXAMPLES = [
    ('A>B B>C; start A; direction forward; hops 2', 'C'),
    ('A>C; start A; direction forward; hops 1', 'C'),
    ('A>B B>C C>D; start D; direction backward; hops 3', 'A'),
    ('A>B B>C C>D E>F; start A; direction forward; hops 3', 'D'),
]

def parse(line):
    parts = [x.strip() for x in line.split(';')]
    if len(parts) != 4:
        raise ValueError('Format: A>B B>C; start A; direction forward; hops 2')
    edge_text = re.sub(r'^edges\s*:?\s+', '', parts[0], flags=re.I).upper()
    edge_text = re.sub(r'\s*>\s*', '>', edge_text)
    edge_text = edge_text.replace(',', ' ')
    edges = []
    symbols = set(r6.r5.SYMBOLS)
    for item in edge_text.split():
        match = re.fullmatch(r'([A-Z])>([A-Z])', item)
        if not match or not set(match.groups()) <= symbols:
            raise ValueError('Each edge must be A>B, using symbols '+''.join(sorted(symbols)))
        edges.append(match.groups())
    if not 1 <= len(edges) <= 12:
        raise ValueError('Use 1 to 12 edges.')
    vals = {}
    for part in parts[1:]:
        match = re.fullmatch(r'(start|direction|hops)\s*[:=]?\s*(\w+)', part, re.I)
        if not match:
            raise ValueError('Expected start A; direction forward; hops 2')
        key, value = match.groups(); key = key.lower()
        if key in vals:
            raise ValueError('Repeated field: '+key)
        vals[key] = value
    if set(vals) != {'start','direction','hops'}:
        raise ValueError('start, direction and hops are required.')
    start = vals['start'].upper(); direction = vals['direction'].lower()
    if direction == 'backward': direction = 'inverse'
    if start not in symbols: raise ValueError('Invalid start symbol.')
    if direction not in ('forward','inverse'): raise ValueError('Use forward, inverse or backward.')
    try: hops = int(vals['hops'])
    except ValueError: raise ValueError('hops must be an integer from 1 to 6.') from None
    if not 1 <= hops <= 6: raise ValueError('hops must be from 1 to 6.')
    return r6.Input('interactive', tuple(edges), start, direction, hops, 'base')

@torch.no_grad()
def execute(model, device, arm, line):
    q = parse(line)
    t = cart.trace(model, q, device, arm)
    ref, stack = r6.rollout(model, [q], device, arm)
    if not torch.allclose(t['stack'], stack[0].cpu(), atol=2e-5, rtol=2e-5) or not torch.allclose(t['final'], ref[0].cpu(), atol=2e-5, rtol=2e-5):
        raise RuntimeError('Native rollout parity failure')
    return dict(input=line, public=asdict(q), trace=cart.decoded(t,q), text=cart.render(q,t), parity=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--device', choices=['auto','cpu','cuda'], default='cuda')
    p.add_argument('--checkpoint', type=Path, default=ROOT/'runs/NEXUS-005R6/soft_corrupt/selected.pt')
    p.add_argument('--smoke', action='store_true', help='Random weights; not a model-quality test.')
    p.add_argument('--no-console', action='store_true')
    a=p.parse_args(); d=r6.device_for(a.device); r6.setup(180077,d,threads=2)
    before=None
    if a.smoke:
        print('SMOKE: random weights, do not interpret predictions as trained results.',flush=True)
        m=r6.r3.HLR(r6.config(True)).to(d).eval(); arm='soft_corrupt'
    else:
        before=file_hash(a.checkpoint); cp=load(a.checkpoint); arm=cp['arm']
        if arm not in ('soft_corrupt','soft_deep','soft_final'): raise ValueError('Not a supported native soft-feedback checkpoint: '+str(arm))
        if a.checkpoint.resolve()==(ROOT/'runs/NEXUS-005R6/soft_corrupt/selected.pt').resolve():
            import nexus005r7 as r7
            if before!=r7.REF['checkpoint_sha256']: raise ValueError('Original R6 checkpoint hash mismatch')
        m=r6.r3.HLR(r6.GrowthConfig(**cp['config'])).to(d).eval();m.load_state_dict(cp['model'],strict=True); del cp
    m.requires_grad_(False); results=[]; demos=[]
    try:
        for line, expected in EXAMPLES:
            record=execute(m,d,arm,line); record['expected']=expected
            record['correct']=record['trace']['final']['token']==expected; demos.append(record)
            print('\n'+record['text']+'\nExpected: '+expected+'; '+('PASS' if record['correct'] else 'FAIL'),flush=True)
        if not a.no_console:
            print('\nEnter entire line: A>B B>C; start A; direction forward; hops 2')
            print('Lowercase allowed. backward = inverse. Type quit to save report.')
            print('Structured R6 trace, not free natural-language understanding.')
            while True:
                try: line=input('R6> ').strip()
                except (EOFError,KeyboardInterrupt): break
                if line.lower() in ('quit','exit'): break
                if not line: continue
                try:
                    record=execute(m,d,arm,line); results.append(record); print(record['text'],flush=True)
                except (ValueError,RuntimeError,AssertionError) as e:
                    print('Error: '+(str(e) or type(e).__name__),flush=True)
    finally:
        after=file_hash(a.checkpoint) if before else None
        if before!=after: raise RuntimeError('Checkpoint changed unexpectedly')
        tag=time.time_ns(); root=ROOT/'runs'/f'NEXUS-018-CONSOLE-{tag}'; root.mkdir(parents=True,exist_ok=False)
        cart.write(root/'summary.json',dict(experiment='NEXUS-018-CONSOLE',smoke=a.smoke,arm=arm,checkpoint=str(a.checkpoint),checkpoint_sha256_before=before,checkpoint_sha256_after=after,parameters_updated=0,demos_correct=sum(r['correct'] for r in demos),demos_total=len(demos),interactive_total=len(results),limitations=['Structured input only; explicit direction and hop count.','No learned natural-language decoder.','Single edge accepted but outside original R6 exam sizes.','Native tokens and attention weights are observables, not a complete explanation.']))
        cart.write(root/'demos.json',demos);cart.write(root/'interactive.json',results)
        zpath=root.parent/f'NEXUS-018-CONSOLE_report_{tag}.zip'
        with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
            for f in root.iterdir(): z.write(f,f.name)
            z.write(Path(__file__),'source/nexus018_console.py')
        print('REPORT',zpath,flush=True)

if __name__=='__main__': main()
