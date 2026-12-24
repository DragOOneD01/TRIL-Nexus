"""Native rank growth with packed frozen factors and recomputed input gradients.
No dense weight matrix, no persistent unpacked frozen weights, no binary GEMM claim.
"""
import math
from dataclasses import dataclass
import torch
from torch import nn
from torch.nn import functional as F
from nexus.backbone import Nexus, Block, CausalAttention
from nexus.config import ModelConfig
from nexus.factorized.model import pack, sign_ste, hard_sign

@dataclass(frozen=True)
class GrowthConfig(ModelConfig):
    rank: int = 128
    def __post_init__(self):
        super().__post_init__()
        if self.rank < 1 or self.rank > self.width: raise ValueError('Invalid rank')

def unpack_local(bits, shape, dtype=torch.float32):
    # Little-endian bits; temporary tensors are local to one factor.
    shifts=torch.arange(8,device=bits.device,dtype=torch.int32)
    return (((bits.to(torch.int32)[:,None] >> shifts)&1).flatten()[:math.prod(shape)].to(dtype)*2-1).reshape(shape)

def product(x,a,b,row,col,scale):
    return F.linear(F.linear(x*col,b)*scale,a)*row

class FrozenProduct(torch.autograd.Function):
    @staticmethod
    def forward(ctx,x,left,right,row,col,scale):
        ctx.save_for_backward(left,right,row,col,scale)
        a=unpack_local(left,(row.numel(),scale.numel()),x.dtype)
        b=unpack_local(right,(scale.numel(),col.numel()),x.dtype)
        return product(x,a,b,row,col,scale)
    @staticmethod
    def backward(ctx,grad):
        left,right,row,col,scale=ctx.saved_tensors
        a=unpack_local(left,(row.numel(),scale.numel()),grad.dtype)
        b=unpack_local(right,(scale.numel(),col.numel()),grad.dtype)
        dx=F.linear(F.linear(grad*row,a.T)*scale,b.T)*col
        return dx,None,None,None,None,None

class Plastic(nn.Module):
    def __init__(self,ni,no,rank,initial_gate):
        super().__init__(); self.ni=ni; self.no=no; self.rank=rank
        self.left=nn.Parameter(torch.randn(no,rank)); self.right=nn.Parameter(torch.randn(rank,ni))
        self.row=nn.Parameter(torch.ones(no)); self.col=nn.Parameter(torch.ones(ni))
        self.latent=nn.Parameter(torch.ones(rank)); self.gate=nn.Parameter(torch.tensor(float(initial_gate)))
        self.base_scale=.02/math.sqrt(rank)
    def forward(self,x):
        fn=sign_ste if self.training and torch.is_grad_enabled() else hard_sign
        return product(x,fn(self.left),fn(self.right),self.row,self.col,self.latent*self.base_scale)*self.gate

