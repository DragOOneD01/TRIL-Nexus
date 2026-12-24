"""Scoped hooks over frozen Academy, 028R9 and executed HRL contracts."""
from collections import defaultdict
from contextlib import contextmanager
from unittest.mock import patch

import torch

from bridge081 import words
from decoder081r4 import Session
from cognition081r4 import compose
import nexus019r1 as geometry


@contextmanager
def taps(modules):
    captures=defaultdict(list)
    def hook(name):
        def observe(_module, _args, value):
            if isinstance(value,torch.Tensor):
                x=value.detach().to(device='cpu',dtype=torch.float32)
                if x.ndim:
                    captures[name].append(x.reshape(-1,1 if name=='verifier.decision' else x.shape[-1]))
        return observe
    handles=[]
    try:
        for name,module in modules.items():
            handles.append(module.register_forward_hook(hook(name)))
        yield captures
    finally:
        for handle in reversed(handles):
            handle.remove()


def pack(captures):
    """Preserve compact bounded token/edge samples and full means."""
    result={}
    for name,chunks in captures.items():
        if chunks:
            x=torch.cat(chunks,0)
            result[name]=dict(rows=x[:96].half().contiguous(),
                              mean=x.mean(0).half(),length=len(x),width=x.shape[-1])
    return result


def roles_for(tokens,roles,offset=0):
    output={}
    for role,value in roles.items():
        core=role.removesuffix('_second')
        hits=[i+offset for i,token in enumerate(tokens) if token.casefold()==value.casefold()]
        if hits:
            if role.endswith('_second'):
                output[role]=hits[-1:]
            elif roles.get(core+'_second','').casefold()==value.casefold() and len(hits)>1:
                output[role]=hits[:1]
            else:
                output[role]=hits
    return output


def attach_roles(record,locations):
    for item in record.values():
        x=item['rows']
        item['roles']={r:x[spans].float().mean(0).half() for r,spans in locations.items()
                       if spans and max(spans)<len(x)}


@torch.no_grad()
def academy(context,row):
    model=context.model
    modules={'academy.word':model.word_emb,'academy.pass1.norm':model.norm1,
             'academy.pass2.norm':model.norm2,'academy.coarse.roles':model.coarse_tok_head,
             'academy.fine.roles':model.fine_tok_head}
    modules.update({f'academy.pass{j}.block{i}':b for j,blocks in ((1,model.blocks1),(2,model.blocks2))
                    for i,b in enumerate(blocks)})
    with taps(modules) as captures:
        # First block input is the full embedding sum, before any contextual layer.
        h=model.blocks1[0].register_forward_pre_hook(lambda _m,args: captures['academy.input'].append(args[0][0].detach().cpu().float()))
        try:
            tokens,hidden,pad=context.encode([row['text']])
        finally:
            h.remove()
    captured=pack(captures)
    locations=roles_for(tokens[0],row['roles'])
    attach_roles(captured,locations)
    ctx=hidden[0,~pad[0]].mean(0).detach().cpu()
    pooled=ctx.half()
    captured['academy.pool']=dict(rows=pooled[None],mean=pooled,width=len(pooled),length=1,roles={})
    return dict(tokens=tokens[0],locations=locations,stages=captured,context=ctx)


@torch.no_grad()
def translator(model,row,signal=None,context=None):
    net=model.net
    src=words(row['text'])
    modules={'translator.word':net.word,'translator.ac_projection':net.ac,
             'translator.fused_input':net.enc_norm,'translator.encoder':net.encoder}
    modules.update({f'translator.encoder.block{i}':m for i,m in enumerate(net.encoder.layers)})
    with taps(modules) as grabbed:
        if context is not None:
            _,mem,pad=model.encode(src,'@fwd',context.to(model.device))
            session=Session(model,src,mem,pad)
        else:
            session=Session.open(model,row['text'])
    if session is None:
        return dict(stages={},free=None,teacher=None,tokens=src)
    stages=pack(grabbed)
    locations=roles_for(src,row['roles'],1)
    attach_roles({k:v for k,v in stages.items() if k!='translator.ac_projection'},locations)
    output=session.extend()
    mapping={'input':net.dec_norm,'state':net.decoder,'pointer_query':net.ptrq,
             'pointer_memory':net.ptrk,'vocab_logits':net.out}
    for kind,sequence in [('free',output['ids']),('teacher',session.ids_for(row['frames']) if row['frames'] else None)]:
        if not sequence:
            continue
        with taps({f'translator.{kind}.{k}':v for k,v in mapping.items()}) as grabbed:
            y=torch.tensor([[model.ids['@start'],*sequence[:-1]]],device=model.device)
            logits=net.decode(session.memory,session.pad,y)[0]
            grabbed[f'translator.{kind}.output_logits'].append(logits.cpu())
            grabbed[f'translator.{kind}.pointer_logits'].append(logits[:,len(model.vocab):].cpu())
        view=pack(grabbed)
        # Decoder positions correspond to commits, not source positions.
        attach_roles({k:v for k,v in view.items() if k.endswith('pointer_memory')},locations)
        stages.update(view)
        if kind=='teacher':
            teacher_scores=logits.float()
            matches=[]
            for pos,token in enumerate(sequence):
                if token>=len(model.vocab):
                    lexical=session.label(token)[0]
                    correct=[len(model.vocab)+j+1 for j,t in enumerate(src) if t==lexical]
                    ranked=int(teacher_scores[pos,len(model.vocab)+1:].argmax())+len(model.vocab)+1
                    matches.append(dict(position=pos,token=lexical,correct=ranked in correct,
                                        matching_source_positions=[x-len(model.vocab)-1 for x in correct],
                                        occurrence_correct=(ranked==token) if len(correct)==1 else None))
            teacher=dict(positions=matches,condition='gold_prefix_DIAGNOSTIC')
    if signal is not None:
        projection=model.revision(session.memory.new_tensor(signal)).detach().cpu().half()
        stages['translator.revision_projection']=dict(rows=projection[None],mean=projection,length=1,
                                                       width=projection.numel(),roles={})
    return dict(stages=stages,tokens=src,locations=locations,free=output,
                teacher=locals().get('teacher'))


