"""NEXUS-002: independent LittleBit-inspired factors, not upstream code."""
from dataclasses import dataclass
import math
import torch
from torch import nn
from torch.nn import functional as F
from nexus.backbone import Nexus, Block
from nexus.config import ModelConfig

@dataclass(frozen=True)
class FactorConfig(ModelConfig):
    mode: str = 'dense'
    rank: int = 128
    def __post_init__(self):
        super().__post_init__()
        if self.mode not in ('dense','factor','binary') or not 1 <= self.rank <= self.width:
            raise ValueError('Invalid factor configuration')

ARMS=('control','factorized','binary','expanded_binary')
def arm_config(arm,small=False):
    if arm not in ARMS: raise ValueError(arm)
    width=(128 if arm=='expanded_binary' else 64) if small else (1024 if arm=='expanded_binary' else 512)
    return FactorConfig(width=width,heads=(width//16 if small else width//64),layers=2 if small else 8,
                        context=128 if small else 1024,ff_mult=2 if small else 4,rank=width//4,
                        mode={'control':'dense','factorized':'factor','binary':'binary','expanded_binary':'binary'}[arm])

def hard_sign(x):
    return torch.where(x>=0,torch.ones_like(x),-torch.ones_like(x))

def sign_ste(x):
    soft=x.tanh()
    return hard_sign(x)+(soft-soft.detach())

class FactorLinear(nn.Module):
    def __init__(self,ni,no,rank,binary):
        super().__init__(); self.ni=ni; self.no=no; self.rank=rank; self.binary=binary
        self.left=nn.Parameter(torch.randn(no,rank)); self.right=nn.Parameter(torch.randn(rank,ni))
        self.row=nn.Parameter(torch.ones(no)); self.col=nn.Parameter(torch.ones(ni))
        self.latent=nn.Parameter(torch.full((rank,),.02/math.sqrt(rank)))
        self.bias=nn.Parameter(torch.zeros(no))
    def factors(self):
        if not self.binary: return self.left,self.right
        if self.training and torch.is_grad_enabled(): return sign_ste(self.left),sign_ste(self.right)
        return hard_sign(self.left),hard_sign(self.right)
    def forward(self,x):
        a,b=self.factors()
        return F.linear(F.linear(x*self.col,b)*self.latent,a)*self.row+self.bias
    def effective_weight(self):
        a,b=self.factors(); return (self.row[:,None]*a*self.latent) @ (b*self.col)

class FactorNexus(Nexus):
    def __init__(self,c):
        # Construct baseline first: same initial embeddings/norms for equal widths, same seed.
        super().__init__(c)
        if c.mode!='dense':
            for block in self.blocks:
                for parent,key in ((block.attn,'qkv'),(block.attn,'out'),(block.ff,'0'),(block.ff,'2')):
                    old=getattr(parent,key); setattr(parent,key,FactorLinear(old.in_features,old.out_features,c.rank,c.mode=='binary'))
    def storage(self):
        actual=sum(p.numel() for p in self.parameters()); bits=actual*32; binary=0; dense=actual
        for m in self.modules():
            if isinstance(m,FactorLinear):
                n=m.left.numel()+m.right.numel(); dense+=m.no*m.ni-n-m.row.numel()-m.col.numel()-m.latent.numel()
                if m.binary: binary+=n; bits-=32*n; bits+=8*((m.left.numel()+7)//8+(m.right.numel()+7)//8)
        return {'parameters':actual,'dense_equivalent_parameters':dense,'binary_factor_values':binary,
                'fp32_parameter_bytes':actual*4,'packed_payload_bytes':bits//8,'dense_equivalent_bytes':dense*4}

def pack(x):
    flat=(x.detach().cpu().reshape(-1)>=0).to(torch.uint8); n=flat.numel()
    if n%8: flat=F.pad(flat,(0,8-n%8))
    shifts=torch.arange(8,dtype=torch.int64)
    return (flat.reshape(-1,8).to(torch.int64)<<shifts).sum(1).to(torch.uint8)

def unpack(bits,shape):
    n=math.prod(shape)
    if bits.dtype!=torch.uint8 or bits.ndim!=1 or bits.numel()!=(n+7)//8: raise ValueError('Invalid packed tensor')
    return (((bits.to(torch.int64)[:,None]>>torch.arange(8))&1).flatten()[:n].float()*2-1).reshape(shape)

@torch.no_grad()
def packed_state(model):
    if model.config.mode!='binary': raise ValueError('Binary export only')
    keys={f'{name}.{k}' for name,m in model.named_modules() if isinstance(m,FactorLinear) for k in ('left','right')}
    return {'schema':1,'config':vars(model.config).copy(),'packed':{k:pack(v) for k,v in model.state_dict().items() if k in keys},
            'shapes':{k:list(v.shape) for k,v in model.state_dict().items() if k in keys},
            'float':{k:v.detach().cpu() for k,v in model.state_dict().items() if k not in keys}}

def restore_packed(state):
    if state['schema']!=1: raise ValueError('Unknown packed schema')
    model=FactorNexus(FactorConfig(**state['config']))
    expected={f'{name}.{k}' for name,m in model.named_modules() if isinstance(m,FactorLinear) for k in ('left','right')}
    if model.config.mode!='binary' or set(state['packed'])!=expected or set(state['shapes'])!=expected or expected & set(state['float']): raise ValueError('Invalid packed keys')
    model.load_state_dict({**state['float'],**{k:unpack(v,state['shapes'][k]) for k,v in state['packed'].items()}},strict=True)
    return model.eval()
