"""Atomic local checkpoints; full optimizer and RNG state, no external artifacts."""
import os, json, random, hashlib
from pathlib import Path
import torch

ROOT=Path(__file__).resolve().parents[1]

def source_hashes():
    paths=sorted((ROOT/'nexus').glob('*.py'))+[ROOT/'train.py',ROOT/'evaluate.py']
    return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}

def file_hash(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()

def write_json(path,obj):
    path=Path(path); tmp=path.with_suffix(path.suffix+'.tmp')
    with tmp.open('w',encoding='utf-8') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False); f.flush(); os.fsync(f.fileno())
    os.replace(tmp,path)

def save(path,state):
    path=Path(path); tmp=path.with_suffix('.pt.tmp')
    with tmp.open('wb') as f:
        torch.save(state,f); f.flush(); os.fsync(f.fileno())
    os.replace(tmp,path)

def load(path):
    return torch.load(path,map_location='cpu',weights_only=True)

def capture_rng(sampler,device):
    return {'python':random.getstate(),'sampler':sampler.getstate(),'torch':torch.get_rng_state(),
            'cuda':torch.cuda.get_rng_state(device) if device.type=='cuda' else None}

def restore_rng(state,sampler,device):
    random.setstate(state['python']); sampler.setstate(state['sampler']); torch.set_rng_state(state['torch'])
    if device.type=='cuda': torch.cuda.set_rng_state(state['cuda'],device)

def latest(run):
    paths=sorted(Path(run).glob('step_*.pt'))
    if not paths: raise FileNotFoundError('No complete checkpoint')
    return paths[-1]
