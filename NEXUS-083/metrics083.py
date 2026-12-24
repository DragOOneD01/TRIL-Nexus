"""Paired information probes. Inputs here never enter autonomous inference."""
from collections import defaultdict
from html import escape

import torch
from torch.nn import functional as F


def cosine(u,v):
    return float(F.cosine_similarity(u.float(),v.float(),dim=0))


def triads(rows,entries):
    groups=defaultdict(list)
    for row in rows:
        groups[row['triplet']].append(row)
    result={}
    for triple in groups.values():
        triple.sort(key=lambda r:r['view'])
        a,b,c=triple
        items=[entries.get(r['id'],{}) for r in triple]
        common=set.intersection(*(set(i) for i in items))
        for stage in common:
            states=[d[stage] for d in items]
            if len({s['width'] for s in states})!=1:
                continue
            methods={'global':[s['mean'] for s in states]}
            shared=set.intersection(*(set(s.get('roles',{})) for s in states))
            for role in sorted(shared):
                methods[role]=[s['roles'][role] for s in states]
            for label,vec in methods.items():
                positive,negative=cosine(vec[0],vec[1]),cosine(vec[0],vec[2])
                key=f"{a['split']}/{a['axis']}/{stage}/{label}"
                m=result.setdefault(key,dict(total=0,separated=0,margin_sum=0.))
                m['total']+=1
                m['separated']+=int(positive>negative)
                m['margin_sum']+=positive-negative
    for m in result.values():
        m['mean_margin']=m.pop('margin_sum')/m['total']
    return result


def gather(rows,entries,stage):
    found=[(row,entries.get(row['id'],{}).get(stage)) for row in rows]
    valid=[(r,x['mean'].float()) for r,x in found if x is not None]
    if len(valid)<3 or len({v.numel() for _,v in valid})!=1:
        return None,None
    return [r for r,_ in valid],torch.stack([v for _,v in valid])


def spectrum(matrix):
    centered=matrix-matrix.mean(0)
    energies=torch.linalg.svdvals(centered).square()
    den=energies.sum()
    if float(den)==0:
        return dict(effective_rank=0.,dispersion=0.,rows=len(matrix),width=matrix.shape[1])
    p=energies/den
    return dict(effective_rank=float(torch.exp(-torch.special.xlogy(p,p).sum())),
                dispersion=float(centered.std(0,unbiased=False).mean()),rows=len(matrix),width=matrix.shape[1])


def gram_alignment(x,y):
    # Linear CKA in sample space, different representation widths are allowed.
    x,y=[z-z.mean(0) for z in (x,y)]
    gx,gy=x@x.T,y@y.T
    cka=float((gx*gy).sum()/(gx.norm()*gy.norm()).clamp_min(1e-12))
    idx=torch.triu_indices(len(x),len(x),1)
    xx=F.normalize(x,dim=1)@F.normalize(x,dim=1).T
    yy=F.normalize(y,dim=1)@F.normalize(y,dim=1).T
    a,b=xx[idx[0],idx[1]],yy[idx[0],idx[1]]
    rsa=cosine(a-a.mean(),b-b.mean())
    return dict(cka=cka,rsa=rsa,matched=len(x))


def quantity_probe(rows,entries,stage):
    valid=[r for r in rows if r['axis']=='quantity' and r.get('roles',{}).get('quantity')]
    parts={s:gather([r for r in valid if r['split']==s],entries,stage)
           for s in ('study','dev','exam')}
    if any(x[1] is None for x in parts.values()):
        return None
    t,x=parts['study']
    labels=torch.tensor([float(r['roles']['quantity']) for r in t])
    center=x.mean(0)
    x=x-center
    beta=x.T @ torch.linalg.solve(x@x.T+torch.eye(len(x)),labels-labels.mean())
    result={}
    for s in ('dev','exam'):
        tt,a=parts[s]
        yy=torch.tensor([float(r['roles']['quantity']) for r in tt])
        pred=(a-center)@beta+labels.mean()
        result[s]=dict(total=len(a),mae=float((pred-yy).abs().mean()),
                       train_mean_baseline_mae=float((labels.mean()-yy).abs().mean()))
    result['fitted_coefficients']=x.shape[1]+1
    return result


