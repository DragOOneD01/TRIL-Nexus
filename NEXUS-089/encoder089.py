"""Occurrence graph head over frozen, ordered Academy representations."""

import torch
from torch import nn
from torch.nn import functional as F


NODES=('none','entity','item','attribute','quantity')
EDGES=('none','attribute','quantity','owns','contains','route','transfer_source','transfer_destination')
NT={n:i for i,n in enumerate(NODES)}
ET={e:i for i,e in enumerate(EDGES)}
ENDPOINTS={'attribute':('attribute','item'),'quantity':('quantity','item'),
           'owns':('entity','item'),'contains':('entity','item'),'route':('entity','entity'),
           'transfer_source':('entity','item'),'transfer_destination':('entity','item')}
DIRECTED={x for x in EDGES if x not in ('none','attribute','quantity')}


class GraphEncoder(nn.Module):
    def __init__(self,width,layers=3,dim=128):
        super().__init__()
        self.input=nn.Linear(width,dim)
        self.position=nn.Embedding(40,dim)
        self.context=nn.ModuleList(nn.TransformerEncoderLayer(
            dim,4,dim*4,dropout=0.,batch_first=True,norm_first=True) for _ in range(layers))
        self.normal=nn.LayerNorm(dim)
        self.nodes=nn.Linear(dim,len(NODES))
        self.source=nn.Linear(dim,dim)
        self.destination=nn.Linear(dim,dim)
        self.slots=nn.Linear(dim,dim)
        self.links=nn.Linear(dim,len(EDGES))
        self.native=nn.Linear(dim,128)

    def forward(self,features,pad):
        x=self.input(features)+self.position(torch.arange(features.shape[1],device=features.device))
        for layer in self.context:
            x=layer(x,src_key_padding_mask=pad)
        x=self.normal(x)
        q=self.source(x).unsqueeze(2)
        k=self.destination(x).unsqueeze(1)
        pair=torch.tanh(self.slots(q+k+q*k))
        return dict(nodes=self.nodes(x),edges=self.links(pair),pair=pair,context=x)


def new_model(width,arm,seed,device):
    torch.manual_seed(seed)
    return GraphEncoder(width,layers=0 if arm=='L' else 3).to(device)


def batch(samples,channel,device):
    length=max(len(row['tokens']) for row in samples)
    width=samples[0][channel].shape[-1]
    x=torch.zeros((len(samples),length,width),device=device)
    padding=torch.ones((len(samples),length),dtype=torch.bool,device=device)
    for i,row in enumerate(samples):
        n=len(row['tokens'])
        x[i,:n]=row[channel]
        padding[i,:n]=False
    return x,padding


def graph_of(ref):
    ids={node['id']:node['position'] for node in ref['nodes']}
    return dict(nodes=sorted([n['position'],n['kind']] for n in ref['nodes']),
                edges=sorted([kind,ids[a],ids[b]] for kind,a,b in ref['edges']))


def targets(refs,pad):
    b,n=pad.shape
    y=torch.zeros((b,n),dtype=torch.long,device=pad.device)
    z=torch.zeros((b,n,n),dtype=torch.long,device=pad.device)
    for i,ref in enumerate(refs):
        graph=graph_of(ref)
        for at,kind in graph['nodes']:
            y[i,at]=NT[kind]
        for kind,a,b0 in graph['edges']:
            z[i,a,b0]=ET[kind]
    valid=~pad
    pairs=valid.unsqueeze(1)&valid.unsqueeze(2)&~torch.eye(n,dtype=torch.bool,device=pad.device)[None]
    return y,z,valid,pairs


def balanced(logits,y,valid):
    logits,y=logits[valid],y[valid]
    losses=F.cross_entropy(logits,y,reduction='none')
    fg=y!=0
    pos=losses[fg].sum()/fg.sum().clamp(min=1)
    neg=losses[~fg].sum()/(~fg).sum().clamp(min=1)
    return pos+.5*neg


