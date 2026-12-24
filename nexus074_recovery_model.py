"""NEXUS-074B: Native Recurrent Soft-Feedback Semantic Graph Recovery Model & Objective (Phases A, C, D).

Reuses the exact `NativeGrowthRelationalGrounderR3` architecture & capacity (`width=192, rank=64`,
ZERO capacity bloat!) and extends its Pass-2 `005R6` Soft-Feedback mechanism into a bounded
`K`-step Recurrent Semantic Graph Recovery loop (`k = 1..max_steps`):
  - Supports loading BOTH `NEXUS-073B` 1-bit consolidated checkpoints (`selected_073b.pt`) AND
    `NEXUS-073BR3` unconsolidated checkpoints (`*_in_progress.pt` / `*_acquired.pt`).
  - At each refinement step `t = 1..K`:
      1. Computes continuous soft relational probabilities `P_rel = softmax(rel_logits_{t-1})`
         (NO hard argmax, preserving `005R6` Soft Feedback).
      2. Computes bidirectional relational messages (`out_msg` + `in_msg`) and soft graph
         inconsistency features (`coref_conflict`, `binding_entropy`) per token.
      3. Re-runs the existing `blocks2` refinement backbone + residual update
         `rel_logits_t = rel_logits_{t-1} + step_gate * delta_rel_t` to preserve initially
         correct bindings while recovering corrupted/missing ones!
      4. Supports HRL-guided early termination & native ablations (`use_soft_feedback`, `use_hrl_gate`).
  - Recovery-oriented differentiable training objective (Phase D):
      `L_rel + L_preserve (2.0x on initially correct edges) + L_recover (3.0x on corrupted/wrong edges)
       + L_cf (counterfactual wrong-entity discrimination) + L_consistency (soft graph-level invariants)`.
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


class NativeRecurrentGraphRecovery074(nn.Module):
    """Wraps `NativeGrowthRelationalGrounderR3` with bounded K-step Soft-Feedback recovery (minimal overhead)."""

    def __init__(self, base: g3.NativeGrowthRelationalGrounderR3):
        super().__init__()
        self.base = base
        W = base.width
        # Lightweight recovery projections (does NOT expand backbone capacity!)
        self.in_rel_proj = nn.Linear(W, W, bias=False)
        self.conflict_proj = nn.Linear(2, W)  # [soft_coref_excess, rel_entropy]
        self.step_gate = nn.Parameter(torch.tensor(0.5))

    def growing_linears(self):
        return self.base.growing_linears()

    def consolidate(self) -> None:
        self.base.consolidate()

    def grow(self, init_gate: float = 0.05) -> None:
        self.base.grow(init_gate=init_gate)

    def topology(self) -> dict[str, Any]:
        return self.base.topology()

    def encode_linguistic_context(
        self,
        w_ids: torch.Tensor,
        p_ids: torch.Tensor,
        s_ids: torch.Tensor,
        ortho: torch.Tensor,
        sent_ids: torch.Tensor,
        pad_mask: torch.Tensor,
        max_s: int,
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
        """Run Pass 1 contextual encoder to obtain `(h1, c_tok, c_sent, c_rel)`."""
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
        h1 = x
        for blk in self.base.blocks1:
            h1 = blk(h1, pad_mask)
        h1 = self.base.norm1(h1)
        c_tok = self.base.coarse_tok_head(h1)
        c_sent = self.base.coarse_sent_head(self.base._pool_sentences(h1, sent_ids, pad_mask, max_s))
        c_rel = self.base.coarse_rel_head(h1)
        return h1, c_tok, c_sent, c_rel

    def refine_step(
        self,
        h1: torch.Tensor,
        cur_tok: torch.Tensor,
        cur_rel: torch.Tensor,
        sent_ids: torch.Tensor,
        pad_mask: torch.Tensor,
        max_s: int,
        corrupt_prob: float = 0.0,
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """Single 005R6 Soft-Feedback refinement step over `(cur_tok, cur_rel)`."""
        B, T, _ = h1.shape
        tok_fb = cur_tok
        rel_fb = cur_rel
        if self.training and corrupt_prob > 0.0:
            m_t = (torch.rand((B, T, 1), device=h1.device) < corrupt_prob).float()
            tok_fb = tok_fb + m_t * torch.randn_like(tok_fb) * 2.0
            m_r = (torch.rand((B, T, T, 1), device=h1.device) < corrupt_prob).float()
            rel_fb = rel_fb + m_r * torch.randn_like(rel_fb) * 2.0

        soft_roles = F.softmax(tok_fb, dim=-1)
        rel_probs = F.softmax(rel_fb, dim=-1)  # [B, T, T, K]
        valid_pair = (~pad_mask).unsqueeze(1) & (~pad_mask).unsqueeze(2)

        # Outgoing & incoming soft relational messages (preserves entity identity in both directions)
        rel_strength = (1.0 - rel_probs[..., 0]).masked_fill(~valid_pair, 0.0)
        out_attn = rel_strength / rel_strength.sum(dim=-1, keepdim=True).clamp(min=1.0)
        in_attn = rel_strength.transpose(1, 2) / rel_strength.transpose(1, 2).sum(dim=-1, keepdim=True).clamp(min=1.0)
        out_msg = torch.bmm(out_attn, h1)
        in_msg = torch.bmm(in_attn, h1)

        # Soft graph inconsistency features: conflicting COREF_OF excess + mean relational entropy
        coref_sum = rel_probs[..., COREF_ID].masked_fill(~valid_pair, 0.0).sum(dim=-1)  # [B, T]
        coref_excess = F.relu(coref_sum - 1.0)
        ent = -(rel_probs * rel_probs.clamp_min(1e-7).log()).sum(dim=-1).masked_fill(~valid_pair, 0.0).mean(dim=-1)
        conflict_feat = torch.stack([coref_excess, ent], dim=-1)  # [B, T, 2]

        h2 = (
            h1
            + self.base.role_fb_emb(soft_roles)
            + 0.5 * self.base.rel_msg_proj(out_msg)
            + 0.3 * self.in_rel_proj(in_msg)
            + 0.25 * self.conflict_proj(conflict_feat)
        )
        for blk in self.base.blocks2:
            h2 = blk(h2, pad_mask)
        h2 = self.base.norm2(h2)

        delta_tok = self.base.fine_tok_head(h2)
        delta_sent = self.base.fine_sent_head(self.base._pool_sentences(h2, sent_ids, pad_mask, max_s))
        delta_rel = self.base.fine_rel_head(h2)

        g = torch.sigmoid(self.step_gate)
        next_tok = (1.0 - g) * cur_tok + g * delta_tok
        next_rel = (1.0 - g) * cur_rel + g * delta_rel
        return next_tok, delta_sent, next_rel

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
        use_soft_feedback: bool = True,
        use_hrl_gate: bool = True,
        stability_eps: float = 0.015,
    ) -> dict[str, Any]:
        """Run initial grounding + bounded `1..max_steps` recurrent Soft-Feedback recovery."""
        h1, c_tok, c_sent, c_rel = self.encode_linguistic_context(
            w_ids, p_ids, s_ids, ortho, sent_ids, pad_mask, max_s
        )
        cur_tok = c_tok
        cur_sent = c_sent
        # During controlled-corruption training/eval, inject corrupted candidate graph as initial state
        cur_rel = init_rel_override if init_rel_override is not None else c_rel

        step_toks: list[torch.Tensor] = [cur_tok]
        step_sents: list[torch.Tensor] = [cur_sent]
        step_rels: list[torch.Tensor] = [cur_rel]
        steps_executed = 0

        if use_soft_feedback and max_steps > 0:
            for st in range(1, max_steps + 1):
                prev_probs = F.softmax(cur_rel.detach(), dim=-1)
                cur_tok, cur_sent, cur_rel = self.refine_step(
                    h1, cur_tok, cur_rel, sent_ids, pad_mask, max_s,
                    corrupt_prob=corrupt_prob if st == 1 else 0.0,
                )
                step_toks.append(cur_tok)
                step_sents.append(cur_sent)
                step_rels.append(cur_rel)
                steps_executed = st

                # HRL-guided stability convergence termination (during inference only)
                if not self.training and use_hrl_gate:
                    new_probs = F.softmax(cur_rel.detach(), dim=-1)
                    max_delta = float((new_probs - prev_probs).abs().max().item())
                    if max_delta < stability_eps:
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
        }


def matrix_to_soft_logits(mat: torch.Tensor, num_classes: int = len(REL_TYPES), sharpness: float = 5.0) -> torch.Tensor:
    """Convert discrete `[B, T, T]` candidate relation IDs (`-100` ignored) into soft initial logits."""
    safe = mat.clamp(min=0, max=num_classes - 1)
    one_hot = F.one_hot(safe, num_classes=num_classes).float()
    return (one_hot * 2.0 - 1.0) * sharpness


def recovery_objective_loss(
    out: dict[str, Any],
    b: dict[str, Any],
    batch_docs: list[dict[str, Any]],
    init_pred_mat: torch.Tensor,
    rel_weights: torch.Tensor,
    max_len: int,
) -> dict[str, torch.Tensor]:
    """Differentiable Phase-D recovery objective across all recurrent steps."""
    y_tok = b["y_tok"]
    y_sent = b["y_sent"]
    y_rel = b["y_rel"]
    valid_rel = y_rel != -100

    # 1. Base token + sentence supervision
    l_tok = (
        F.cross_entropy(out["c_tok"].reshape(-1, len(TOKEN_ROLES)), y_tok.reshape(-1), ignore_index=-100)
        + F.cross_entropy(out["f_tok"].reshape(-1, len(TOKEN_ROLES)), y_tok.reshape(-1), ignore_index=-100)
    )
    l_sent = F.cross_entropy(out["f_sent"].reshape(-1, len(SENT_ROLES)), y_sent.reshape(-1), ignore_index=-100)

    # 2. Recovery + Preservation weighted loss across recurrent steps (deep supervision!)
    init_correct = valid_rel & (init_pred_mat == y_rel)
    init_wrong = valid_rel & (init_pred_mat != y_rel)

    l_rec_total = torch.tensor(0.0, device=y_rel.device)
    l_pres_total = torch.tensor(0.0, device=y_rel.device)
    l_cons_total = torch.tensor(0.0, device=y_rel.device)
    l_cf_total = torch.tensor(0.0, device=y_rel.device)

    step_rels = out["step_rels"][1:] if len(out["step_rels"]) > 1 else out["step_rels"]
    for idx, r_logits in enumerate(step_rels):
        step_w = 1.0 if idx == len(step_rels) - 1 else 0.5
        per_pair = F.cross_entropy(
            r_logits.reshape(-1, len(REL_TYPES)), y_rel.reshape(-1),
            weight=rel_weights, ignore_index=-100, reduction="none",
        ).reshape_as(y_rel)

        # Preservation term (2.0x on initially correct pairs -> prevents correct->incorrect regression!)
        if init_correct.any():
            l_pres_total = l_pres_total + step_w * per_pair[init_correct].mean()
        # Recovery term (3.0x on corrupted/wrong pairs -> drives incorrect->correct recovery!)
        if init_wrong.any():
            l_rec_total = l_rec_total + step_w * per_pair[init_wrong].mean()

        # Differentiable Graph-Level Consistency: penalize self-loops & multi-antecedent COREF_OF conflicts
        probs = F.softmax(r_logits, dim=-1)
        B, T, _, _ = probs.shape
        diag_mask = torch.eye(T, dtype=torch.bool, device=y_rel.device).unsqueeze(0).expand(B, T, T) & valid_rel
        l_diag = (1.0 - probs[..., 0])[diag_mask].mean() if diag_mask.any() else torch.tensor(0.0, device=y_rel.device)
        coref_sum = probs[..., COREF_ID].masked_fill(~valid_rel, 0.0).sum(dim=-1)
        l_coref_conf = F.relu(coref_sum - 1.0).pow(2).mean()
        l_cons_total = l_cons_total + step_w * (l_diag + l_coref_conf)

        # Counterfactual discrimination on wrong-entity pairs
        l_cf_total = l_cf_total + step_w * tr73b._counterfactual_discrimination_loss(r_logits, batch_docs, max_len)

    total = l_tok + 0.6 * l_sent + 2.0 * l_pres_total + 3.0 * l_rec_total + 1.2 * l_cf_total + 0.8 * l_cons_total
    return {
        "total": total,
        "l_tok": l_tok.detach(),
        "l_pres": l_pres_total.detach(),
        "l_rec": l_rec_total.detach(),
        "l_cf": l_cf_total.detach(),
        "l_cons": l_cons_total.detach(),
    }


def load_recovery_model_from_checkpoint(
    ckpt_path: Path,
    device: torch.device,
    grow_if_consolidated: bool = True,
) -> tuple[NativeRecurrentGraphRecovery074, set[int], dict[str, Any], bool]:
    """Load 073B (1-bit consolidated), 073BR3 (unconsolidated), or 074 recovery checkpoint cleanly."""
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
    model = NativeRecurrentGraphRecovery074(base).to(device)

    sd = ckpt["state_dict"]
    if any(k.startswith("base.") for k in sd):
        model.load_state_dict(sd)
    else:
        # Loading directly from a 073B / 073BR3 base grounder checkpoint
        model.base.load_state_dict(sd)

    grew = False
    if grow_if_consolidated and not model.base.active:
        model.grow(init_gate=0.05)
        model.to(device)
        grew = True

    seen = set(ckpt.get("seen_hashes", []))
    return model, seen, ckpt, grew


class NeuralGraphRecoveryInterface074:
    """Inference interface exposing `NativeRecurrentGraphRecovery074` as a drop-in grounder for `NEXUS-073A`."""

    def __init__(
        self,
        ckpt_path: Path,
        device: str = "cuda",
        recovery_steps: int = 3,
        use_soft_feedback: bool = True,
        use_hrl_gate: bool = True,
        rel_threshold: float = 0.45,
    ):
        self.device = torch.device(device if (device == "cpu" or torch.cuda.is_available()) else "cpu")
        self.recovery_steps = recovery_steps
        self.use_soft_feedback = use_soft_feedback
        self.use_hrl_gate = use_hrl_gate
        self.rel_threshold = rel_threshold
        self.model, self.seen_hashes, ckpt, _ = load_recovery_model_from_checkpoint(
            ckpt_path, self.device, grow_if_consolidated=False
        )
        self.model.eval()
        self.topology = self.model.topology()
        self.metrics = ckpt.get("metrics", {})
        self.last_recovery_trace: dict[str, Any] = {}

    @torch.no_grad()
    def ground_document(self, sentences: list[str]) -> r4.RelationalDocumentGraph:
        if not sentences:
            return r4.RelationalDocumentGraph([], [], [], [], [], [], [])

        toks: list[str] = []
        sids: list[int] = []
        for s_idx, sent in enumerate(sentences[:self.model.base.max_sents]):
            stoks = gr71r3.tokenize_words(sent)
            if not stoks:
                continue
            if toks:
                toks.append("[SEP]")
                sids.append(s_idx)
            for tk in stoks:
                if len(toks) >= self.model.base.max_len:
                    break
                toks.append(tk)
                sids.append(s_idx)
            if len(toks) >= self.model.base.max_len:
                break

        if not toks:
            return r4.RelationalDocumentGraph(sentences, [], [], [], [], [], [])

        T = len(toks)
        max_s = min(len(sentences), self.model.base.max_sents)
        w = torch.zeros((1, T), dtype=torch.long, device=self.device)
        p = torch.zeros((1, T), dtype=torch.long, device=self.device)
        s = torch.zeros((1, T), dtype=torch.long, device=self.device)
        ortho = torch.zeros((1, T, 2), dtype=torch.float32, device=self.device)
        sid_t = torch.tensor([sids], dtype=torch.long, device=self.device)
        pm = torch.zeros((1, T), dtype=torch.bool, device=self.device)

        for ti, tok in enumerate(toks):
            hw, hp, hs, is_num, is_cap = gr71r3.token_features(tok)
            w[0, ti] = hw if (not self.seen_hashes or hw in self.seen_hashes) else 0
            p[0, ti], s[0, ti] = hp, hs
            ortho[0, ti, 0], ortho[0, ti, 1] = float(is_num), float(is_cap)

        out = self.model.forward_recovery(
            w, p, s, ortho, sid_t, pm, max_s,
            max_steps=self.recovery_steps,
            use_soft_feedback=self.use_soft_feedback,
            use_hrl_gate=self.use_hrl_gate,
        )

        # Record step-by-step edge delta trace for `/recovery`
        init_ids = out["step_rels"][0][0].argmax(-1)
        final_ids = out["f_rel"][0].argmax(-1)
        changed_pairs = int((init_ids != final_ids).sum().item())
        self.last_recovery_trace = {
            "steps_executed": out["steps_executed"],
            "pairs_revised": changed_pairs,
            "use_soft_feedback": self.use_soft_feedback,
            "use_hrl_gate": self.use_hrl_gate,
        }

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
                        rel=REL_TYPES[rid], head_idx=hi, dep_idx=di,
                        head_tok=toks[hi], dep_tok=toks[di],
                        head_sent=sids[hi], dep_sent=sids[di], conf=round(conf, 3),
                    ))

        return r4.RelationalDocumentGraph(
            sentences=sentences[:max_s], tokens=toks, sent_ids=sids,
            token_roles=tok_roles, sent_roles=s_roles, sent_confs=s_confs, edges=edges,
        )
