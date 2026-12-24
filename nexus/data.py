import torch
from .tokenizer import ByteTokenizer

TOK=ByteTokenizer()

def batch(rows,context,device):
    seq=[TOK.sequence(r.prompt,r.answer) for r in rows]
    if max(map(len,seq))-1>context: raise ValueError('Example exceeds context')
    length=max(map(len,seq))-1
    x=torch.full((len(rows),length),TOK.PAD,dtype=torch.long)
    y=torch.full_like(x,-100)
    for i,(r,s) in enumerate(zip(rows,seq)):
        x[i,:len(s)-1]=torch.tensor(s[:-1]); start=len(TOK.prompt(r.prompt))-1
        y[i,start:len(s)-1]=torch.tensor(s[start+1:])
    return x.to(device),y.to(device)
