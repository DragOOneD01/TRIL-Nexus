"""NEXUS-074R1: Native HRL-Controlled Semantic Graph Recovery Architecture.

Implements the exact cognitive recovery loop architecture:

    Contextual Encoder  (base Pass-1 encoder from 073B/073BR3)
            |
            v
    Typed Semantic Binding  <------------------------------+  (recurrent feedback loop)
            |                                              |
            v                                              |
    +----------------------------------------------+       |
    |               HRL Controller                 |       |
    |     (Selection · Verification · Recovery)    |       |
    +--------+-----------------+-------------------+       |
             |                 |                 |         |
             v                 v                 v         |
         [Memory]       [Soft Feedback]     [Verifier]     |
    (Associative 010/11) (Recurrent 005R6) (008/012R6)     |
             |                 |                 |         |
             +-----------------+-----------------+         |
                               |                           |
                               v                           |
               Revised Semantic Representation ------------+

Key invariants:
  - Preserves NEXUS-074 and all frozen historical artifacts untouched.
  - Supports loading NEXUS-073B (1-bit consolidated), NEXUS-073BR2/R3 (unconsolidated),
    or NEXUS-074R1 checkpoints without expanding backbone width/rank.
  - HRL Controller is the central authority at every recovery step, outputting selection
    weights over {Memory, Soft Feedback, Verifier} and a continue/halt decision.
  - The Revised Semantic Representation explicitly loops back into Typed Semantic Binding
    for re-binding on the next iteration.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import torch
from torch import nn
import torch.nn.functional as F

import nexus071r3_grounder as gr71r3
import nexus071r4_relational_grounder as r4
import nexus071r4r3_growth_grounder as g3
import nexus073b_identity_trainer as tr73b

ROOT = Path(__file__).resolve().parent
TOKEN_ROLES = g3.TOKEN_ROLES
SENT_ROLES = g3.SENT_ROLES
REL_TYPES = g3.REL_TYPES
COREF_ID = r4.REL2ID["COREF_OF"]
ENTITY_ROLE_ID = TOKEN_ROLES.index("ENTITY") if "ENTITY" in TOKEN_ROLES else 1


class TypedSemanticBinding074R1(nn.Module):
    """005R7-inspired Typed Semantic Binding node (entry & recurrent re-entry target).

    Binds contextual token states `h_ctx` together with any revised semantic state
    `(h_rev, tok_prev, rel_prev)` into explicit typed role slots and pairwise typed
    relation representations before handing off to the HRL Controller.
    """

    def __init__(self, width: int, num_tok_roles: int, num_rel_types: int):
        super().__init__()
        self.width = width
        self.num_tok_roles = num_tok_roles
        self.num_rel_types = num_rel_types
        # Typed role-slot key bank (005R7 typed slots)
        self.role_slot_keys = nn.Parameter(torch.randn(num_tok_roles, width) * 0.04)
        self.rel_rebind_proj = nn.Linear(width * 2, width, bias=False)
        self.bind_norm = nn.LayerNorm(width)
        self.rebind_gate = nn.Parameter(torch.tensor(0.0))

    def forward(
        self,
        h_ctx: torch.Tensor,
        base: g3.NativeGrowthRelationalGrounderR3,
        sent_ids: torch.Tensor,
        pad_mask: torch.Tensor,
        max_s: int,
        revised_h: torch.Tensor | None = None,
        revised_tok: torch.Tensor | None = None,
        revised_rel: torch.Tensor | None = None,
    ) -> dict[str, torch.Tensor]:
        if revised_h is None:
            # Initial pass: bind raw contextual states into typed role & relation slots
            c_tok = base.coarse_tok_head(h_ctx)
            c_sent = base.coarse_sent_head(base._pool_sentences(h_ctx, sent_ids, pad_mask, max_s))
            c_rel = base.coarse_rel_head(h_ctx)
            tok_probs = F.softmax(c_tok, dim=-1)
            slot_vec = torch.matmul(tok_probs, self.role_slot_keys)
            h_bound = self.bind_norm(h_ctx + 0.25 * slot_vec)
            return {
                "h_bound": h_bound,
                "tok_logits": c_tok,
                "sent_logits": c_sent,
                "rel_logits": c_rel,
            }

        # Recurrent re-entry from Revised Semantic Representation (orange dashed loop!)
        assert revised_tok is not None and revised_rel is not None
        tok_probs = F.softmax(revised_tok, dim=-1)
        rel_probs = F.softmax(revised_rel, dim=-1)
        valid_pair = (~pad_mask).unsqueeze(1) & (~pad_mask).unsqueeze(2)
        rel_strength = (1.0 - rel_probs[..., 0]).masked_fill(~valid_pair, 0.0)
        out_attn = rel_strength / rel_strength.sum(dim=-1, keepdim=True).clamp(min=1.0)
        partner_ctx = torch.bmm(out_attn, revised_h)
        slot_vec = torch.matmul(tok_probs, self.role_slot_keys)

        g = torch.sigmoid(self.rebind_gate)
        # Preserve direct access to original linguistic evidence `h_ctx` across all recovery steps
        h_rebound = self.bind_norm(
            0.20 * h_ctx
            + (0.80 - 0.35 * g) * revised_h
            + 0.35 * g * self.rel_rebind_proj(torch.cat([h_ctx, partner_ctx], dim=-1))
            + 0.25 * slot_vec
        )
        return {
            "h_bound": h_rebound,
            "tok_logits": revised_tok,
            "sent_logits": base.fine_sent_head(base._pool_sentences(h_rebound, sent_ids, pad_mask, max_s)),
            "rel_logits": revised_rel,
        }


class AssociativeSemanticMemory074R1(nn.Module):
    """010/011-inspired Associative & Episodic Entity Memory branch under HRL control."""

    def __init__(self, width: int, num_rel_types: int, num_slots: int = 32):
        super().__init__()
        self.width = width
        self.num_slots = num_slots
        # Learned associative prototype keys & values
        self.mem_keys = nn.Parameter(torch.randn(num_slots, width) * 0.05)
        self.mem_vals = nn.Parameter(torch.randn(num_slots, width) * 0.05)
        self.query_proj = nn.Linear(width, width, bias=False)
        self.episodic_proj = nn.Linear(width, width, bias=False)
        self.mem_tok_head = nn.Linear(width, len(TOKEN_ROLES))
        self.mem_rel_q = nn.Linear(width, 64, bias=False)
        self.mem_rel_k = nn.Linear(width, 64, bias=False)
        self.mem_rel_biaffine = nn.Parameter(torch.randn(num_rel_types, 64, 64) * 0.02)

    def forward(
        self,
        h_bound: torch.Tensor,
        rel_logits: torch.Tensor,
        pad_mask: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        # 1. Associative prototype recall (persistent semantic memory slots)
        q = self.query_proj(h_bound)  # [B, T, W]
        attn_logits = torch.matmul(q, self.mem_keys.t()) / (self.width ** 0.5)
        attn = F.softmax(attn_logits, dim=-1)  # [B, T, S]
        proto_recall = torch.matmul(attn, self.mem_vals)  # [B, T, W]

        # 2. Episodic cross-sentence entity recall via current COREF_OF & entity similarity
        rel_probs = F.softmax(rel_logits, dim=-1)
        valid_pair = (~pad_mask).unsqueeze(1) & (~pad_mask).unsqueeze(2)
        coref_w = rel_probs[..., COREF_ID].masked_fill(~valid_pair, 0.0)
        coref_norm = coref_w / coref_w.sum(dim=-1, keepdim=True).clamp(min=1.0)
        episodic_entity = torch.bmm(coref_norm, h_bound)  # [B, T, W]

        delta_h = 0.5 * proto_recall + 0.5 * self.episodic_proj(episodic_entity)
        delta_tok = self.mem_tok_head(delta_h)
        mq = self.mem_rel_q(delta_h)
        mk = self.mem_rel_k(delta_h)
        delta_rel = torch.einsum("bti,kij,bsj->btsk", mq, self.mem_rel_biaffine, mk)
        # Scalar alignment diagnostic for HRL Controller
        mem_conf = attn.max(dim=-1).values.masked_fill(pad_mask, 0.0).mean(dim=-1)  # [B]
        return {
            "delta_h": delta_h,
            "delta_tok": delta_tok,
            "delta_rel": delta_rel,
            "mem_conf": mem_conf,
        }


class SoftFeedbackBranch074R1(nn.Module):
    """005R6 Recurrent Continuous Soft-Feedback branch reusing base `blocks2`."""

    def __init__(self, width: int):
        super().__init__()
        self.in_rel_proj = nn.Linear(width, width, bias=False)

    def forward(
        self,
        h_bound: torch.Tensor,
        tok_logits: torch.Tensor,
        rel_logits: torch.Tensor,
        base: g3.NativeGrowthRelationalGrounderR3,
        pad_mask: torch.Tensor,
        corrupt_prob: float = 0.0,
    ) -> dict[str, torch.Tensor]:
        B, T, _ = h_bound.shape
        tok_fb = tok_logits
        rel_fb = rel_logits
        if self.training and corrupt_prob > 0.0:
            m_t = (torch.rand((B, T, 1), device=h_bound.device) < corrupt_prob).float()
            tok_fb = tok_fb + m_t * torch.randn_like(tok_fb) * 2.0
            m_r = (torch.rand((B, T, T, 1), device=h_bound.device) < corrupt_prob).float()
            rel_fb = rel_fb + m_r * torch.randn_like(rel_fb) * 2.0

        soft_roles = F.softmax(tok_fb, dim=-1)
        rel_probs = F.softmax(rel_fb, dim=-1)
        valid_pair = (~pad_mask).unsqueeze(1) & (~pad_mask).unsqueeze(2)
        rel_strength = (1.0 - rel_probs[..., 0]).masked_fill(~valid_pair, 0.0)
        out_attn = rel_strength / rel_strength.sum(dim=-1, keepdim=True).clamp(min=1.0)
        in_attn = rel_strength.transpose(1, 2) / rel_strength.transpose(1, 2).sum(dim=-1, keepdim=True).clamp(min=1.0)

        h2 = (
            h_bound
            + base.role_fb_emb(soft_roles)
            + 0.5 * base.rel_msg_proj(torch.bmm(out_attn, h_bound))
            + 0.3 * self.in_rel_proj(torch.bmm(in_attn, h_bound))
        )
        for blk in base.blocks2:
            h2 = blk(h2, pad_mask)
        h2 = base.norm2(h2)

        delta_h = h2 - h_bound
        delta_tok = base.fine_tok_head(h2) - tok_logits
        delta_rel = base.fine_rel_head(h2) - rel_logits
        return {
            "delta_h": delta_h,
            "delta_tok": delta_tok,
            "delta_rel": delta_rel,
        }


class SemanticGraphVerifier074R1(nn.Module):
    """008/012R6-inspired Semantic Graph Consistency & Contradiction Verifier branch.

    Inspects the current typed binding for:
      1. Self-loop violations (`diag(P_rel)` != NONE)
      2. Multi-antecedent `COREF_OF` conflicts (`sum_j P(COREF_OF_ij) > 1`)
      3. High relational uncertainty / entropy
      4. Isolated-entity / spurious-edge imbalance
    Produces BOTH scalar diagnostics for the HRL Controller AND a targeted corrective
    update `(delta_h, delta_tok, delta_rel)` that repairs detected violations.
    """

    def __init__(self, width: int, num_rel_types: int):
        super().__init__()
        self.diag_proj = nn.Linear(4, width)
        self.ver_tok_head = nn.Linear(width, len(TOKEN_ROLES))
        self.ver_rel_q = nn.Linear(width, 64, bias=False)
        self.ver_rel_k = nn.Linear(width, 64, bias=False)
        self.ver_rel_biaffine = nn.Parameter(torch.randn(num_rel_types, 64, 64) * 0.02)
        # Explicit differentiable self-loop suppression bias
        self.self_loop_suppress = nn.Parameter(torch.tensor(1.5))

    def inspect(
        self,
        tok_logits: torch.Tensor,
        rel_logits: torch.Tensor,
        pad_mask: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        B, T, _, _ = rel_logits.shape
        device = rel_logits.device
        valid_tok = ~pad_mask
        valid_pair = valid_tok.unsqueeze(1) & valid_tok.unsqueeze(2)
        probs = F.softmax(rel_logits, dim=-1)

        # 1. Self-loop violation per token
        eye = torch.eye(T, dtype=torch.bool, device=device).unsqueeze(0).expand(B, T, T)
        diag_non_none = (1.0 - probs[..., 0]).masked_select(eye).reshape(B, T) * valid_tok.float()
        # 2. Multi-antecedent COREF_OF excess per token
        coref_sum = probs[..., COREF_ID].masked_fill(~valid_pair, 0.0).sum(dim=-1)
        coref_excess = F.relu(coref_sum - 1.0) * valid_tok.float()
        # 3. Mean relational entropy per token
        ent = -(probs * probs.clamp_min(1e-7).log()).sum(dim=-1).masked_fill(~valid_pair, 0.0).mean(dim=-1)
        # 4. Outgoing + incoming active degree imbalance
        active_mass = (1.0 - probs[..., 0]).masked_fill(~valid_pair, 0.0)
        deg = (active_mass.sum(dim=-1) + active_mass.sum(dim=-2)) / max(1.0, float(T))

        tok_diag = torch.stack([diag_non_none, coref_excess, ent, deg], dim=-1)  # [B, T, 4]
        denom = valid_tok.float().sum(dim=-1).clamp(min=1.0)
        # Summary diagnostics per batch element [B, 4]
        summary = torch.stack([
            diag_non_none.sum(dim=-1) / denom,
            coref_excess.sum(dim=-1) / denom,
            (ent * valid_tok.float()).sum(dim=-1) / denom,
            (deg * valid_tok.float()).sum(dim=-1) / denom,
        ], dim=-1)
        # Scalar consistency score in (0, 1]: 1.0 = zero detected violations
        violation_total = summary[:, 0] + summary[:, 1] + 0.25 * summary[:, 2]
        consistency_score = torch.exp(-violation_total)
        return {
            "tok_diag": tok_diag,
            "summary": summary,
            "consistency_score": consistency_score,
            "violation_total": violation_total,
        }

    def forward(
        self,
        h_bound: torch.Tensor,
        tok_logits: torch.Tensor,
        rel_logits: torch.Tensor,
        pad_mask: torch.Tensor,
        inspected: dict[str, torch.Tensor] | None = None,
    ) -> dict[str, torch.Tensor]:
        info = inspected if inspected is not None else self.inspect(tok_logits, rel_logits, pad_mask)
        delta_h = torch.tanh(self.diag_proj(info["tok_diag"]))
        delta_tok = self.ver_tok_head(delta_h)
        vq = self.ver_rel_q(delta_h)
        vk = self.ver_rel_k(delta_h)
        delta_rel = torch.einsum("bti,kij,bsj->btsk", vq, self.ver_rel_biaffine, vk)

        # Direct self-loop suppression signal on diagonal (class 0 = NONE boosted)
        B, T, _, _ = rel_logits.shape
        eye = torch.eye(T, dtype=torch.bool, device=rel_logits.device).unsqueeze(0).expand(B, T, T)
        diag_boost = torch.zeros_like(delta_rel)
        diag_boost[..., 0] = eye.float() * F.softplus(self.self_loop_suppress)
        delta_rel = delta_rel + diag_boost
        return {
            "delta_h": delta_h,
            "delta_tok": delta_tok,
            "delta_rel": delta_rel,
            "consistency_score": info["consistency_score"],
            "violation_total": info["violation_total"],
        }


class HRLRecoveryController074R1(nn.Module):
    """Central HRL Controller (Selecție · verificare · recuperare).

    Receives the pooled Typed Semantic Binding state + Verifier diagnostics + step
    progress, and outputs:
      - `branch_weights`: `[B, 3]` softmax selection weights over `[Memory, Soft Feedback, Verifier]`
      - `continue_prob`:  `[B]` probability that another recovery iteration is needed
      - `revision_scale`: `[B, 1]` learned step magnitude for revising the semantic representation
    """

    def __init__(self, width: int):
        super().__init__()
        in_dim = width + 6  # pooled h_bound (W) + 4 verifier summary + step_frac + prev_delta
        self.policy_net = nn.Sequential(
            nn.Linear(in_dim, 128),
            nn.GELU(),
            nn.Linear(128, 64),
            nn.GELU(),
        )
        self.select_head = nn.Linear(64, 3)    # [w_memory, w_soft_feedback, w_verifier]
        self.continue_head = nn.Linear(64, 1)  # continue recovery vs accept
        self.scale_head = nn.Linear(64, 1)     # bounded revision magnitude

    def forward(
        self,
        h_bound: torch.Tensor,
        pad_mask: torch.Tensor,
        verifier_summary: torch.Tensor,
        step_frac: float,
        prev_delta: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        valid = (~pad_mask).float().unsqueeze(-1)
        pooled = (h_bound * valid).sum(dim=1) / valid.sum(dim=1).clamp(min=1.0)  # [B, W]
        B = h_bound.size(0)
        sf = torch.full((B, 1), float(step_frac), device=h_bound.device)
        pd = prev_delta.unsqueeze(-1)  # [B, 1]
        ctrl_in = torch.cat([pooled, verifier_summary, sf, pd], dim=-1)
        z = self.policy_net(ctrl_in)
        branch_weights = F.softmax(self.select_head(z), dim=-1)  # [B, 3]
        continue_prob = torch.sigmoid(self.continue_head(z)).squeeze(-1)  # [B]
        revision_scale = torch.sigmoid(self.scale_head(z))  # [B, 1]
        return {
            "branch_weights": branch_weights,
            "continue_prob": continue_prob,
            "revision_scale": revision_scale,
        }


class NativeHRLGraphRecovery074R1(nn.Module):
    """Full NEXUS-074R1 architecture matching the cognitive recovery diagram."""

    def __init__(self, base: g3.NativeGrowthRelationalGrounderR3):
        super().__init__()
        self.base = base
        W = base.width
        self.typed_binding = TypedSemanticBinding074R1(W, len(TOKEN_ROLES), len(REL_TYPES))
        self.hrl_controller = HRLRecoveryController074R1(W)
        self.memory_branch = AssociativeSemanticMemory074R1(W, len(REL_TYPES), num_slots=32)
        self.soft_feedback_branch = SoftFeedbackBranch074R1(W)
        self.verifier_branch = SemanticGraphVerifier074R1(W, len(REL_TYPES))
        self.rev_norm = nn.LayerNorm(W)

    def growing_linears(self):
        return self.base.growing_linears()

    def consolidate(self) -> None:
        self.base.consolidate()

    def grow(self, init_gate: float = 0.05) -> None:
        self.base.grow(init_gate=init_gate)

    def topology(self) -> dict[str, Any]:
        return self.base.topology()

    def encode_context(
        self,
        w_ids: torch.Tensor,
        p_ids: torch.Tensor,
        s_ids: torch.Tensor,
        ortho: torch.Tensor,
        sent_ids: torch.Tensor,
        pad_mask: torch.Tensor,
    ) -> torch.Tensor:
        """Top box: Contextual Encoder (`base.blocks1 + norm1`)."""
        B, T = w_ids.shape
        pos = torch.arange(T, device=w_ids.device).unsqueeze(0).expand(B, T)
        s_clamped = sent_ids.clamp(min=0, max=self.base.max_sents - 1)
        x = (
            self.base.word_emb(w_ids)
            + 0.5 * self.base.pref_emb(p_ids)
            + 0.5 * self.base.suff_emb(s_ids)
            + self.base.ortho_proj(ortho)
            + self.base.pos_emb(pos)
            + self.base.sent_emb(s_clamped)
        )
        h = x
        for blk in self.base.blocks1:
            h = blk(h, pad_mask)
        return self.base.norm1(h)

    def forward_recovery(
        self,
        w_ids: torch.Tensor,
        p_ids: torch.Tensor,
        s_ids: torch.Tensor,
        ortho: torch.Tensor,
        sent_ids: torch.Tensor,
        pad_mask: torch.Tensor,
        max_s: int,
        init_rel_override: torch.Tensor | None = None,
        max_steps: int = 3,
        corrupt_prob: float = 0.0,
        use_hrl_controller: bool = True,
        use_typed_binding: bool = True,
        use_memory: bool = True,
        use_soft_feedback: bool = True,
        use_verifier: bool = True,
        halt_threshold: float = 0.25,
    ) -> dict[str, Any]:
        """Execute Contextual Encoder -> Typed Binding -> HRL Controller -> {Memory, SoftFB, Verifier} -> Revised -> loop."""
        B = w_ids.size(0)
        device = w_ids.device

        # 1. Contextual Encoder
        h_ctx = self.encode_context(w_ids, p_ids, s_ids, ortho, sent_ids, pad_mask)

        # 2. Initial Typed Semantic Binding (or raw contextual bypass if `use_typed_binding=False` ablation)
        if use_typed_binding:
            bound = self.typed_binding(h_ctx, self.base, sent_ids, pad_mask, max_s)
            c_tok = bound["tok_logits"]
            c_sent = bound["sent_logits"]
            c_rel = bound["rel_logits"]
            cur_h = bound["h_bound"]
        else:
            c_tok = self.base.coarse_tok_head(h_ctx)
            c_sent = self.base.coarse_sent_head(self.base._pool_sentences(h_ctx, sent_ids, pad_mask, max_s))
            c_rel = self.base.coarse_rel_head(h_ctx)
            cur_h = h_ctx
        cur_tok = c_tok
        cur_sent = c_sent
        cur_rel = init_rel_override if init_rel_override is not None else c_rel

        step_toks: list[torch.Tensor] = [cur_tok]
        step_sents: list[torch.Tensor] = [cur_sent]
        step_rels: list[torch.Tensor] = [cur_rel]
        hrl_trace: list[dict[str, Any]] = []
        steps_executed = 0
        prev_delta = torch.ones(B, device=device)

        any_branch = use_memory or use_soft_feedback or use_verifier
        if any_branch and max_steps > 0:
            for st in range(1, max_steps + 1):
                prev_probs = F.softmax(cur_rel.detach(), dim=-1)

                # Inspect current typed binding via Verifier diagnostics before HRL decision
                ver_info = self.verifier_branch.inspect(cur_tok, cur_rel, pad_mask)

                # 3. HRL Controller: Selection · Verification · Recovery
                if use_hrl_controller:
                    ctrl = self.hrl_controller(
                        cur_h, pad_mask, ver_info["summary"],
                        step_frac=st / max(1, max_steps),
                        prev_delta=prev_delta,
                    )
                    w_raw = ctrl["branch_weights"]  # [B, 3]
                    cont_p = ctrl["continue_prob"]  # [B]
                    rev_scale = ctrl["revision_scale"]  # [B, 1]
                else:
                    # Ablation: disabled HRL Controller -> uniform fixed weights, no learned halt
                    w_raw = torch.full((B, 3), 1.0 / 3.0, device=device)
                    cont_p = torch.ones(B, device=device)
                    rev_scale = torch.full((B, 1), 0.5, device=device)

                # Mask disabled ablation branches and renormalize
                mask = torch.tensor(
                    [float(use_memory), float(use_soft_feedback), float(use_verifier)],
                    device=device,
                ).unsqueeze(0)
                w_eff = w_raw * mask
                w_eff = w_eff / w_eff.sum(dim=-1, keepdim=True).clamp(min=1e-6)
                w_mem = w_eff[:, 0]
                w_sf = w_eff[:, 1]
                w_ver = w_eff[:, 2]

                # 4. Execute the 3 parallel cognitive branches under HRL weights
                zero_h = torch.zeros_like(cur_h)
                zero_tok = torch.zeros_like(cur_tok)
                zero_rel = torch.zeros_like(cur_rel)

                mem_out = self.memory_branch(cur_h, cur_rel, pad_mask) if use_memory else {
                    "delta_h": zero_h, "delta_tok": zero_tok, "delta_rel": zero_rel,
                }
                sf_out = self.soft_feedback_branch(
                    cur_h, cur_tok, cur_rel, self.base, pad_mask,
                    corrupt_prob=corrupt_prob if st == 1 else 0.0,
                ) if use_soft_feedback else {
                    "delta_h": zero_h, "delta_tok": zero_tok, "delta_rel": zero_rel,
                }
                ver_out = self.verifier_branch(
                    cur_h, cur_tok, cur_rel, pad_mask, inspected=ver_info,
                ) if use_verifier else {
                    "delta_h": zero_h, "delta_tok": zero_tok, "delta_rel": zero_rel,
                    "consistency_score": ver_info["consistency_score"],
                }

                # 5. Revised Semantic Representation (HRL-weighted fusion)
                s_h = rev_scale.unsqueeze(-1)  # [B, 1, 1]
                s_r = rev_scale.unsqueeze(-1).unsqueeze(-1)  # [B, 1, 1, 1]

                wm_h, ws_h, wv_h = w_mem.view(B, 1, 1), w_sf.view(B, 1, 1), w_ver.view(B, 1, 1)
                wm_r, ws_r, wv_r = w_mem.view(B, 1, 1, 1), w_sf.view(B, 1, 1, 1), w_ver.view(B, 1, 1, 1)

                rev_h = self.rev_norm(
                    cur_h + s_h * (wm_h * mem_out["delta_h"] + ws_h * sf_out["delta_h"] + wv_h * ver_out["delta_h"])
                )
                rev_tok = cur_tok + s_h * (wm_h * mem_out["delta_tok"] + ws_h * sf_out["delta_tok"] + wv_h * ver_out["delta_tok"])
                rev_rel = cur_rel + s_r * (wm_r * mem_out["delta_rel"] + ws_r * sf_out["delta_rel"] + wv_r * ver_out["delta_rel"])

                # 6. Orange dashed feedback arrow: Revised Semantic Representation -> Typed Semantic Binding!
                if use_typed_binding:
                    rebound = self.typed_binding(
                        h_ctx, self.base, sent_ids, pad_mask, max_s,
                        revised_h=rev_h, revised_tok=rev_tok, revised_rel=rev_rel,
                    )
                    cur_h = rebound["h_bound"]
                    cur_tok = rebound["tok_logits"]
                    cur_sent = rebound["sent_logits"]
                    cur_rel = rebound["rel_logits"]
                else:
                    cur_h = rev_h
                    cur_tok = rev_tok
                    cur_sent = self.base.fine_sent_head(self.base._pool_sentences(rev_h, sent_ids, pad_mask, max_s))
                    cur_rel = rev_rel

                step_toks.append(cur_tok)
                step_sents.append(cur_sent)
                step_rels.append(cur_rel)
                steps_executed = st

                new_probs = F.softmax(cur_rel.detach(), dim=-1)
                prev_delta = (new_probs - prev_probs).abs().amax(dim=(1, 2, 3))
                hrl_trace.append({
                    "step": st,
                    "w_memory": round(float(w_mem.mean().item()), 4),
                    "w_soft_feedback": round(float(w_sf.mean().item()), 4),
                    "w_verifier": round(float(w_ver.mean().item()), 4),
                    "continue_prob": round(float(cont_p.mean().item()), 4),
                    "verifier_consistency": round(float(ver_info["consistency_score"].mean().item()), 4),
                    "max_prob_delta": round(float(prev_delta.mean().item()), 4),
                })

                # HRL-authorized early halt during inference once verified & stable
                if not self.training and use_hrl_controller:
                    if float(cont_p.max().item()) < halt_threshold and float(prev_delta.max().item()) < 0.02:
                        break

        return {
            "c_tok": c_tok,
            "c_sent": c_sent,
            "c_rel": c_rel,
            "f_tok": step_toks[-1],
            "f_sent": step_sents[-1],
            "f_rel": step_rels[-1],
            "step_toks": step_toks,
            "step_sents": step_sents,
            "step_rels": step_rels,
            "steps_executed": steps_executed,
            "hrl_trace": hrl_trace,
        }


def matrix_to_soft_logits(mat: torch.Tensor, num_classes: int = len(REL_TYPES), sharpness: float = 5.0) -> torch.Tensor:
    safe = mat.clamp(min=0, max=num_classes - 1)
    one_hot = F.one_hot(safe, num_classes=num_classes).float()
    return (one_hot * 2.0 - 1.0) * sharpness


def recovery_objective_loss_074r1(
    out: dict[str, Any],
    b: dict[str, Any],
    batch_docs: list[dict[str, Any]],
    init_pred_mat: torch.Tensor,
    rel_weights: torch.Tensor,
    max_len: int,
) -> dict[str, torch.Tensor]:
    """Differentiable Phase-D recovery objective supervising all 3 HRL branches & Typed Binding loop."""
    y_tok = b["y_tok"]
    y_sent = b["y_sent"]
    y_rel = b["y_rel"]
    valid_rel = y_rel != -100

    l_tok = (
        F.cross_entropy(out["c_tok"].reshape(-1, len(TOKEN_ROLES)), y_tok.reshape(-1), ignore_index=-100)
        + F.cross_entropy(out["f_tok"].reshape(-1, len(TOKEN_ROLES)), y_tok.reshape(-1), ignore_index=-100)
    )
    l_sent = F.cross_entropy(out["f_sent"].reshape(-1, len(SENT_ROLES)), y_sent.reshape(-1), ignore_index=-100)

    init_correct = valid_rel & (init_pred_mat == y_rel)
    init_wrong = valid_rel & (init_pred_mat != y_rel)

    l_rec_total = torch.tensor(0.0, device=y_rel.device)
    l_pres_total = torch.tensor(0.0, device=y_rel.device)
    l_cons_total = torch.tensor(0.0, device=y_rel.device)
    l_cf_total = torch.tensor(0.0, device=y_rel.device)
    l_bind_pres = torch.tensor(0.0, device=y_rel.device)
    l_mono = torch.tensor(0.0, device=y_rel.device)

    # Typed Binding preservation on initially correct token roles (prevent drift on clean tokens)
    valid_tok = y_tok != -100
    if valid_tok.any() and len(out["step_toks"]) > 1:
        p0_tok = F.softmax(out["step_toks"][0].detach(), dim=-1)
        pf_tok = F.log_softmax(out["f_tok"], dim=-1)
        init_tok_ok = valid_tok & (out["step_toks"][0].argmax(-1) == y_tok)
        if init_tok_ok.any():
            l_bind_pres = F.kl_div(pf_tok[init_tok_ok], p0_tok[init_tok_ok], reduction="batchmean")

    step_rels = out["step_rels"][1:] if len(out["step_rels"]) > 1 else out["step_rels"]
    prev_step_err: torch.Tensor | None = None
    for idx, r_logits in enumerate(step_rels):
        step_w = 1.0 if idx == len(step_rels) - 1 else 0.5
        per_pair = F.cross_entropy(
            r_logits.reshape(-1, len(REL_TYPES)), y_rel.reshape(-1),
            weight=rel_weights, ignore_index=-100, reduction="none",
        ).reshape_as(y_rel)

        if init_correct.any():
            l_pres_total = l_pres_total + step_w * per_pair[init_correct].mean()
        if init_wrong.any():
            cur_err = per_pair[init_wrong].mean()
            l_rec_total = l_rec_total + step_w * cur_err
            if prev_step_err is not None:
                # Monotonic recurrent recovery pressure: later step must not worsen error vs previous step
                l_mono = l_mono + F.relu(cur_err - prev_step_err.detach())
            prev_step_err = cur_err

        probs = F.softmax(r_logits, dim=-1)
        B, T, _, _ = probs.shape
        diag_mask = torch.eye(T, dtype=torch.bool, device=y_rel.device).unsqueeze(0).expand(B, T, T) & valid_rel
        l_diag = (1.0 - probs[..., 0])[diag_mask].mean() if diag_mask.any() else torch.tensor(0.0, device=y_rel.device)
        coref_sum = probs[..., COREF_ID].masked_fill(~valid_rel, 0.0).sum(dim=-1)
        l_coref_conf = F.relu(coref_sum - 1.0).pow(2).mean()
        l_cons_total = l_cons_total + step_w * (l_diag + l_coref_conf)

        l_cf_total = l_cf_total + step_w * tr73b._counterfactual_discrimination_loss(r_logits, batch_docs, max_len)

    total = (
        l_tok
        + 0.6 * l_sent
        + 2.2 * l_pres_total
        + 3.0 * l_rec_total
        + 1.2 * l_cf_total
        + 0.8 * l_cons_total
        + 0.5 * l_bind_pres
        + 0.5 * l_mono
    )
    return {
        "total": total,
        "l_tok": l_tok.detach(),
        "l_pres": l_pres_total.detach(),
        "l_rec": l_rec_total.detach(),
        "l_cf": l_cf_total.detach(),
        "l_cons": l_cons_total.detach(),
        "l_bind_pres": l_bind_pres.detach(),
        "l_mono": l_mono.detach(),
    }


def load_recovery_074r1_from_checkpoint(
    ckpt_path: Path,
    device: torch.device,
    grow_if_consolidated: bool = True,
) -> tuple[NativeHRLGraphRecovery074R1, set[int], dict[str, Any], bool]:
    """Load 073B (1-bit consolidated), 073BR2/R3 (unconsolidated), or 074R1 checkpoint cleanly."""
    if not ckpt_path.exists():
        raise FileNotFoundError(f"Checkpoint not found: `{ckpt_path}`")
    ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    topo = ckpt["topology"]
    cfg = ckpt["model_cfg"]
    base = g3.NativeGrowthRelationalGrounderR3(
        width=cfg["width"], heads=cfg["heads"], layers1=cfg["layers1"], layers2=cfg["layers2"],
        ff_mult=cfg["ff_mult"], rank=cfg["rank"],
        frozen=int(topo["frozen_branches"]), active=bool(topo["active_plastic"]),
    ).to(device)
    model = NativeHRLGraphRecovery074R1(base).to(device)

    sd = ckpt["state_dict"]
    is_074r1_ckpt = any(k.startswith("hrl_controller.") for k in sd.keys())
    if is_074r1_ckpt:
        model.load_state_dict(sd, strict=True)
    else:
        # Transfer cleanly from 073B / 073BR2 / 073BR3 (strip `base.` if coming from 074)
        base_sd = {k[5:] if k.startswith("base.") else k: v for k, v in sd.items()
                   if k.startswith("base.") or not any(k.startswith(p) for p in ("in_rel_proj.", "conflict_proj.", "step_gate"))}
        model.base.load_state_dict(base_sd, strict=True)

    was_consolidated = not bool(topo["active_plastic"])
    if grow_if_consolidated and was_consolidated:
        model.grow(init_gate=0.05)
        model.to(device)

    seen_set = set(int(x) for x in ckpt.get("seen_word_ids", []))
    return model, seen_set, ckpt, is_074r1_ckpt


class NeuralGraphRecoveryInterface074R1:
    """Drop-in grounder interface for `NativeCognitiveEngine073A` using NEXUS-074R1."""

    def __init__(
        self,
        ckpt_path: Path,
        device: str = "cuda",
        recovery_steps: int = 3,
        use_hrl_controller: bool = True,
        use_memory: bool = True,
        use_soft_feedback: bool = True,
        use_verifier: bool = True,
    ):
        self.ckpt_path = ckpt_path
        self.device = torch.device(device if (device == "cuda" and torch.cuda.is_available()) else "cpu")
        self.recovery_steps = recovery_steps
        self.use_hrl_controller = use_hrl_controller
        self.use_memory = use_memory
        self.use_soft_feedback = use_soft_feedback
        self.use_verifier = use_verifier
        self.model, self.seen_word_ids, ckpt, _ = load_recovery_074r1_from_checkpoint(
            ckpt_path, self.device, grow_if_consolidated=False
        )
        self.model.eval()
        self.topology = self.model.topology()
        self.metrics = ckpt.get("metrics", {})
        self.last_recovery_trace: dict[str, Any] = {}

    @torch.no_grad()
    def _ground_window(self, sents: list[str], tokens: list[str], sent_ids: list[int]) -> dict[str, Any]:
        T = len(tokens)
        w = torch.tensor([[gr71r3.hash_tok(t, gr71r3.VOCAB_BUCKETS) for t in tokens]], dtype=torch.long, device=self.device)
        p = torch.tensor([[gr71r3.hash_tok(t[:3], gr71r3.SUBWORD_BUCKETS) for t in tokens]], dtype=torch.long, device=self.device)
        s = torch.tensor([[gr71r3.hash_tok(t[-3:], gr71r3.SUBWORD_BUCKETS) for t in tokens]], dtype=torch.long, device=self.device)
        ortho = torch.tensor([[gr71r3.ortho_features(t) for t in tokens]], dtype=torch.float32, device=self.device)
        sids = torch.tensor([sent_ids], dtype=torch.long, device=self.device)
        pm = torch.zeros((1, T), dtype=torch.bool, device=self.device)

        out = self.model.forward_recovery(
            w, p, s, ortho, sids, pm, max_s=len(sents),
            max_steps=self.recovery_steps,
            use_hrl_controller=self.use_hrl_controller,
            use_memory=self.use_memory,
            use_soft_feedback=self.use_soft_feedback,
            use_verifier=self.use_verifier,
        )
        init_rel = out["step_rels"][0][0].argmax(-1)
        final_rel = out["f_rel"][0].argmax(-1)
        changed_edges = int((init_rel != final_rel).sum().item())
        self.last_recovery_trace = {
            "steps_executed": int(out["steps_executed"]),
            "edges_revised": changed_edges,
            "use_hrl_controller": self.use_hrl_controller,
            "hrl_steps": out["hrl_trace"],
        }

        tok_preds = out["f_tok"][0].argmax(-1).tolist()
        sent_preds = out["f_sent"][0].argmax(-1).tolist()
        rel_probs = F.softmax(out["f_rel"][0], dim=-1)
        rel_conf, rel_ids = rel_probs.max(dim=-1)
        edges: list[dict[str, Any]] = []
        for hi in range(T):
            for di in range(T):
                if hi == di:
                    continue
                rid = int(rel_ids[hi, di].item())
                if rid != 0 and float(rel_conf[hi, di].item()) >= 0.45:
                    edges.append({
                        "head_idx": hi, "head_tok": tokens[hi], "head_sent": sent_ids[hi],
                        "dep_idx": di, "dep_tok": tokens[di], "dep_sent": sent_ids[di],
                        "rel": REL_TYPES[rid], "conf": round(float(rel_conf[hi, di].item()), 3),
                    })
        return {
            "sentences": sents, "tokens": tokens, "sent_ids": sent_ids,
            "token_roles": [TOKEN_ROLES[i] for i in tok_preds],
            "sentence_roles": [SENT_ROLES[i] for i in sent_preds[:len(sents)]],
            "edges": edges,
            "recovery_trace": self.last_recovery_trace,
        }

    @torch.no_grad()
    def ground_text(self, text: str) -> dict[str, Any]:
        sents = r4.split_sentences_doc(text)
        tokens: list[str] = []
        sent_ids: list[int] = []
        sent_tok_spans: list[tuple[int, int]] = []
        for si, s_txt in enumerate(sents):
            stoks = gr71r3.tokenize(s_txt)
            lo = len(tokens)
            for tok in stoks:
                tokens.append(tok)
                sent_ids.append(si)
            sent_tok_spans.append((lo, len(tokens)))
        if not tokens:
            return {"sentences": [], "tokens": [], "sent_ids": [], "token_roles": [], "sentence_roles": [], "edges": []}
        max_len = self.model.base.max_len
        if len(tokens) <= max_len:
            return self._ground_window(sents, tokens, sent_ids)

        token_roles = ["O"] * len(tokens)
        sentence_roles = ["OTHER"] * len(sents)
        all_edges: list[dict[str, Any]] = []
        seen_edges: set[tuple[int, int, str]] = set()
        s_start = 0
        while s_start < len(sents):
            s_end = s_start
            win_toks = 0
            while s_end < len(sents):
                slen = sent_tok_spans[s_end][1] - sent_tok_spans[s_end][0]
                if win_toks > 0 and win_toks + slen > max_len:
                    break
                win_toks += slen
                s_end += 1
                if slen >= max_len:
                    break
            t_lo = sent_tok_spans[s_start][0]
            t_hi = min(sent_tok_spans[s_end - 1][1], t_lo + max_len)
            sub = self._ground_window(
                sents[s_start:s_end], tokens[t_lo:t_hi], [sid - s_start for sid in sent_ids[t_lo:t_hi]]
            )
            for i, r in enumerate(sub["token_roles"]):
                token_roles[t_lo + i] = r
            for i, sr in enumerate(sub["sentence_roles"]):
                if s_start + i < len(sentence_roles):
                    sentence_roles[s_start + i] = sr
            for e in sub["edges"]:
                ghi, gdi = t_lo + e["head_idx"], t_lo + e["dep_idx"]
                key = (ghi, gdi, e["rel"])
                if key not in seen_edges:
                    seen_edges.add(key)
                    all_edges.append({
                        "head_idx": ghi, "head_tok": tokens[ghi], "head_sent": sent_ids[ghi],
                        "dep_idx": gdi, "dep_tok": tokens[gdi], "dep_sent": sent_ids[gdi],
                        "rel": e["rel"], "conf": e["conf"],
                    })
            if s_end >= len(sents):
                break
            s_start = max(s_start + 1, s_end - 1)
        return {
            "sentences": sents, "tokens": tokens, "sent_ids": sent_ids,
            "token_roles": token_roles, "sentence_roles": sentence_roles,
            "edges": all_edges, "recovery_trace": self.last_recovery_trace,
        }