def layer_metrics(rows,entries):
    stages=sorted({k for row in entries.values() for k in row})
    spectra={}
    probes={}
    for stage in stages:
        _,a=gather([r for r in rows if r['split']=='exam'],entries,stage)
        if a is not None:
            spectra[stage]=spectrum(a)
        probe=quantity_probe(rows,entries,stage)
        if probe:
            probes[stage]=probe
    evidence=triads(rows,entries)
    chains=(
        ('academy.word','academy.input','academy.pass1.norm','academy.pass2.norm','academy.pool'),
        ('frontier.relation_encoder','frontier.edge_logits','frontier.adjacency',
         'frontier.arrival_state','frontier.stop_logits'),
        ('translator.word','translator.fused_input','translator.encoder',
         'translator.free.state','translator.free.vocab_logits'),
    )
    preservation={}
    for axis in sorted({r['axis'] for r in rows}):
        for chain in chains:
            found=[]
            for stage in chain:
                v=evidence.get(f'exam/{axis}/{stage}/global')
                if v and v['total']>=2:
                    found.append(dict(stage=stage,value=v['separated'],total=v['total'],
                                      fraction=v['separated']/v['total']))
            if not found:
                continue
            detectable=next((x['stage'] for x in found if x['fraction']>=.75),None)
            drop,recovery=None,None
            for earlier,later in zip(found,found[1:]):
                delta=later['fraction']-earlier['fraction']
                if delta<=-.25 and drop is None:
                    drop=later['stage']
                elif delta>=.25 and drop is not None and recovery is None:
                    recovery=later['stage']
            preservation[axis+'/'+chain[0].split('.')[0]]=dict(series=found,
                first_above_diagnostic_threshold=detectable,first_observed_drop=drop,later_increase=recovery)
    return dict(triads=evidence,spectra=spectra,diagnostic_quantity_probe=probes,preservation=preservation)


def matched_geometry(rows,left,right):
    wanted=[r for r in rows if r['split']=='exam']
    ls=sorted({k for m in left.values() for k in m})
    rs=sorted({k for m in right.values() for k in m})
    result={}
    for a in ls:
        for b in rs:
            shared=[r for r in wanted if a in left.get(r['id'],{}) and b in right.get(r['id'],{})]
            _,x=gather(shared,left,a)
            _,y=gather(shared,right,b)
            if x is not None and y is not None:
                result[a+' × '+b]=gram_alignment(x,y)
    return result


def role_geometry(rows,left,right,first,second):
    """Matched role coordinates supplied only to the offline assessor."""
    examples=[r for r in rows if r['split']=='exam']
    result={}
    for role in ('owner','owner_second','source','target','quantity','quantity_second','item'):
        paired=[]
        for r in examples:
            k=r['id']
            a=left.get(k,{}).get(first,{}).get('roles',{}).get(role)
            b=right.get(k,{}).get(second,{}).get('roles',{}).get(role)
            if a is not None and b is not None:
                paired.append((a.float(),b.float()))
        if len(paired)>=3:
            x,y=[torch.stack(group) for group in zip(*paired)]
            result[role]=gram_alignment(x,y)
    return result


def figure(path,results):
    """SVG figures written without an extra plotting dependency."""
    records=[]
    for space,section in results.items():
        by=defaultdict(lambda:[0,0])
        for key,value in section['triads'].items():
            split,axis,stage,role=key.split('/')
            if split=='exam' and role=='global':
                by[stage][0]+=value['separated']
                by[stage][1]+=value['total']
        records.extend((space,stage,c,n) for stage,(c,n) in sorted(by.items()))
    height=90+24*len(records)
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="{height}" viewBox="0 0 1000 {height}">',
         '<rect width="100%" height="100%" fill="white"/>',
         '<text x="20" y="28" font-family="sans-serif" font-size="17">Held-out semantic discrimination by representation stage</text>',
         '<text x="20" y="51" font-family="sans-serif" font-size="12">Equivalent ranks closer than contrast. Global cosine; coverage varies by stage.</text>']
    colors={'Academy':'#3679ac','Frontier':'#24876e'}
    for i,(space,stage,c,n) in enumerate(records):
        y=78+24*i
        color=colors.get(space,'#7c579b')
        svg.extend([f'<text x="20" y="{y+12}" font-family="sans-serif" font-size="11">{escape(space+" · "+stage)}</text>',
                    f'<rect x="510" y="{y}" width="390" height="14" fill="#e8edf1"/>',
                    f'<rect x="510" y="{y}" width="{390*c/max(n,1):.2f}" height="14" fill="{color}"/>',
                    f'<text x="914" y="{y+12}" font-family="sans-serif" font-size="11">{c}/{n}</text>'])
    svg.append('</svg>')
    with path.open('x',encoding='utf-8') as fp:
        fp.write('\n'.join(svg))


def geometry_figure(path,comparisons):
    records=[]
    for arm,pairs in comparisons.items():
        filtered=[(label,m) for label,m in pairs.items()
                  if 'academy.pool' in label or 'frontier.arrival_state' in label]
        records.extend((arm,label,m) for label,m in sorted(filtered)[:18])
    height=74+24*len(records)
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1150" height="{height}">',
         '<rect width="100%" height="100%" fill="white"/>',
         '<text x="20" y="30" font-family="sans-serif" font-size="17">Cross-space linear CKA on matched sealed items</text>']
    for i,(arm,label,m) in enumerate(records):
        y=56+24*i
        svg.extend([f'<text x="20" y="{y+11}" font-family="sans-serif" font-size="11">{escape(arm+" · "+label)}</text>',
                    f'<rect x="720" y="{y}" width="{340*m["cka"]:.2f}" height="13" fill="#367d81"/>',
                    f'<text x="1070" y="{y+11}" font-family="sans-serif" font-size="11">{m["cka"]:.2f} ({m["matched"]})</text>'])
    svg.append('</svg>')
    with path.open('x',encoding='utf-8') as fp:
        fp.write('\n'.join(svg))
