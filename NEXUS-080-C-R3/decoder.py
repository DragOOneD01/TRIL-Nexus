"""Small joint serialized-premise decoder over frozen Academy and R6."""
import torch
from torch import nn
from torch.nn import functional as F

import nexus071r4r3_growth_grounder as academy
import nexus071r3_world as number_syntax
import nexus075r3_semantics as semantics

LIMIT=96
VOCAB=('BOS','G','E','Q','END','NONE','ADD','SUB','R0','R1','ALL')
BOS,G,E,Q,END,NONE,ADD,SUB,R0,R1,ALL=range(len(VOCAB))
OFFSET=len(VOCAB)


@torch.no_grad()
def encode_context(engine,texts):
    model=engine.academy.model
    words=[semantics.words(text) for text in texts]
    if any(not 1<=len(row)<=min(LIMIT,model.max_len) for row in words):
        raise ValueError('raw utterance outside frozen Academy token budget')
    count=max(map(len,words))
    features=torch.zeros(len(words),count,5,dtype=torch.long)
    pad=torch.ones(len(words),count,dtype=torch.bool)
    for i,words_row in enumerate(words):
        features[i,:len(words_row)]=torch.tensor([academy.gr71r3.token_features(word) for word in words_row])
        pad[i,:len(words_row)]=False
    features,pad=(x.to(engine.rt.d) for x in (features,pad))
    captured=[]
    handle=model.norm2.register_forward_hook(lambda _m,_args,x:captured.append(x))
    try:
        model(features[...,0],features[...,1],features[...,2],features[...,3:].float(),
              torch.zeros_like(features[...,0]),pad,1)
    finally:
        handle.remove()
    return words,captured[0],pad


def nat(word):
    value=number_syntax._parse_num(word)
    return int(value) if value is not None and 0<=value<=255 and value==int(value) else None


def grammar(prefix,words):
    """IR grammar only. It restricts types, never interprets words as operators."""
    symbols=list(prefix)
    n=0
    e=0
    while symbols[:1]==[G] and len(symbols)>=5:
        n+=1
        symbols=symbols[5:]
    groups=[OFFSET+i for i,w in enumerate(words) if w.isalpha()]
    numbers=[OFFSET+i for i,w in enumerate(words) if nat(w) is not None]
    if not symbols:
        return [G] if n==0 else ([G,E,Q] if n==1 else [E,Q])
    if symbols[0]==G:
        return {1:groups,2:groups+[NONE],3:groups,4:numbers}.get(len(symbols),[])
    while symbols[:1]==[E] and len(symbols)>=4:
        e+=1
        symbols=symbols[4:]
    if not symbols:
        return [E,Q] if e<2 else [Q]
    if symbols[0]==E:
        return {1:[ADD,SUB],2:[R0,R1][:n],3:numbers}.get(len(symbols),[])
    if symbols[0]==Q:
        return ([R0,R1][:n]+[ALL]) if len(symbols)==1 else [END] if len(symbols)==2 else []
    return []


def to_plan(code,words):
    if not code or code[-1]!=END:
        return None
    groups,events=[],[]
    pointer=lambda i:words[i-OFFSET].casefold()
    i=0
    try:
        while code[i]==G:
            a,b,c,d=code[i+1:i+5]
            groups.append(dict(entity=pointer(a),attribute='' if b==NONE else pointer(b),
                               item=pointer(c),quantity=nat(pointer(d)),positions=[a-OFFSET,None if b==NONE else b-OFFSET,c-OFFSET,d-OFFSET]))
            i+=5
        while code[i]==E:
            op,target,num=code[i+1:i+4]
            events.append(dict(op='add' if op==ADD else 'sub',target=target-R0,
                               quantity=nat(pointer(num)),after=[len(events)-1] if events else [],
                               quantity_position=num-OFFSET,occurrence=len(events)))
            i+=4
        if code[i]!=Q:
            return None
        target=code[i+1]
        return dict(groups=groups,events=events,query=dict(targets=list(range(len(groups))) if target==ALL else [target-R0],
                                                         after=len(events)))
    except (IndexError,ValueError):
        return None


