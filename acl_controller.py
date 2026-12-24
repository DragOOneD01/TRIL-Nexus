"""Transactional microcycle controller. Dev-only, no exam input, no learned policy.
Restores model(s), AdamW state, and random streams before retrying.
"""
import copy
from dataclasses import dataclass
import torch
from nexus.checkpoint import capture_rng, restore_rng

def cpu_tree(x):
    if torch.is_tensor(x):return x.detach().cpu().clone()
    if isinstance(x,dict):return {k:cpu_tree(v) for k,v in x.items()}
    if isinstance(x,list):return [cpu_tree(v) for v in x]
    if isinstance(x,tuple):return tuple(cpu_tree(v) for v in x)
    return copy.deepcopy(x)

def capture(models,opt,rng,device):
    return dict(models=[cpu_tree(m.state_dict()) for m in models],optimizer=cpu_tree(opt.state_dict()),rng=cpu_tree(capture_rng(rng,device)))

def restore(s,models,opt,rng,device):
    for m,sd in zip(models,s['models']):m.load_state_dict(sd);m.zero_grad(set_to_none=True)
    opt.load_state_dict(copy.deepcopy(s['optimizer']));restore_rng(s['rng'],rng,device)

def identical(a,b):
    if torch.is_tensor(a):return torch.is_tensor(b) and torch.equal(a,b)
    if isinstance(a,dict):return a.keys()==b.keys() and all(identical(a[k],b[k]) for k in a)
    if isinstance(a,(tuple,list)):return len(a)==len(b) and all(identical(x,y) for x,y in zip(a,b))
    return a==b

def reasons(anchor,candidate,initial_usage):
    r=[]
    if candidate['retention']['lost'] or candidate['retention']['legacy_lost']:r.append('retention')
    if candidate['accuracy'] < anchor['accuracy']-.01-1e-10:r.append('accuracy')
    if candidate['roles'] < anchor['roles']-.03-1e-10:r.append('roles')
    if any(n<max(8,int(.4*b)) for n,b in zip(candidate['code_usage'],initial_usage) if b):r.append('code_usage')
    return r

@dataclass
class Policy:
    lr:float=.0002
    replay:float=1.
    consecutive:int=0
    def reject(self,why):
        self.lr=max(1e-6,self.lr*.5)
        if 'retention' in why:self.replay=min(4.,self.replay*1.5)
        self.consecutive+=1
    def accept(self):self.consecutive=0
    def apply(self,opt):
        for g in opt.param_groups:g['lr']=self.lr