class Consolidated(nn.Module):
    def __init__(self,ni,no,rank):
        super().__init__(); self.rank=rank
        self.register_buffer('left',torch.zeros((no*rank+7)//8,dtype=torch.uint8))
        self.register_buffer('right',torch.zeros((rank*ni+7)//8,dtype=torch.uint8))
        self.register_buffer('row',torch.ones(no)); self.register_buffer('col',torch.ones(ni))
        self.register_buffer('scale',torch.ones(rank)); self.register_buffer('gate',torch.ones(()))
    @classmethod
    @torch.no_grad()
    def from_plastic(cls,p):
        m=cls(p.ni,p.no,p.rank).to(p.left.device)
        m.left.copy_(pack(p.left)); m.right.copy_(pack(p.right))
        m.row.copy_(p.row); m.col.copy_(p.col); m.scale.copy_(p.latent*p.base_scale); m.gate.copy_(p.gate)
        return m
    def forward(self,x):
        return FrozenProduct.apply(x,self.left,self.right,self.row,self.col,self.scale)*self.gate

class GrowingLinear(nn.Module):
    def __init__(self,ni,no,rank,frozen,active):
        super().__init__(); self.ni=ni; self.no=no; self.rank=rank
        self.bias=nn.Parameter(torch.zeros(no),requires_grad=frozen==0)
        self.frozen=nn.ModuleList(Consolidated(ni,no,rank) for _ in range(frozen))
        self.plastic=Plastic(ni,no,rank,0 if frozen else 1) if active else None
    def forward(self,x):
        y=None
        for m in self.frozen:
            z=m(x); y=z if y is None else y+z
        if self.plastic is not None:
            z=self.plastic(x); y=z if y is None else y+z
        return y+self.bias
    def grow(self):
        if self.plastic is not None or not len(self.frozen): raise RuntimeError('Consolidate first')
        self.plastic=Plastic(self.ni,self.no,self.rank,0).to(self.bias.device)
    def consolidate(self):
        if self.plastic is None: raise RuntimeError('No plastic branch')
        self.frozen.append(Consolidated.from_plastic(self.plastic)); self.plastic=None; self.bias.requires_grad_(False)

class GrowthNexus(Nexus):
    def __init__(self,c,frozen=0,active=True):
        # Do not call dense Nexus/Block constructors: even initial allocation is factorized.
        nn.Module.__init__(self); self.config=c; self.frozen_count=frozen; self.active=active
        if frozen<0 or (not frozen and not active): raise ValueError('Invalid topology')
        self.token=nn.Embedding(c.vocab_size,c.width); self.position=nn.Embedding(c.context,c.width)
        self.blocks=nn.ModuleList()
        def lin(ni,no): return GrowingLinear(ni,no,c.rank,frozen,active)
        for _ in range(c.layers):
            b=Block.__new__(Block); nn.Module.__init__(b)
            b.norm1=nn.LayerNorm(c.width); b.norm2=nn.LayerNorm(c.width)
            b.attn=CausalAttention.__new__(CausalAttention); nn.Module.__init__(b.attn)
            b.attn.heads=c.heads; b.attn.dim=c.width//c.heads
            b.attn.qkv=lin(c.width,3*c.width); b.attn.out=lin(c.width,c.width)
            b.ff=nn.Sequential(lin(c.width,c.width*c.ff_mult),nn.GELU(),lin(c.width*c.ff_mult,c.width)); self.blocks.append(b)
        self.norm=nn.LayerNorm(c.width); self.apply(self._init)
        if frozen:
            for p in self.parameters(): p.requires_grad_(False)
            for m in self.linears():
                if m.plastic is not None: m.plastic.requires_grad_(True)
    def linears(self): return [m for m in self.modules() if isinstance(m,GrowingLinear)]
    def grow(self):
        if self.active: raise RuntimeError('Already active')
        for m in self.linears(): m.grow()
        self.active=True
    def consolidate(self):
        if not self.active: raise RuntimeError('Already consolidated')
        for m in self.linears(): m.consolidate()
        self.frozen_count+=1; self.active=False; self.requires_grad_(False)
    def topology(self): return {'frozen':self.frozen_count,'active':self.active}
    def storage(self):
        params=list(self.parameters()); buffers=list(self.buffers()); train=[p for p in params if p.requires_grad]
        packed=sum(m.left.numel()+m.right.numel() for m in self.modules() if isinstance(m,Consolidated))
        logical=sum((m.ni+m.no)*m.rank*(len(m.frozen)+int(m.plastic is not None)) for m in self.linears())
        return {'rank_total_per_matrix':self.config.rank*(self.frozen_count+int(self.active)),
                'rank_plastic_per_matrix':self.config.rank*int(self.active),'factor_values':logical,
                'trainable_parameters':sum(p.numel() for p in train),'packed_factor_bytes':packed,
                'resident_tensor_bytes':sum(p.numel()*p.element_size() for p in params+buffers),
                'trainable_grad_adam_bytes_estimate':sum(p.numel()*p.element_size()*3 for p in train)}
