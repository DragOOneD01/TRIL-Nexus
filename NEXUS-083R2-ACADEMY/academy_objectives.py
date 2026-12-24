"""Historical objectives plus isolated supervision on the existing Academy encoder."""
from contextlib import ExitStack
from itertools import chain
from collections import Counter, defaultdict
import random

import torch
import torch.nn.functional as F
from torch import nn

from academy_io import ROOT, digest
from academy_curriculum import ROLE_FIELDS,NATIVE_CLASSES
import nexus071r4r1_academy_trainer as legacy
import nexus071r4_relational_grounder as relation
import nexus071r4r3_growth_grounder as architecture
import nexus071r4r5_academy_english as historical

PARENT=ROOT/'runs/NEXUS-071R4R13-ACADEMY/selected.pt'


def load_model(device, state=None):
    wrapper=architecture.NeuralGrowthRelationalInterfaceR3(PARENT, str(device))
    model=wrapper.model
    actual=model.word_emb.weight.device
    if actual.type!=device.type or device.index is not None and actual.index!=device.index:
        raise RuntimeError(f'Academy device {device} unavailable')
    if state is not None:
        model.load_state_dict(state,strict=True)
    return model


class TeachingHeads(nn.Module):
    """Supervisory probes only. The final Phase E bridge uses the Academy encoder."""
    def __init__(self,width):
        super().__init__()
        self.roles=nn.Linear(width,len(ROLE_FIELDS))
        self.scope=nn.Linear(width,len(NATIVE_CLASSES))

    def forward(self,states,pad):
        mean=(states*~pad[...,None]).sum(1)/(~pad).sum(1,keepdim=True)
        return self.roles(states),self.scope(mean)


def forward(model,b, words=None, chars=None, corrupt=0., correction=None):
    captures=[]
    def feedback(_module,_args,logits):
        revised=logits.clone()
        for i,j,role in correction:
            target=F.one_hot(torch.tensor(role,device=logits.device),logits.shape[-1]).to(logits)
            revised[i,j]=.25*logits[i,j]+6.*target
        return revised
    with ExitStack() as stack:
        stack.enter_context(model.norm2.register_forward_hook(lambda m,a,t:captures.append(t)))
        if correction:
            stack.enter_context(model.coarse_tok_head.register_forward_hook(feedback))
        p,s,o=chars if chars is not None else (b['p'],b['s'],b['ortho'])
        result=model(words if words is not None else b['w'],p,s,o,b['sids'],b['pm'],b['max_s'],corrupt_prob=corrupt)
    return result,captures[0]


def batch_for(model, docs):
    return relation._collate_docs(docs,model.max_len,model.word_emb.weight.device)


def relation_loss(output,b):
    weights=output['f_rel'].new_full((len(relation.REL_TYPES),),2.)
    weights[0]=.25
    return legacy._doc_rel_loss(output,b,weights)


