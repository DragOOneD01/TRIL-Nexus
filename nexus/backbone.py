"""Independent decoder-only causal transformer; no Holodiff dependency."""
import torch
from torch import nn
from torch.nn import functional as F

class CausalAttention(nn.Module):
    def __init__(self,c):
        super().__init__(); self.heads=c.heads; self.dim=c.width//c.heads
        self.qkv=nn.Linear(c.width,3*c.width); self.out=nn.Linear(c.width,c.width)
    def forward(self,x):
        b,t,d=x.shape
        q,k,v=self.qkv(x).reshape(b,t,3,self.heads,self.dim).permute(2,0,3,1,4).unbind(0)
        # Explicit causal attention; predictable FP32 path on Pascal, no FlashAttention dependency.
        score=(q @ k.transpose(-2,-1)) * (self.dim ** -0.5)
        future=torch.ones((t,t),device=x.device,dtype=torch.bool).triu(1)
        prob=score.masked_fill(future,float('-inf')).softmax(-1)
        return self.out((prob @ v).transpose(1,2).contiguous().reshape(b,t,d))

class Block(nn.Module):
    def __init__(self,c):
        super().__init__(); self.norm1=nn.LayerNorm(c.width); self.attn=CausalAttention(c); self.norm2=nn.LayerNorm(c.width)
        self.ff=nn.Sequential(nn.Linear(c.width,c.width*c.ff_mult),nn.GELU(),nn.Linear(c.width*c.ff_mult,c.width))
    def forward(self,x):
        x=x+self.attn(self.norm1(x)); return x+self.ff(self.norm2(x))

class Nexus(nn.Module):
    def __init__(self,c):
        super().__init__(); self.config=c
        self.token=nn.Embedding(c.vocab_size,c.width); self.position=nn.Embedding(c.context,c.width)
        self.blocks=nn.ModuleList(Block(c) for _ in range(c.layers)); self.norm=nn.LayerNorm(c.width)
        self.apply(self._init)
    @staticmethod
    def _init(m):
        if isinstance(m,(nn.Linear,nn.Embedding)):
            nn.init.normal_(m.weight,std=.02)
            if isinstance(m,nn.Linear): nn.init.zeros_(m.bias)
    def hidden(self,ids):
        if ids.ndim != 2 or not 1 <= ids.shape[1] <= self.config.context: raise ValueError('Invalid sequence shape/context')
        x=self.token(ids)+self.position(torch.arange(ids.shape[1],device=ids.device))
        for block in self.blocks: x=block(x)
        return self.norm(x)
    def forward(self,ids):
        # Tied input/output weights, no duplicate vocabulary matrix.
        return F.linear(self.hidden(ids),self.token.weight)
    def parameter_count(self): return sum(p.numel() for p in self.parameters())
