import os, random, math
import torch
from torch.nn import functional as F
from .data import batch

def setup(seed,device,threads=4,deterministic=True):
    # Must be set before CUDA context / cuBLAS work.
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
    torch.set_num_threads(threads)
    random.seed(seed); torch.manual_seed(seed)
    if device.type=='cuda': torch.cuda.manual_seed_all(seed)
    torch.use_deterministic_algorithms(deterministic)
    torch.backends.cudnn.benchmark=False
    torch.backends.cudnn.deterministic=deterministic
    torch.backends.cuda.matmul.allow_tf32=False

def device_for(name):
    if name=='auto': name='cuda' if torch.cuda.is_available() else 'cpu'
    if name=='cuda' and not torch.cuda.is_available(): raise RuntimeError('CUDA requested but unavailable')
    return torch.device(name)

def make_optimizer(model,cfg):
    return torch.optim.AdamW(model.parameters(),lr=cfg.lr,weight_decay=cfg.weight_decay,foreach=False,fused=False)

def sample_rows(rows,sampler,n):
    copies,positions=rows
    # Equal family exposure in expectation; no validation/exam input.
    return [sampler.choice(copies if (i%2==0) else positions) for i in range(n)] if n%2==0 else [sampler.choice(copies if sampler.randrange(2)==0 else positions) for _ in range(n)]

def update(model,opt,rows,cfg,device):
    model.train(); opt.zero_grad(set_to_none=True)
    x,y=batch(rows,model.config.context,device)
    loss=F.cross_entropy(model(x).reshape(-1,model.config.vocab_size),y.reshape(-1),ignore_index=-100)
    if not torch.isfinite(loss): raise FloatingPointError('Nonfinite loss; last checkpoint retained')
    loss.backward()
    norm=torch.nn.utils.clip_grad_norm_(model.parameters(),cfg.grad_clip,error_if_nonfinite=True)
    opt.step()
    return float(loss.detach()),float(norm),int((y!=-100).sum().item()),int((x!=256).sum().item())