def run_contract(cognitive,row):
    if row['plan'] is not None:
        # R3 caches old schedules. Clear only the per-probe ephemeral caches so
        # this case genuinely calls Frontier and binding under the hooks.
        cognitive.cache.clear()
        cognitive.dispatch.clear()
        answer=cognitive.run(row['plan'])
        return dict(kind='plan',result=answer,executed=answer['status']=='EXECUTED',
                    actual=answer.get('answer'))
    if row['frames'] is None:
        return dict(kind='unsupported',executed=False,actual=None)
    frames=[tuple(f) for f in row['frames']]
    out,independent,dispatch=compose(cognitive,frames,(),(),row['id'])
    return dict(kind='frames',result=out,independent=independent,dispatch=dispatch,
                executed=dispatch['completed'],actual=[d['native']['status'] for d in out['decisions']])


@torch.no_grad()
def native(cognitive,row):
    rt=cognitive.rt
    core=rt.models['core']
    head=rt.models['head']
    controller=rt.models['controller']
    modules={'frontier.relation_encoder':head.encoder,'frontier.edge_logits':head.endpoints,
             'frontier.stop_logits':controller,'binding.final_block':core.blocks[-1],
             'verifier.decision':rt.models['verifier']}
    original=rt.r9.r006.advance
    transition=rt.r9.r006.transitions
    counters=dict(calls=0,steps=0,transitions=0)
    with taps(modules) as captured:
        def observe(x,adj):
            y=original(x,adj)
            captured['frontier.arrival_state'].append(y.detach().cpu().reshape(-1,y.shape[-1]))
            counters['steps']+=len(y)
            return y

        def adjacency(*args,**kwargs):
            result=transition(*args,**kwargs)
            data=result[0].detach().cpu()
            captured['frontier.adjacency'].append(data.flatten(1))
            counters['transitions']+=len(data)
            return result
        with patch.object(rt.r9.r006,'advance',observe),patch.object(rt.r9.r006,'transitions',adjacency):
            result=run_contract(cognitive,row)
        counters['calls']=sum(len(y) for y in captured['frontier.stop_logits'])
    result.update(frontier=counters,frontier_observed=counters['calls']>0)
    lexical_endpoints={}
    if row['kind']=='relation':
        frame=row['frames'][0]
        alias=dict(zip(sorted((frame[1],frame[3])),rt.r9.SYMBOLS[:2]))
        a,b,c=alias[frame[1]],rt.r9.SYMBOLS[2],alias[frame[3]]
        edges=((a,b),(b,c))
        pairs=geometry.encode(rt.r6,list(edges),rt.d,rt.a.batch)
        for key,bank in pairs.items():
            x=torch.stack([bank[edge].reshape(-1,bank[edge].shape[-1]).mean(0) for edge in edges])
            captured['native.019R1.'+key].append(x)
        first=rt.r9.r6.r3.TOK.prompt(f'R:{a}>{b}')
        last=rt.r9.r6.r3.TOK.prompt(f'R:{b}>{c}')
        lexical_endpoints={'source':pairs['embed'][edges[0]][first.index(ord(a))].half(),
                           'target':pairs['embed'][edges[1]][last.index(ord(c))].half()}
        inp=geometry.native(edges,a,'forward',2)
        with taps({'native.R6.final_block':rt.r6.blocks[-1]}) as recurrent:
            prefix=rt.r6.blocks[0].register_forward_pre_hook(
                lambda _m,args:recurrent['native.R6.query_input'].append(args[0].detach().cpu().reshape(-1,args[0].shape[-1])))
            try:
                hops=geometry.rollout(rt.r6,[inp],rt.d,rt.arm)[0]
            finally:
                prefix.remove()
        recurrent['native.R6.hop_logits'].append(hops)
        captured.update(recurrent)
        result['r6_diagnostic']=dict(expected=[b,c],observed=[chr(int(k)) for k in hops.argmax(-1)])
    stages=pack(captured)
    if lexical_endpoints:
        stages['native.019R1.embed']['roles']=lexical_endpoints
    return dict(stages=stages,behavior=result)
