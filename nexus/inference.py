import torch
from .data import TOK

@torch.no_grad()
def generate(model,prompts,device,max_new=4):
    """Batched greedy byte decoding, exact EOS accounting; no answer access."""
    if not prompts: return []
    seq=[TOK.prompt(p) for p in prompts]
    if max(map(len,seq))+max_new>model.config.context: raise ValueError('Generation exceeds context budget')
    output=[[] for _ in seq]; finished=[False]*len(seq)
    for _ in range(max_new):
        length=max(map(len,seq)); x=torch.full((len(seq),length),TOK.PAD,dtype=torch.long,device=device)
        for i,s in enumerate(seq): x[i,:len(s)]=torch.tensor(s,device=device)
        logits=model(x)[torch.arange(len(seq),device=device),torch.tensor([len(s)-1 for s in seq],device=device)]
        # No answer alphabet constraint: all bytes and EOS are available.
        logits[:,[TOK.PAD,TOK.BOS,TOK.SEP]]=float('-inf')
        chosen=logits.argmax(-1).tolist()
        for i,t in enumerate(chosen):
            if finished[i]: continue
            if t==TOK.EOS: finished[i]=True
            else: output[i].append(t); seq[i].append(t)
        if all(finished): break
    return [{'bytes':ids,'text':bytes(ids).decode('utf-8',errors='replace'),'eos':done} for ids,done in zip(output,finished)]

@torch.no_grad()
def evaluate(model,rows,device,batch_size=16,max_new=4):
    was=model.training; model.eval(); predictions=[]
    try:
        for start in range(0,len(rows),batch_size):
            chunk=rows[start:start+batch_size]
            for r,p in zip(chunk,generate(model,[r.prompt for r in chunk],device,max_new)):
                predictions.append({'prompt':r.prompt,'expected':r.answer,'family':r.family,'fact':r.fact,**p,
                                    'correct':p['eos'] and p['bytes']==TOK.encode(r.answer)})
    finally: model.train(was)
    by={}
    for p in predictions:
        b=by.setdefault(p['family'],{'correct':0,'total':0}); b['correct']+=int(p['correct']); b['total']+=1
    return {'correct':sum(p['correct'] for p in predictions),'total':len(predictions),'by_family':by,'predictions':predictions}
