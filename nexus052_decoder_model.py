"""NEXUS-052B: 100% Native PyTorch TRIL Autoregressive Decoder (`TRILNativeDecoder`) + Native BPE Tokenizer.

Zero external LLM weights, zero foreign model dependencies. Built cleanly from scratch in PyTorch:
  - Native 4,096-token Byte-Level BPE tokenizer trained directly on the TRIL corpus (`tokenizers`).
  - Causal Transformer Decoder (`8` layers, `d_model=384`, `n_heads=6`, `d_ff=1024` SwiGLU,
    Pre-RMSNorm, Rotary Positional Embeddings [RoPE], PyTorch 2 SDPA Flash/Causal Attention,
    weight-tied token embeddings & LM head, ~16.5M parameters).
  - Bounded VRAM (< 1.5 GB FP16 on GTX 1060 6GB) and fast autoregressive generation with top-k,
    top-p (nucleus), temperature, and repetition penalty.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from pathlib import Path
from typing import Any

from tokenizers import Tokenizer, decoders, models, pre_tokenizers, trainers
import torch
from torch import nn
from torch.nn import functional as F

SPECIAL_TOKENS = [
    "<|pad|>",
    "<|bos|>",
    "<|eos|>",
    "[MODE: SYNTHESIS]",
    "[MODE: PHILOSOPHY]",
    "[MODE: EPISTEMIC]",
    "[QUESTION]",
    "[EVIDENCE]",
    "[VERDICT]",
    "[ANSWER]",
]


@dataclass
class DecoderConfig:
    vocab_size: int = 4096
    d_model: int = 384
    n_heads: int = 6
    n_layers: int = 8
    d_ff: int = 1024
    max_seq_len: int = 384
    dropout: float = 0.08
    pad_id: int = 0
    bos_id: int = 1
    eos_id: int = 2


def train_native_bpe_tokenizer(text_files: list[Path], out_path: Path, vocab_size: int = 4096) -> Tokenizer:
    """Train a compact 100% native Byte-Level BPE tokenizer on our corpus."""
    tok = Tokenizer(models.BPE(unk_token="<|pad|>"))
    tok.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    tok.decoder = decoders.ByteLevel()
    trainer = trainers.BpeTrainer(
        vocab_size=vocab_size,
        min_frequency=2,
        special_tokens=SPECIAL_TOKENS,
        initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
    )
    tok.train([str(p) for p in text_files], trainer=trainer)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tok.save(str(out_path))
    return tok


def load_native_tokenizer(path: Path) -> Tokenizer:
    return Tokenizer.from_file(str(path))


class RMSNorm(nn.Module):
    def __init__(self, dim: int, eps: float = 1e-6):
        super().__init__()
        self.weight = nn.Parameter(torch.ones(dim))
        self.eps = eps

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        norm = x.pow(2).mean(dim=-1, keepdim=True).add(self.eps).rsqrt()
        return x * norm * self.weight


def _precompute_rope(head_dim: int, max_seq_len: int, theta: float = 10000.0) -> tuple[torch.Tensor, torch.Tensor]:
    freqs = 1.0 / (theta ** (torch.arange(0, head_dim, 2, dtype=torch.float32) / head_dim))
    t = torch.arange(max_seq_len, dtype=torch.float32)
    angles = torch.outer(t, freqs)
    return torch.cos(angles), torch.sin(angles)


def _apply_rope(x: torch.Tensor, cos: torch.Tensor, sin: torch.Tensor) -> torch.Tensor:
    # x: (B, H, T, D)
    T = x.size(2)
    c = cos[:T].unsqueeze(0).unsqueeze(0).to(dtype=x.dtype, device=x.device)
    s = sin[:T].unsqueeze(0).unsqueeze(0).to(dtype=x.dtype, device=x.device)
    x1 = x[..., 0::2]
    x2 = x[..., 1::2]
    out1 = x1 * c - x2 * s
    out2 = x1 * s + x2 * c
    return torch.stack((out1, out2), dim=-1).flatten(-2)


class CausalSelfAttention(nn.Module):
    def __init__(self, cfg: DecoderConfig):
        super().__init__()
        assert cfg.d_model % cfg.n_heads == 0
        self.n_heads = cfg.n_heads
        self.head_dim = cfg.d_model // cfg.n_heads
        self.qkv = nn.Linear(cfg.d_model, 3 * cfg.d_model, bias=False)
        self.proj = nn.Linear(cfg.d_model, cfg.d_model, bias=False)
        self.dropout = cfg.dropout

    def forward(self, x: torch.Tensor, cos: torch.Tensor, sin: torch.Tensor) -> torch.Tensor:
        B, T, C = x.shape
        qkv = self.qkv(x).view(B, T, 3, self.n_heads, self.head_dim)
        q, k, v = qkv.unbind(dim=2)  # each (B, T, H, D)
        q = _apply_rope(q.transpose(1, 2), cos, sin)
        k = _apply_rope(k.transpose(1, 2), cos, sin)
        v = v.transpose(1, 2)
        y = F.scaled_dot_product_attention(
            q, k, v,
            attn_mask=None,
            dropout_p=self.dropout if self.training else 0.0,
            is_causal=True,
        )
        y = y.transpose(1, 2).contiguous().view(B, T, C)
        return self.proj(y)


class SwiGLUFFN(nn.Module):
    def __init__(self, cfg: DecoderConfig):
        super().__init__()
        self.w_gate = nn.Linear(cfg.d_model, cfg.d_ff, bias=False)
        self.w_up = nn.Linear(cfg.d_model, cfg.d_ff, bias=False)
        self.w_down = nn.Linear(cfg.d_ff, cfg.d_model, bias=False)
        self.drop = nn.Dropout(cfg.dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.drop(self.w_down(F.silu(self.w_gate(x)) * self.w_up(x)))


class DecoderBlock(nn.Module):
    def __init__(self, cfg: DecoderConfig):
        super().__init__()
        self.norm1 = RMSNorm(cfg.d_model)
        self.attn = CausalSelfAttention(cfg)
        self.norm2 = RMSNorm(cfg.d_model)
        self.ffn = SwiGLUFFN(cfg)

    def forward(self, x: torch.Tensor, cos: torch.Tensor, sin: torch.Tensor) -> torch.Tensor:
        x = x + self.attn(self.norm1(x), cos, sin)
        x = x + self.ffn(self.norm2(x))
        return x


class TRILNativeDecoder(nn.Module):
    """100% Native TRIL Causal Transformer Decoder (weight-tied BPE embeddings + RoPE + SwiGLU)."""

    def __init__(self, cfg: DecoderConfig):
        super().__init__()
        self.cfg = cfg
        self.tok_emb = nn.Embedding(cfg.vocab_size, cfg.d_model)
        self.drop = nn.Dropout(cfg.dropout)
        self.blocks = nn.ModuleList([DecoderBlock(cfg) for _ in range(cfg.n_layers)])
        self.norm_f = RMSNorm(cfg.d_model)
        self.lm_head = nn.Linear(cfg.d_model, cfg.vocab_size, bias=False)
        # Weight tying cuts embedding parameter bloat in half and speeds convergence!
        self.lm_head.weight = self.tok_emb.weight

        cos, sin = _precompute_rope(cfg.d_model // cfg.n_heads, cfg.max_seq_len)
        self.register_buffer("rope_cos", cos, persistent=False)
        self.register_buffer("rope_sin", sin, persistent=False)
        self.apply(self._init_weights)

    def _init_weights(self, m: nn.Module) -> None:
        if isinstance(m, nn.Linear):
            nn.init.normal_(m.weight, mean=0.0, std=0.02)
        elif isinstance(m, nn.Embedding):
            nn.init.normal_(m.weight, mean=0.0, std=0.02)

    def count_parameters(self) -> int:
        return sum(p.numel() for p in self.parameters())

    def forward(self, input_ids: torch.Tensor, labels: torch.Tensor | None = None) -> tuple[torch.Tensor, torch.Tensor | None]:
        x = self.drop(self.tok_emb(input_ids))
        for blk in self.blocks:
            x = blk(x, self.rope_cos, self.rope_sin)
        logits = self.lm_head(self.norm_f(x))
        loss = None
        if labels is not None:
            shift_logits = logits[:, :-1, :].contiguous()
            shift_labels = labels[:, 1:].contiguous()
            loss = F.cross_entropy(
                shift_logits.view(-1, shift_logits.size(-1)),
                shift_labels.view(-1),
                ignore_index=-100,
            )
        return logits, loss

    @torch.no_grad()
    def generate(
        self,
        tokenizer: Tokenizer,
        prompt: str,
        max_new_tokens: int = 140,
        temperature: float = 0.72,
        top_k: int = 40,
        top_p: float = 0.90,
        repetition_penalty: float = 1.18,
        device: torch.device | str = "cuda",
    ) -> str:
        self.eval()
        dev = torch.device(device)
        ids = [self.cfg.bos_id] + tokenizer.encode(prompt).ids
        max_prompt = self.cfg.max_seq_len - min(max_new_tokens, 64) - 2
        if len(ids) > max_prompt:
            ids = ids[:1] + ids[-(max_prompt - 1):]
        x = torch.tensor([ids], dtype=torch.long, device=dev)
        prompt_len = x.size(1)

        for _ in range(max_new_tokens):
            if x.size(1) >= self.cfg.max_seq_len:
                break
            logits, _ = self(x)
            next_logits = logits[0, -1, :].float()

            # Repetition penalty over generated tokens
            if repetition_penalty > 1.0 and x.size(1) > prompt_len:
                recent = set(x[0, max(prompt_len, x.size(1) - 64):].tolist())
                for tid in recent:
                    if next_logits[tid] > 0:
                        next_logits[tid] /= repetition_penalty
                    else:
                        next_logits[tid] *= repetition_penalty

            next_logits[self.cfg.pad_id] = -1e9
            next_logits[self.cfg.bos_id] = -1e9

            if temperature <= 0.05:
                next_id = int(next_logits.argmax().item())
            else:
                next_logits = next_logits / temperature
                if top_k > 0:
                    vals, _ = torch.topk(next_logits, min(top_k, next_logits.size(-1)))
                    next_logits[next_logits < vals[-1]] = -1e9
                probs = F.softmax(next_logits, dim=-1)
                if 0.0 < top_p < 1.0:
                    sorted_probs, sorted_idx = torch.sort(probs, descending=True)
                    cum = torch.cumsum(sorted_probs, dim=-1)
                    mask = cum > top_p
                    mask[..., 1:] = mask[..., :-1].clone()
                    mask[..., 0] = False
                    sorted_probs[mask] = 0.0
                    sorted_probs = sorted_probs / sorted_probs.sum().clamp_min(1e-8)
                    pick = torch.multinomial(sorted_probs, num_samples=1)
                    next_id = int(sorted_idx[pick].item())
                else:
                    next_id = int(torch.multinomial(probs, num_samples=1).item())

            if next_id == self.cfg.eos_id:
                break
            x = torch.cat([x, torch.tensor([[next_id]], dtype=torch.long, device=dev)], dim=1)

        gen_ids = x[0, prompt_len:].tolist()
        return tokenizer.decode(gen_ids, skip_special_tokens=True).strip()


def save_decoder_checkpoint(model: TRILNativeDecoder, path: Path, meta: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({
        "config": asdict(model.cfg),
        "state_dict": model.state_dict(),
        "meta": meta,
    }, path)


def load_decoder_checkpoint(path: Path, device: torch.device | str = "cuda") -> tuple[TRILNativeDecoder, dict[str, Any]]:
    ckpt = torch.load(path, map_location=device, weights_only=False)
    cfg = DecoderConfig(**ckpt["config"])
    model = TRILNativeDecoder(cfg).to(device)
    model.load_state_dict(ckpt["state_dict"])
    model.eval()
    return model, ckpt.get("meta", {})
