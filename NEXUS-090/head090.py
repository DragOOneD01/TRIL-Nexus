"""Small residual role-pointer head over frozen occurrence states."""

import torch
from torch import nn
from torch.nn import functional as F
from history090 import ROLES


RI={role:i for i,role in enumerate(ROLES)}
OPS=('init','add','sub','move','amend','current','initial','edge')
OI={op:i for i,op in enumerate(OPS)}
SIGNALS=3*len(ROLES)+3


class RecoveryHead(nn.Module):
    def __init__(self,width,hidden=96):
        super().__init__()
        self.encoder=nn.Linear(width,hidden)
        self.evidence=nn.Linear(SIGNALS,hidden)
        self.operation=nn.Embedding(len(OPS),hidden)
        self.attention=nn.TransformerEncoderLayer(hidden,4,hidden*2,dropout=0.,
                                                   batch_first=True,norm_first=True)
        self.output=nn.Sequential(nn.LayerNorm(hidden),nn.Linear(hidden,len(ROLES)))

    def forward(self,states,evidence,op,padding=None):
        x=self.encoder(states)+self.evidence(evidence)+self.operation(op).unsqueeze(1)
        return self.output(self.attention(x,src_key_padding_mask=padding))


def features(tokens, lexical, observed, preserved, lexical_positions, session, unmatched,device):
    result=torch.zeros((len(tokens),SIGNALS),device=device)
    n=len(ROLES)
    for i,token in enumerate(tokens):
        term=token.casefold()
        for role in lexical.get(term,()):
            result[i,RI[role]]=1.
        result[i,3*n]=float(i in lexical_positions)
        result[i,3*n+1]=float(term in session)
        result[i,3*n+2]=float(i in unmatched)
    for role,position in observed.items():
        if role in RI and position is not None:
            result[position,n+RI[role]]=1.
    for role,position in preserved.items():
        if role in RI and position is not None:
            result[position,2*n+RI[role]]=1.
    return result


def prepared(group,lexical,rng,device,perturb=True):
    maximum=max(len(row['tokens']) for row in group)
    width=group[0]['contextual'].shape[-1]
    states=torch.zeros((len(group),maximum,width),device=device)
    evidence=torch.zeros((len(group),maximum,SIGNALS),device=device)
    target=torch.full((len(group),len(ROLES)),-100,dtype=torch.long,device=device)
    false=torch.full_like(target,-100)
    padding=torch.ones((len(group),maximum),dtype=torch.bool,device=device)
    ops=[]
    for b,row in enumerate(group):
        tokens=row['tokens']
        truth=row['bindings']
        positions=set(truth.values())
        hints=dict(truth)
        tested=list(truth)
        rng.shuffle(tested)
        keep=tested[:len(tested)//3]
        edit=[role for role in tested if role not in keep]
        if len(edit)>1:
            offset=1
            for i,role in enumerate(edit):
                hints[role]=truth[edit[(i+offset)%len(edit)]]
        elif edit:
            rivals=[i for i in range(len(tokens)) if i!=truth[edit[0]]]
            hints[edit[0]]=rng.choice(rivals)
        if perturb and rng.random()<.30 and edit:
            hints.pop(rng.choice(edit),None)
        stable={role:truth[role] for role in keep}
        size=len(tokens)
        z=features(tokens,lexical,hints,stable,set(range(size))-positions,(),positions-set(stable.values()),device)
        states[b,:size]=row['contextual']
        evidence[b,:size]=z
        padding[b,:size]=False
        ops.append(OI[row['op']])
        for role in edit:
            p=truth[role]
            target[b,RI[role]]=p
            if role in hints and hints[role]!=p:
                false[b,RI[role]]=hints[role]
    return states,evidence,torch.tensor(ops,dtype=torch.long,device=device),padding,target,false


def losses(logits,padding,target,false):
    pointer=logits.transpose(1,2).masked_fill(padding[:,None,:],-1e4)
    loss=F.cross_entropy(pointer.reshape(-1,pointer.shape[-1]),target.flatten(),ignore_index=-100)
    has_foil=false>=0
    positive=pointer.gather(2,target.clamp(min=0).unsqueeze(-1)).squeeze(-1)
    negative=pointer.gather(2,false.clamp(min=0).unsqueeze(-1)).squeeze(-1)
    contrast=(F.relu(.40-positive+negative)*has_foil).sum()/has_foil.sum().clamp(min=1)
    return loss,contrast,pointer
