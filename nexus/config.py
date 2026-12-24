from dataclasses import dataclass, asdict
import json, hashlib

@dataclass(frozen=True)
class ModelConfig:
    vocab_size: int = 260
    context: int = 1024
    width: int = 512
    heads: int = 8
    layers: int = 8
    ff_mult: int = 4
    def __post_init__(self):
        if self.vocab_size != 260 or min(self.context,self.width,self.heads,self.layers,self.ff_mult) <= 0 or self.width % self.heads:
            raise ValueError('Invalid model config (byte vocabulary requires 260 symbols)')

@dataclass(frozen=True)
class TrainConfig:
    steps: int = 512
    batch: int = 8
    lr: float = 3e-4
    seed: int = 42
    eval_every: int = 64
    grad_clip: float = 1.0
    weight_decay: float = 0.01
    deterministic: bool = True
    def __post_init__(self):
        if min(self.steps,self.batch,self.eval_every) <= 0 or self.lr <= 0 or self.grad_clip <= 0 or self.weight_decay < 0:
            raise ValueError('Invalid train config')

def profile(name):
    if name == 'micro': return ModelConfig()
    if name == 'smoke': return ModelConfig(context=128,width=64,heads=4,layers=2,ff_mult=2)
    raise ValueError(name)

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
