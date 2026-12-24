"""NEXUS-071R4R3A: Fixed Native TRIL GrowthLinear (1-bit STE Plastic + Packed Consolidated) Relational Grounder.

Fixes the 2 architectural bottlenecks identified in NEXUS-071R4R2:
  1. `GrowingLinear` 1-bit (`rank=64`) is used strictly in the internal Growth backbone blocks
     (`qkv`, `out`, `ff1`, `ff2` — matching `nexus/growth/model.py` `GrowthNexus` & `nexus005r6.py`),
     while output classification & `005R7` Biaffine relational heads use full-rank linear projections
     (eliminating the `rank=6..11` bottleneck that crushed relational F1 in R4R2).
  2. When `.grow()` attaches a fresh `Plastic` branch for the next Academy lesson, its gate is
     initialized to `0.15` (instead of `0.0`) so `sign_ste` gradients flow immediately into the new
     1-bit factors without stalling at zero!
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import torch
from torch import nn
import torch.nn.functional as F

from nexus.growth.model import GrowingLinear
import nexus071r3_grounder as gr71r3
import nexus071r4_relational_grounder as r4

ROOT = Path(__file__).resolve().parent
DEFAULT_RUN_DIR = ROOT / "runs" / "NEXUS-071R4R3-GROWTH-ACADEMY"
DEFAULT_CKPT = DEFAULT_RUN_DIR / "selected.pt"

TOKEN_ROLES = r4.TOKEN_ROLES
SENT_ROLES = r4.SENT_ROLES
REL_TYPES = r4.REL_TYPES
HASH_BUCKETS = r4.HASH_BUCKETS


class BidirectionalGrowthAttentionR3(nn.Module):
    """Native TRIL multi-head bidirectional attention using `GrowingLinear` (`rank=64`)."""

    def __init__(self, width: int, heads: int, rank: int, frozen: int = 0, active: bool = True):
        super().__init__()
        assert width % heads == 0
        self.heads = heads
        self.dim = width // heads
        self.qkv = GrowingLinear(width, 3 * width, rank, frozen, active)
        self.out = GrowingLinear(width, width, rank, frozen, active)

    def forward(self, x: torch.Tensor, pad_mask: torch.Tensor) -> torch.Tensor:
        B, T, C = x.shape
        q, k, v = self.qkv(x).chunk(3, dim=-1)
        q = q.view(B, T, self.heads, self.dim).transpose(1, 2)
        k = k.view(B, T, self.heads, self.dim).transpose(1, 2)
        v = v.view(B, T, self.heads, self.dim).transpose(1, 2)
        attn_mask = (~pad_mask)[:, None, None, :]
        y = F.scaled_dot_product_attention(q, k, v, attn_mask=attn_mask, dropout_p=0.05 if self.training else 0.0)
        y = y.transpose(1, 2).contiguous().view(B, T, C)
        return self.out(y)


class BidirectionalGrowthBlockR3(nn.Module):
    """Native TRIL Pre-Norm Growth Block (`GrowingLinear` 1-bit backbone, matching `GrowthNexus`)."""

    def __init__(self, width: int, heads: int, ff_mult: int, rank: int, frozen: int = 0, active: bool = True):
        super().__init__()
        self.norm1 = nn.LayerNorm(width)
        self.attn = BidirectionalGrowthAttentionR3(width, heads, rank, frozen, active)
        self.norm2 = nn.LayerNorm(width)
        self.ff1 = GrowingLinear(width, width * ff_mult, rank, frozen, active)
        self.ff2 = GrowingLinear(width * ff_mult, width, rank, frozen, active)

    def forward(self, x: torch.Tensor, pad_mask: torch.Tensor) -> torch.Tensor:
        x = x + self.attn(self.norm1(x), pad_mask)
        x = x + self.ff2(F.gelu(self.ff1(self.norm2(x))))
        return x


class NativeGrowthRelationalGrounderR3(nn.Module):
    """1-Bit GrowthLinear Backbone (`rank=64`) + Full-Rank Biaffine Binding + 005R6 Soft Feedback."""

    def __init__(
        self,
        width: int = 192,
        heads: int = 6,
        layers1: int = 3,
        layers2: int = 2,
        ff_mult: int = 3,
        rank: int = 64,
        max_len: int = 256,
        max_sents: int = 24,
        frozen: int = 0,
        active: bool = True,
    ):
        super().__init__()
        self.width = width
        self.heads = heads
        self.layers1 = layers1
        self.layers2 = layers2
        self.ff_mult = ff_mult
        self.rank = rank
        self.max_len = max_len
        self.max_sents = max_sents
        self.frozen_count = frozen
        self.active = active

        # Input embeddings (hashed word + char-trigram prefix/suffix + orthographic + position + sentence)
        self.word_emb = nn.Embedding(HASH_BUCKETS, width, padding_idx=0)
        self.pref_emb = nn.Embedding(HASH_BUCKETS, width, padding_idx=0)
        self.suff_emb = nn.Embedding(HASH_BUCKETS, width, padding_idx=0)
        self.ortho_proj = nn.Linear(2, width)
        self.pos_emb = nn.Embedding(max_len, width)
        self.sent_emb = nn.Embedding(max_sents, width)

        # Pass 1: Native 1-Bit GrowthLinear Backbone (`rank=64`)
        self.blocks1 = nn.ModuleList([
            BidirectionalGrowthBlockR3(width, heads, ff_mult, rank, frozen, active) for _ in range(layers1)
        ])
        self.norm1 = nn.LayerNorm(width)
        # Output heads: full-rank linear + Biaffine (matches `005R6`/`005R7` design — no rank=6 bottleneck!)
        self.coarse_tok_head = nn.Linear(width, len(TOKEN_ROLES))
        self.coarse_sent_head = nn.Linear(width, len(SENT_ROLES))
        self.coarse_rel_head = r4.BiaffineRelationHead(width, d_rel=96, num_rels=len(REL_TYPES))

        # 005R6 Soft-Feedback continuous role + relational message injection
        self.role_fb_emb = nn.Linear(len(TOKEN_ROLES), width, bias=False)
        self.rel_msg_proj = nn.Linear(width, width, bias=False)

        # Pass 2: Native 1-Bit GrowthLinear Refinement Backbone (`rank=64`)
        self.blocks2 = nn.ModuleList([
            BidirectionalGrowthBlockR3(width, heads, ff_mult, rank, frozen, active) for _ in range(layers2)
        ])
        self.norm2 = nn.LayerNorm(width)
        self.fine_tok_head = nn.Linear(width, len(TOKEN_ROLES))
        self.fine_sent_head = nn.Linear(width, len(SENT_ROLES))
        self.fine_rel_head = r4.BiaffineRelationHead(width, d_rel=96, num_rels=len(REL_TYPES))

    def growing_linears(self) -> list[GrowingLinear]:
        return [m for m in self.modules() if isinstance(m, GrowingLinear)]

    def consolidate(self) -> None:
        """Pack mastered Plastic 1-bit backbone branches into frozen uint8 Consolidated buffers."""
        if not self.active:
            raise RuntimeError("Already consolidated")
        for m in self.growing_linears():
            m.consolidate()
        self.frozen_count += 1
        self.active = False

    def grow(self, init_gate: float = 0.15) -> None:
        """Attach fresh Plastic branches with non-zero initial gate so STE gradients flow immediately."""
        if self.active:
            raise RuntimeError("Consolidate before growing a new branch")
        for m in self.growing_linears():
            m.grow()
            if m.plastic is not None:
                with torch.no_grad():
                    m.plastic.gate.fill_(float(init_gate))
        self.active = True

    def topology(self) -> dict[str, Any]:
        packed = sum(
            c.left.numel() + c.right.numel()
            for m in self.growing_linears()
            for c in m.frozen
        )
        trainable = sum(p.numel() for p in self.parameters() if p.requires_grad)
        return {
            "frozen_branches": self.frozen_count,
            "active_plastic": self.active,
            "packed_1bit_bytes": packed,
            "trainable_params": trainable,
        }

    def _pool_sentences(
        self,
        h: torch.Tensor,
        sent_ids: torch.Tensor,
        pad_mask: torch.Tensor,
        max_s: int,
    ) -> torch.Tensor:
        B, T, D = h.shape
        out = torch.zeros((B, max_s, D), dtype=h.dtype, device=h.device)
        valid = (~pad_mask).unsqueeze(-1).float()
        for s_idx in range(max_s):
            sm = (sent_ids == s_idx).unsqueeze(-1).float() * valid
            denom = sm.sum(dim=1).clamp(min=1.0)
            out[:, s_idx, :] = (h * sm).sum(dim=1) / denom
        return out

    def forward(
        self,
        w_ids: torch.Tensor,
        p_ids: torch.Tensor,
        s_ids: torch.Tensor,
        ortho: torch.Tensor,
        sent_ids: torch.Tensor,
        pad_mask: torch.Tensor,
        max_s: int,
        corrupt_prob: float = 0.0,
    ) -> dict[str, torch.Tensor]:
        B, T = w_ids.shape
        pos = torch.arange(T, device=w_ids.device).unsqueeze(0).expand(B, T)
        s_clamped = sent_ids.clamp(min=0, max=self.max_sents - 1)
        x = (
            self.word_emb(w_ids)
            + 0.5 * self.pref_emb(p_ids)
            + 0.5 * self.suff_emb(s_ids)
            + self.ortho_proj(ortho)
            + self.pos_emb(pos)
            + self.sent_emb(s_clamped)
        )

        # Pass 1: Native 1-Bit Growth Blocks
        h1 = x
        for blk in self.blocks1:
            h1 = blk(h1, pad_mask)
        h1 = self.norm1(h1)

        c_tok = self.coarse_tok_head(h1)
        c_sent = self.coarse_sent_head(self._pool_sentences(h1, sent_ids, pad_mask, max_s))
        c_rel = self.coarse_rel_head(h1)

        # 005R6 Soft-Feedback corruption during training
        tok_fb = c_tok
        rel_fb = c_rel
        if self.training and corrupt_prob > 0.0:
            m_tok = (torch.rand((B, T, 1), device=w_ids.device) < corrupt_prob).float()
            tok_fb = tok_fb + m_tok * torch.randn_like(tok_fb) * 2.5
            m_rel = (torch.rand((B, T, T, 1), device=w_ids.device) < corrupt_prob).float()
            rel_fb = rel_fb + m_rel * torch.randn_like(rel_fb) * 2.5

        soft_roles = F.softmax(tok_fb, dim=-1)
        rel_probs = F.softmax(rel_fb, dim=-1)
        rel_strength = (1.0 - rel_probs[..., 0]).masked_fill(pad_mask.unsqueeze(1), 0.0)
        rel_attn = rel_strength / rel_strength.sum(dim=-1, keepdim=True).clamp(min=1.0)
        rel_msg = torch.bmm(rel_attn, h1)

        # Pass 2: Native 1-Bit Growth Soft-Feedback Refinement Blocks
        h2 = h1 + self.role_fb_emb(soft_roles) + 0.5 * self.rel_msg_proj(rel_msg)
        for blk in self.blocks2:
            h2 = blk(h2, pad_mask)
        h2 = self.norm2(h2)

        f_tok = self.fine_tok_head(h2)
        f_sent = self.fine_sent_head(self._pool_sentences(h2, sent_ids, pad_mask, max_s))
        f_rel = self.fine_rel_head(h2)

        return {
            "c_tok": c_tok, "f_tok": f_tok,
            "c_sent": c_sent, "f_sent": f_sent,
            "c_rel": c_rel, "f_rel": f_rel,
        }


class NeuralGrowthRelationalInterfaceR3:
    """Inference wrapper for NativeGrowthRelationalGrounderR3."""

    def __init__(self, ckpt_path: Path = DEFAULT_CKPT, device: str = "cuda", rel_threshold: float = 0.45):
        self.device = torch.device(device if (device == "cpu" or torch.cuda.is_available()) else "cpu")
        self.rel_threshold = rel_threshold
        self.ckpt_path = ckpt_path
        if not ckpt_path.exists():
            raise FileNotFoundError(
                f"NEXUS-071R4R3 Growth checkpoint not found at `{ckpt_path}`. "
                "Run local Academy training first: `.\\.venv-neural\\Scripts\\python.exe nexus071r4r3_academy_english.py --device cuda`"
            )
        ckpt = torch.load(ckpt_path, map_location=self.device, weights_only=False)
        topo = ckpt.get("topology", {"frozen_branches": 0, "active_plastic": True})
        cfg = ckpt.get("model_cfg", {})
        self.model = NativeGrowthRelationalGrounderR3(
            width=cfg.get("width", 192),
            heads=cfg.get("heads", 6),
            layers1=cfg.get("layers1", 3),
            layers2=cfg.get("layers2", 2),
            ff_mult=cfg.get("ff_mult", 3),
            rank=cfg.get("rank", 64),
            frozen=int(topo.get("frozen_branches", 0)),
            active=bool(topo.get("active_plastic", True)),
        ).to(self.device)
        self.model.load_state_dict(ckpt["state_dict"])
        self.model.eval()
        self.metrics = ckpt.get("metrics", {})
        self.topology = topo

    @torch.no_grad()
    def ground_document(self, sentences: list[str]) -> r4.RelationalDocumentGraph:
        if not sentences:
            return r4.RelationalDocumentGraph([], [], [], [], [], [], [])

        toks: list[str] = []
        sids: list[int] = []
        for s_idx, sent in enumerate(sentences[:self.model.max_sents]):
            stoks = gr71r3.tokenize_words(sent)
            if not stoks:
                continue
            if toks:
                toks.append("[SEP]")
                sids.append(s_idx)
            for tk in stoks:
                if len(toks) >= self.model.max_len:
                    break
                toks.append(tk)
                sids.append(s_idx)
            if len(toks) >= self.model.max_len:
                break

        if not toks:
            return r4.RelationalDocumentGraph(sentences, [], [], [], [], [], [])

        T = len(toks)
        max_s = min(len(sentences), self.model.max_sents)
        w = torch.zeros((1, T), dtype=torch.long, device=self.device)
        p = torch.zeros((1, T), dtype=torch.long, device=self.device)
        s = torch.zeros((1, T), dtype=torch.long, device=self.device)
        ortho = torch.zeros((1, T, 2), dtype=torch.float32, device=self.device)
        sid_t = torch.tensor([sids], dtype=torch.long, device=self.device)
        pm = torch.zeros((1, T), dtype=torch.bool, device=self.device)

        for ti, tok in enumerate(toks):
            hw, hp, hs, is_num, is_cap = gr71r3.token_features(tok)
            w[0, ti], p[0, ti], s[0, ti] = hw, hp, hs
            ortho[0, ti, 0], ortho[0, ti, 1] = float(is_num), float(is_cap)

        out = self.model(w, p, s, ortho, sid_t, pm, max_s, corrupt_prob=0.0)
        tok_roles = [TOKEN_ROLES[i] for i in out["f_tok"][0].argmax(-1).tolist()]
        s_probs = F.softmax(out["f_sent"][0], dim=-1)
        s_ids_pred = s_probs.argmax(-1).tolist()
        s_roles = [SENT_ROLES[i] for i in s_ids_pred]
        s_confs = [round(float(s_probs[si, s_ids_pred[si]].item()), 3) for si in range(max_s)]

        r_probs = F.softmax(out["f_rel"][0], dim=-1)
        r_vals, r_ids = r_probs.max(dim=-1)
        edges: list[r4.RelationalEdge] = []
        for hi in range(T):
            if toks[hi] == "[SEP]":
                continue
            for di in range(T):
                if hi == di or toks[di] == "[SEP]":
                    continue
                rid = int(r_ids[hi, di].item())
                conf = float(r_vals[hi, di].item())
                if rid > 0 and conf >= self.rel_threshold:
                    edges.append(r4.RelationalEdge(
                        rel=REL_TYPES[rid],
                        head_idx=hi,
                        dep_idx=di,
                        head_tok=toks[hi],
                        dep_tok=toks[di],
                        head_sent=sids[hi],
                        dep_sent=sids[di],
                        conf=round(conf, 3),
                    ))

        return r4.RelationalDocumentGraph(
            sentences=sentences[:max_s],
            tokens=toks,
            sent_ids=sids,
            token_roles=tok_roles,
            sent_roles=s_roles,
            sent_confs=s_confs,
            edges=edges,
        )
