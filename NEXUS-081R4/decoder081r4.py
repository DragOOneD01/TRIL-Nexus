"""A bounded fork of the unchanged 028R9 decoder."""
from dataclasses import dataclass

import torch

from bridge081 import CAP, FIELDS, parse, stream, words


@dataclass
class Session:
    model: object
    source: list
    memory: torch.Tensor
    pad: torch.Tensor

    @classmethod
    def open(cls,model,text):
        source=words(text)
        if not source or len(source)>=CAP:
            return None
        _,memory,pad=model.encode(source,'@fwd',model.context(text))
        return cls(model,source,memory,pad)

    def label(self,index):
        size=len(self.model.vocab)
        return (self.model.vocab[index],None) if index<size else (self.source[index-size-1],index-size-1)

    def scores(self,prefix,memory=None):
        model=self.model
        start=model.ids['@start']
        scores=model.net.decode(self.memory if memory is None else memory,self.pad,
                                torch.tensor([[start,*prefix]],device=model.device))[0,-1].clone()
        allowed=set(FIELDS)|{'@yes','@no','@end'}
        scores[[i for i,t in enumerate(model.vocab) if t not in allowed]]=-torch.inf
        size=len(model.vocab)
        scores[size]=-torch.inf
        scores[[size+i+1 for i,t in enumerate(self.source) if t.startswith('@')]]=-torch.inf
        return scores

    def ids_for(self,frames):
        ids=[]
        for token in stream(frames)+['@end']:
            if token.startswith('@') and token in self.model.ids:
                ids.append(self.model.ids[token])
            elif token in self.source:
                ids.append(len(self.model.vocab)+self.source.index(token)+1)
            else:
                return None
        return ids

    def extend(self,prefix=(),*,forced_tail=(),memory=None):
        """Score every committed step. Once any supplied prefix ends, decode autonomously."""
        ids=[]
        decisions=[]
        end=self.model.ids['@end']
        forced=[*prefix,*forced_tail]
        for i in range(min(CAP-1,max(12,len(self.source)*2+5))):
            scores=self.scores(ids,memory)
            logp=scores.log_softmax(0)
            top=scores.topk(3).indices.tolist()
            chosen=forced[i] if i<len(forced) else int(scores.argmax())
            alternatives=[j for j in top if j!=chosen][:2]
            margin=float(scores[chosen]-scores[alternatives[0]])
            decisions.append(dict(chosen=chosen, alternatives=alternatives, margin=margin,
                                  logp=float(logp[chosen]), token=self.label(chosen)[0]))
            ids.append(chosen)
            if chosen==end:
                break
        return self.describe(ids,decisions)

    def describe(self,ids,decisions):
        terminal=ids[-1]==self.model.ids['@end']
        pairs=[self.label(j) for j in (ids[:-1] if terminal else ids)]
        tokens=[t for t,_ in pairs]
        pointers=[p for _,p in pairs]
        complete=[]
        # Native record headers delimit partial commitments. No sentence segmentation.
        starts=[i for i,t in enumerate(tokens) if t in FIELDS]+[len(tokens)]
        for a,b in zip(starts,starts[1:]):
            try:
                parsed=parse(tokens[a:b])
            except ValueError:
                continue
            if len(parsed)==1:
                complete.append(dict(frame=parsed[0],start=a,stop=b,occurrence=len(complete),
                                     pointers=pointers[a:b]))
        try:
            if not terminal:
                raise ValueError('unterminated')
            frames=parse(tokens)
            reason=None
        except ValueError as exc:
            frames=[]
            reason=str(exc)
        return dict(ids=ids,tokens=tokens,pointers=pointers,decisions=decisions,frames=frames,partial=complete,
                    score=sum(d['logp'] for d in decisions)/len(decisions),terminated=terminal,reason=reason)

    def shortlist(self,initial):
        i=min(range(len(initial['decisions'])),key=lambda j:(initial['decisions'][j]['margin'],j))
        prefix=initial['ids'][:i]
        candidates=[initial]
        for token in initial['decisions'][i]['alternatives']:
            candidates.append(self.extend([*prefix,token]))
        return i,candidates

    def feedback_rank(self,fork,initial,proposals,signal):
        before=self.scores(initial['ids'][:fork])
        positions={p+1 for p in (c['pointers'][fork] for c in proposals if fork<len(c['pointers'])) if p is not None}
        positions=sorted(positions or {0})
        edited=self.memory.clone()
        edited[:,positions,:]+=self.model.revision(edited.new_tensor(signal))[None,None,:]
        after=self.scores(initial['ids'][:fork],edited)
        choices=[proposal['ids'][fork] for proposal in proposals]
        old=[float(before[i]) for i in choices]
        new=[float(after[i]) for i in choices]
        order=sorted(range(len(choices)),key=lambda i:(-new[i],i))
        return edited,dict(fork=fork,source_positions=[p-1 for p in positions],before=old,after=new,
                           initial_rank=sorted(range(len(choices)),key=lambda i:(-old[i],i)),revised_rank=order)


def prefix_probe(session,truth):
    """Diagnostic only. Compare a clean prefix and a single perturbed prefix."""
    sequence=session.ids_for(truth)
    if sequence is None or len(sequence)<2:
        return None
    forced=session.extend(sequence)
    scan=[(i,d) for i,d in enumerate(forced['decisions'][:-1]) if d['alternatives']]
    if not scan:
        return None
    fork,_=min(scan,key=lambda item:(item[1]['margin'],item[0]))
    alt=forced['decisions'][fork]['alternatives'][0]
    clean_suffix=session.extend(sequence[:fork+1])
    corrupt=session.extend([*sequence[:fork],alt])
    return dict(fork=fork,expected=session.label(sequence[fork])[0],perturbation=session.label(alt)[0],
                gold_prefix_resume=clean_suffix,one_error_resume=corrupt)