class Decoder(nn.Module):
    """~small joint adapter. Original R6 performs contextual read/refinement."""
    def __init__(self,width,native_width,hidden=96):
        super().__init__()
        self.context=nn.Linear(width,hidden)
        self.to_native=nn.Linear(hidden,native_width)
        self.from_native=nn.Linear(native_width,hidden)
        self.query=nn.Linear(hidden,native_width)
        self.special=nn.Embedding(OFFSET,hidden)
        self.consequence=nn.Linear(8,hidden,bias=False)
        self.memory=nn.Linear(5,hidden,bias=False)
        self.recurrent=nn.GRUCell(hidden*2,hidden)
        self.vocab=nn.Linear(hidden,OFFSET)
        self.pointer=nn.Linear(hidden,hidden,bias=False)
        self.feedback_gradients=[]

    def prepare(self,context,pad):
        tokens=self.context(context)
        pooled=tokens.masked_fill(pad[...,None],0).sum(1)/(~pad).sum(1,keepdim=True)
        return tokens,F.normalize(self.to_native(tokens),dim=-1),pooled

    def step(self,prepared,pad,native,state,feedback_input,signal):
        tokens,bank,_=prepared
        query=self.query(state)
        coarse,_=native.read(query,bank,~pad)
        # Reuse the original R6 two-stage read/refine operator.
        middle=native.run_blocks(torch.stack((coarse,query),1),2,3)[:,-1]
        refined,_=native.read(middle,bank,~pad)
        state=self.recurrent(torch.cat((feedback_input,self.from_native(refined)+self.consequence(signal)),1),state)
        pointers=torch.einsum('bd,btd->bt',self.pointer(state),tokens).masked_fill(pad,-1e4)
        return torch.cat((self.vocab(state),pointers),-1),state

    def scores(self,context,pad,native,targets,signal=None,mem=None,single=False):
        prepared=self.prepare(context,pad)
        state=prepared[-1]
        signal_context=state.new_zeros((len(state),8)) if signal is None else signal
        if mem is not None:
            state=state+self.memory(mem)
        tokens=torch.cat((self.special.weight[None].expand(len(state),-1,-1),prepared[0]),1)
        feedback=tokens[:,BOS]
        outputs=[]
        for _ in range(targets.shape[1]):
            logits,state=self.step(prepared,pad,native,state,feedback,signal_context)
            outputs.append(logits)
            feedback=tokens[:,BOS] if single else torch.bmm(logits.softmax(-1).unsqueeze(1),tokens).squeeze(1)
            if feedback.requires_grad and not single and len(outputs)<targets.shape[1]:
                feedback.register_hook(lambda grad:self.feedback_gradients.append(grad.detach().square().sum()))
        return torch.stack(outputs,1)

    @torch.no_grad()
    def beam(self,words,context,pad,native,signal=None,mem=None,single=False,beam_size=3):
        prepared=self.prepare(context,pad)
        initial=prepared[-1]
        if mem is not None:
            initial=initial+self.memory(mem)
        signal=initial.new_zeros((1,8)) if signal is None else signal
        tokens=torch.cat((self.special.weight,prepared[0][0]),0)
        beams=[([],0.,initial,tokens[BOS][None])]
        for _ in range(22):
            next_beams=[]
            for prefix,quality,state,feedback in beams:
                if prefix and prefix[-1]==END:
                    next_beams.append((prefix,quality,state,feedback))
                    continue
                choices=grammar(prefix,words)
                if not choices:
                    continue
                logits,state=self.step(prepared,pad,native,state,feedback,signal)
                legal=logits[0,choices]
                probabilities=legal.log_softmax(0)
                values,indices=probabilities.topk(min(beam_size,len(choices)))
                # Native soft expectation is restricted to representation-valid next tokens.
                soft=(probabilities.exp()[:,None]*tokens[choices]).sum(0)[None]
                for score,index in zip(values.tolist(),indices.tolist()):
                    symbol=choices[index]
                    emitted=tokens[symbol][None]
                    next_in=tokens[BOS][None] if single else (.5*soft+.5*emitted)
                    next_beams.append((prefix+[symbol],quality+score,state,next_in))
            beams=sorted(next_beams,key=lambda x:x[1]/max(1,len(x[0]))**.5,reverse=True)[:beam_size]
            if not beams or all(x[0][-1]==END for x in beams):
                break
        return [(code,score) for code,score,_,_ in beams if code and code[-1]==END]