def masked(model,rows,rng):
    def doc(row):
        tokens=row['tokens']
        return dict(toks=tokens,roles=['O']*len(tokens),sids=[0]*len(tokens),
                    s_roles=['FACT_INITIAL'],edges=[])
    b=batch_for(model,[doc(row) for row in rows])
    mask=torch.zeros_like(b['pm'])
    for i,row in enumerate(rows):
        if 'mask_index' in row:
            mask[i,row['mask_index']]=True
            continue
        positions=[j for j,t in enumerate(row['tokens']) if t[0].isalpha()]
        if positions:
            for j in rng.sample(positions,max(1,len(positions)//7)):
                mask[i,j]=True
    if not mask.any():
        raise ValueError('Natural batch contains no mask candidates')
    ids=b['w'].masked_fill(mask,1)
    chars=(b['p'].masked_fill(mask,1),b['s'].masked_fill(mask,1),
           b['ortho'].masked_fill(mask[...,None],0))
    out,hidden=forward(model,b,words=ids,chars=chars)
    choices=F.linear(hidden[mask],model.word_emb.weight)
    target=b['w'][mask]
    return F.cross_entropy(choices,target), choices.argmax(-1)==target,mask,out


def semantic_vectors(states, docs):
    return torch.stack([torch.cat([states[i,where].mean(0) for where in row['positions']])
                        for i,row in enumerate(docs)])


def relation_targets(logits,docs):
    result=torch.zeros_like(logits)
    for i,row in enumerate(docs):
        for k,positions in enumerate(row['positions']):
            result[i,positions,k]=1.
    return result


def cached_key(doc):
    nodes=sorted({*doc['query'][:2],*(x for e in doc['graph'] for x in e)})
    alias={word:chr(65+i) for i,word in enumerate(nodes)}
    edges=sorted([(alias[a],alias[b]) for a,b in doc['graph']])
    a,b,n=doc['query']
    return repr((edges,alias[a],alias[b],n,doc['complete']))


def lesson_loss(model,heads,groups,experimental,cache):
    docs=list(chain.from_iterable((g['base'],g['paraphrase'],g['foil']) for g in groups))
    b=batch_for(model,docs)
    outputs,states=forward(model,b,corrupt=.25)
    core=relation_loss(outputs,b)
    features=states if experimental else states.detach()
    roles,scope=heads(features,b['pm'])
    target=relation_targets(roles,docs)
    active=~b['pm']
    binding=F.binary_cross_entropy_with_logits(roles[active],target[active],pos_weight=roles.new_full((roles.size(-1),),5.))
    verified=[]
    for i,doc in enumerate(docs):
        key=cached_key(doc)
        if cache.get(key)==doc['outcome']:
            verified.append(i)
    epistemic=scope.sum()*0
    if verified:
        labels=torch.tensor([NATIVE_CLASSES.index(docs[i]['outcome']['status']) for i in verified],device=scope.device)
        epistemic=F.cross_entropy(scope[verified],labels)
    z=semantic_vectors(states,docs)
    base,para,foil=z[0::3],z[1::3],z[2::3]
    margin=F.cosine_similarity(base,para)-F.cosine_similarity(base,foil)
    geometry=F.relu(.18-margin).mean()
    changes=[]
    if experimental:
        predictions=outputs['c_tok'].argmax(-1)
        for i in verified:
            where=sorted(set(chain.from_iterable(docs[i]['positions'])))
            wrong=next((j for j in where if int(predictions[i,j])!=int(b['y_tok'][i,j])),None)
            if wrong is not None:
                changes.append((i,wrong,int(b['y_tok'][i,wrong])))
    correction=core*0
    corrected=0
    if changes:
        with torch.no_grad():
            revised,_=forward(model,b,corrupt=0.,correction=changes)
        clean,_=forward(model,b,corrupt=0.)
        i,j,gold=zip(*changes)
        teacher=revised['f_tok'][list(i),list(j)]
        student=clean['f_tok'][list(i),list(j)]
        target_ids=torch.tensor(gold,device=states.device)
        useful=(teacher.argmax(-1)==target_ids)&(student.argmax(-1)!=target_ids)
        corrected=int(useful.sum())
        if corrected:
            correction=F.kl_div(student[useful].log_softmax(-1),teacher[useful].softmax(-1),reduction='batchmean')
    result=core+.25*binding+.20*epistemic
    if experimental:
        result=result+.25*geometry+.2*correction
    return result,dict(verified_examples=len(verified),feedback_attempted=len(changes),feedback_corrections=corrected,
                       feedback_axes=[groups[i//3]['axis'] for i,_,_ in changes])


@torch.no_grad()
def measure(model,heads,groups,history,split,natural,syntax=None,batch_size=6):
    model.eval()
    heads.eval()
    d=model.word_emb.weight.device
    prior=torch.load(PARENT,map_location='cpu',weights_only=True)['seen_hashes']
    seen=torch.zeros(architecture.HASH_BUCKETS,dtype=torch.bool,device=d)
    seen[prior]=True
    retention={lesson:historical.evaluate_open_vocab(model,parts[split],seen,d,batch_size)
               for lesson,parts in history.items()}
    counts=defaultdict(Counter)
    for start in range(0,len(groups),batch_size):
        cohort=groups[start:start+batch_size]
        docs=list(chain.from_iterable((g['base'],g['paraphrase'],g['foil']) for g in cohort))
        b=batch_for(model,docs)
        outputs,states=forward(model,b)
        scores,outcome=heads(states,b['pm'])
        scores=scores.masked_fill(b['pm'][...,None],-torch.inf)
        lex=model.word_emb(b['w'])
        for channel,z in (('contextual',semantic_vectors(states,docs)),('lexical',semantic_vectors(lex,docs))):
            for i,g in enumerate(cohort):
                q,p,f=z[3*i:3*i+3]
                values=counts[g['axis']]
                values[channel+'_same_form']+=int(F.cosine_similarity(q,p,dim=0)>F.cosine_similarity(q,f,dim=0))
                values[channel+'_total']+=1
        for j,doc in enumerate(docs):
            rec=counts[cohort[j//3]['axis']]
            for k,where in enumerate(doc['positions']):
                predicted=set(scores[j,:,k].topk(len(where)).indices.tolist())
                rec[ROLE_FIELDS[k]+'_correct']+=len(predicted & set(where))
                rec[ROLE_FIELDS[k]+'_total']+=len(where)
            wanted=NATIVE_CLASSES.index(doc['outcome']['status'])
            choose=int(outcome[j].argmax())
            rec['epistemic_correct']+=choose==wanted
            rec['epistemic_total']+=1
            if wanted==2:
                rec['unresolved_total']+=1
                rec['unsupported']+=choose!=2
            gold=[(a,b) for a,b,label in doc['edges'] if label=='ARG_OF']
            rec['argument_correct']+=sum(int(outputs['f_rel'][j,a,b].argmax())==relation.REL2ID['ARG_OF'] for a,b in gold)
            rec['argument_total']+=len(gold)
    correct=total=0
    rng=random.Random(631)
    for start in range(0,len(natural),batch_size):
        _,ok,_,_=masked(model,natural[start:start+batch_size],rng)
        correct+=int(ok.sum());total+=len(ok)
    lexical_probes=defaultdict(Counter)
    from academy_lexical import examples
    targeted=examples('dev')
    for start in range(0,len(targeted),batch_size):
        rows=targeted[start:start+batch_size]
        _,ok,_,_=masked(model,rows,rng)
        for row,hit in zip(rows,ok.tolist()):
            lexical_probes[row['competency']].update(correct=int(hit),total=1)
    syntax_counts=defaultdict(Counter)
    if syntax:
        for start in range(0,len(syntax),batch_size):
            rows=syntax[start:start+batch_size]
            _,ok,mask,out=masked(model,rows,rng)
            observed=iter(ok.tolist())
            for i,row in enumerate(rows):
                for j,is_mask in enumerate(mask[i,:len(row['tokens'])].tolist()):
                    if is_mask:
                        matched=next(observed)
                        for key in ['upos/'+row['pos'][j],*['morph/'+t for t in row['morphology'][j].split('|') if t!='_']]:
                            syntax_counts[key].update(correct=int(matched),total=1)
                for a,p,r in row['dependencies']:
                    if r.split(':')[0] in ('nsubj','obj','iobj') and not mask[i,a] and not mask[i,p]:
                        vector=out['f_rel'][i,a,:,relation.REL2ID['ARG_OF']]
                        valid=[k for k in range(len(row['tokens'])) if k not in (a,p)]
                        if valid:
                            syntax_counts['attachment/'+r].update(correct=int(vector[p]>vector[valid].median()),total=1)
    return dict(axes={k:dict(v) for k,v in counts.items()},historical=retention,
                natural_cloze=dict(correct=correct,total=total),
                natural_grammar={k:dict(v) for k,v in syntax_counts.items()},
                diagnostic_lexical_cloze={k:dict(v) for k,v in lexical_probes.items()},
                role_metric='top-k occurrence recovery given role cardinalities; raw role discovery measured by Phase E')