def binding_loss(output,refs,pad):
    y,z,tokens,pairs=targets(refs,pad)
    return balanced(output['nodes'],y,tokens)+balanced(output['edges'],z,pairs)


def equivalence(output,refs):
    """Local positive graph alignment plus a matched, structural anti-collapse term."""
    groups={}
    for i,ref in enumerate(refs):
        groups.setdefault(ref['group'],{}).setdefault(ref['meaning'],[]).append((i,ref))
    terms=[]
    for group in groups.values():
        for lane in group.values():
            if len(lane)!=2:
                continue
            (i,a),(j,b)=lane
            apos={n['id']:n['position'] for n in a['nodes']}
            bpos={n['id']:n['position'] for n in b['nodes']}
            ids=sorted(set(apos)&set(bpos))
            left=[apos[k] for k in ids]
            right=[bpos[k] for k in ids]
            terms.append(F.smooth_l1_loss(output['context'][i,left],output['context'][j,right]))
            ap=[(apos[s],apos[d]) for _,s,d in a['edges']]
            bp=[(bpos[s],bpos[d]) for _,s,d in a['edges']]
            ea=output['edges'][i,[s for s,_ in ap],[d for _,d in ap]].softmax(-1)
            eb=output['edges'][j,[s for s,_ in bp],[d for _,d in bp]].softmax(-1)
            terms.append(F.smooth_l1_loss(ea,eb))
        if not (0 in group and 1 in group):
            continue
        # Quartets are generated in the same form order, so matched foils share form.
        for (i,a),(j,b) in zip(group[0],group[1],strict=True):
            apos={n['id']:n['position'] for n in a['nodes']}
            bpos={n['id']:n['position'] for n in b['nodes']}
            changed={tuple(edge) for edge in a['edges']}^{tuple(edge) for edge in b['edges']}
            ds=[]
            for _,s,d in sorted(changed):
                if s in apos and d in apos and s in bpos and d in bpos:
                    u=output['edges'][i,apos[s],apos[d]].softmax(-1)
                    v=output['edges'][j,bpos[s],bpos[d]].softmax(-1)
                    ds.append(.5*(u-v).abs().sum())
            if ds:
                terms.append(F.relu(.35-torch.stack(ds).mean()))
    return torch.stack(terms).mean() if terms else output['nodes'].sum()*0


def native_loss(model,output,prepared):
    if not prepared:
        return output['nodes'].sum()*0
    i,s,d,target=zip(*prepared,strict=True)
    f=model.native(output['pair'][list(i),list(s),list(d)])
    return F.smooth_l1_loss(f,torch.stack(target))


def magnitude(loss,parameters):
    grads=torch.autograd.grad(loss,parameters,retain_graph=True,allow_unused=True)
    parts=[grad.detach().square().sum() for grad in grads if grad is not None]
    return float(torch.stack(parts).sum().sqrt()) if parts else 0.


def decode(output,index,length):
    np,ni=output['nodes'][index,:length].softmax(-1).max(-1)
    ep,ei=output['edges'][index,:length,:length].softmax(-1).max(-1)
    node={i:NODES[k] for i,(p,k) in enumerate(zip(np.detach().cpu().tolist(),ni.cpu().tolist()))
          if k and p>=.50}
    cp=ep.detach().cpu(); ci=ei.cpu()
    edges,rejected=[],[]
    for u,v in ((u,v) for u in range(length) for v in range(length) if u!=v):
        kind=EDGES[int(ci[u,v])]
        confidence=float(cp[u,v])
        if kind=='none' or confidence<.55:
            continue
        if (node.get(u),node.get(v))!=ENDPOINTS[kind]:
            rejected.append(dict(edge=[kind,u,v],confidence=confidence,reason='native endpoint types disagree'))
        else:
            edges.append([kind,u,v])
    return dict(nodes=sorted([i,k] for i,k in node.items()),edges=sorted(edges),rejected=rejected)
