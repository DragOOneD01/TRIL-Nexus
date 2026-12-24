"""Communicative records on the existing bidirectional R9 pointer decoder."""

import torch

from learner091r2 import CAP, CONTROL, Learner, parse as inventory, tokens
from nexus028r9_model import pointer_marginal_loss


FIELDS={'@contact':1,'@ask':2,'@action':2,'@assert':3,'@correct':3,'@read':3,
        '@claim':2,'@missing':2,'@clarify':2}
SOCIAL={'@open','@ack','@close'}
PEOPLE={'@self','@user'}
TOPICS={'@identity','@skills','@limits','@turn'}
STATUS={'@shown','@partial','@failed','@unsupported','@unknown'}
EXTRA=set(FIELDS)|SOCIAL|PEOPLE|TOPICS|STATUS
VOCAB_ROWS=('net.word.weight','net.out.weight','net.out.bias')


def literal(value):
    return bool(value) and not value.startswith('@') and any(c.isalnum() for c in value)


def read_frames(sequence):
    frames=[]
    while sequence and len(frames)<6:
        tag=sequence[0]
        if tag not in FIELDS or len(sequence)<=FIELDS[tag]:
            return []
        width=FIELDS[tag]
        args=sequence[1:width+1]
        if tag=='@contact':
            valid=args[0] in SOCIAL
        elif tag=='@claim':
            valid=args[0] in STATUS and literal(args[1])
        else:
            valid=args[0] in PEOPLE or literal(args[0])
            valid=valid and (args[1] in TOPICS or literal(args[1]))
            if width==3:
                valid=valid and literal(args[2])
        if not valid:
            return []
        frames.append([tag,*args])
        sequence=sequence[width+1:]
    return frames if not sequence else []


def flatten(frames):
    return [word for frame in frames for word in frame]


def lane(model,direction):
    if direction=='@fwd':
        return [i for i,w in enumerate(model.vocab) if w not in CONTROL|EXTRA|{'@end'}]
    return [i for i,w in enumerate(model.vocab) if w.startswith('@') and w!='@end']


def masked(model,scores,source,direction):
    scores=scores.clone()
    scores[...,lane(model,direction)]=-torch.inf
    legal=torch.tensor([i>0 and not w.startswith('@') for i,w in enumerate(source)],device=model.device)
    scores[...,len(model.vocab):].masked_fill_(~legal,-torch.inf)
    return scores


class Translator(Learner):
    @torch.no_grad()
    def decode_line(self,source,direction,context):
        if not source or len(source)>=CAP:
            return []
        words,mem,pad=self.encode(source,direction,context)
        prefix=[self.ids['@start']]
        output=[]
        for _ in range(min(CAP-1,max(16,2*len(source)+8))):
            batch=torch.tensor([prefix],device=self.device)
            scores=masked(self,self.net.decode(mem,pad,batch)[0,-1],words,direction)
            index=int(scores.argmax())
            if index==self.ids['@end']:
                return output
            prefix.append(index)
            output.append(self.vocab[index] if index<len(self.vocab) else words[index-len(self.vocab)])
        return []

    def hypotheses(self,text,speaker='user'):
        if speaker=='tril':
            text='TRIL: '+text
        output=self.decode_line(tokens(text),'@fwd',self.context(text))
        return dict(stream=output,frames=read_frames(output),inventory=inventory(output))

    def realize_frames(self,frames):
        words=self.decode_line(flatten(frames),'@rev',self.context(None))
        if not words:
            return ''
        import re
        text=re.sub(r'\s+([.,!?])',r'\1',' '.join(words))
        return text[:1].upper()+text[1:]


def expanded(parent, rows, reserved_copy=()):
    additions=set(EXTRA)
    for row in rows:
        additions.update(tokens(row['text']))
    vocabulary=[*parent.vocab,*sorted(additions-set(parent.vocab)-set(reserved_copy))]
    model=Translator(vocabulary,parent.academy).to(parent.device)
    state=model.state_dict()
    with torch.no_grad():
        for name,value in parent.state_dict().items():
            if name in VOCAB_ROWS:
                state[name][:len(parent.vocab)].copy_(value)
            else:
                state[name].copy_(value)
    model.load_state_dict(state,strict=True)
    return model


def supervised(model,source,target,direction,context):
    words,mem,pad=model.encode(source,direction,context)
    matches=[]
    vocab_targets=[]
    copy_flags=[]
    prefix=[model.ids['@start']]
    for word in [*target,'@end']:
        hits=[i>0 and value==word and not value.startswith('@') for i,value in enumerate(words)]
        # In reverse, teach occurrence copy for grounded payloads even when a value
        # also has a vocabulary row. Grammatical words still come from the vocabulary.
        use_copy=not word.startswith('@') and (direction=='@fwd' or any(hits) or word not in model.ids)
        if use_copy and not any(hits) or not use_copy and word not in model.ids:
            raise ValueError(f'Unsupported supervised token {word!r} in {direction}')
        vocab_targets.append(model.ids.get(word,1))
        copy_flags.append(use_copy)
        matches.append(hits)
        prefix.append(len(model.vocab)+hits.index(True) if use_copy else model.ids[word])
    ids=torch.tensor([prefix[:-1]],device=model.device)
    scores=masked(model,model.net.decode(mem,pad,ids),words,direction)
    # The existing marginal excludes irrelevant occurrences; the same inference mask is used above.
    # The loss expects finite logits when it evaluates inactive branches.
    scores=torch.nan_to_num(scores,neginf=-1e9)
    make=lambda values:torch.tensor([values],device=model.device)
    return pointer_marginal_loss(scores,len(model.vocab),make(vocab_targets),make(copy_flags),
                                 make(matches),label_smoothing=0.)
