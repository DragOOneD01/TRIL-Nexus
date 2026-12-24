"""NEXUS-074R5: Native Cognitive Recovery Integration (Sections A, B, C, D, F).

Integrates ACTUAL frozen validated historical TRIL checkpoints via explicit trainable
representation adapters (no newly initialized MLPs mislabeled as historical competencies):
  - Frozen Typed Binding Core (`runs/NEXUS-005R7/direct/selected.pt`)
  - Frozen HRL Rollout Controller (`runs/NEXUS-006/controller.pt`)
  - Frozen Learned Verifier (`runs/NEXUS-008/verifier.pt` + calibrated threshold)
  - Frozen Premise Consistency Verifier (`runs/NEXUS-012R6/premise_verifier.pt`)
  - Complete Original 073B Grounder (Pass-1 Contextual Encoder + Pass-2 Soft Feedback)

Key architectural upgrades over NEXUS-074R1..R4:
  - Section B: Typed, directional per-relation message aggregation (`out_rel_bank`,
    `in_rel_bank` over all K relation types) preserving relation identity, argument roles,
    source/destination direction, and direct access to original linguistic evidence `h_ctx`.
  - Section C: Selective per-pair edit gate (`edit_gate_ij`) driven by 008 verifier
    suspicion & HRL 006 decision so correct edges are preserved while wrong/uncertain
    edges are selectively replaced without ±5 artificial walls.
  - Section D: Direct supervision (`L_ctrl_006`) on the 006 HRL controller's 3 native
    actions (`0=RECOVER, 1=VERIFY_REBIND, 2=ACCEPT`) + evidence/verification-based halting.
  - Section F: Retention teacher helper executes the COMPLETE original 073B Pass-1 + Pass-2
    inference path (`f_tok, f_sent, f_rel`), failing explicitly if checkpoint is missing.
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
NUM_RELS = len(REL_TYPES)
COREF_ID = r4.REL2ID["COREF_OF"]

DEFAULT_CKPT_005R7 = ROOT / "runs" / "NEXUS-005R7" / "direct" / "selected.pt"
DEFAULT_CKPT_006 = ROOT / "runs" / "NEXUS-006" / "controller.pt"
DEFAULT_CKPT_008 = ROOT / "runs" / "NEXUS-008" / "verifier.pt"
DEFAULT_CKPT_012R6 = ROOT / "runs" / "NEXUS-012R6" / "premise_verifier.pt"


class FrozenTypedBinding005R7Adapter(nn.Module):
    """Restores exact frozen `005R7` Typed Binding weights + explicit trainable I/O adapters."""

    def __init__(self, width: int, ckpt_path: Path = DEFAULT_CKPT_005R7):
        super().__init__()
        if not ckpt_path.exists():
            raise FileNotFoundError(f"Required historical 005R7 Typed Binding checkpoint missing: `{ckpt_path}`")
        raw = torch.load(ckpt_path, map_location="cpu", weights_only=False)
        sd = raw["model"]

        # Exact frozen 005R7 modules: LayerNorm(1024)->Linear(1024,128)->ReLU->Linear(128,128) + endpoints + query
        self.enc_ln = nn.LayerNorm(1024)
        self.enc_l1 = nn.Linear(1024, 128)
        self.enc_l2 = nn.Linear(128, 128)
        self.endpoints = nn.Linear(128, 32)
        self.query = nn.Linear(32, 128)

        self.enc_ln.load_state_dict({"weight": sd["encoder.0.weight"], "bias": sd["encoder.0.bias"]})
        self.enc_l1.load_state_dict({"weight": sd["encoder.1.weight"], "bias": sd["encoder.1.bias"]})
        self.enc_l2.load_state_dict({"weight": sd["encoder.3.weight"], "bias": sd["encoder.3.bias"]})
        self.endpoints.load_state_dict({"weight": sd["endpoints.weight"], "bias": sd["endpoints.bias"]})
        self.query.load_state_dict({"weight": sd["query.weight"], "bias": sd["query.bias"]})

        for m in (self.enc_ln, self.enc_l1, self.enc_l2, self.endpoints, self.query):
            for p in m.parameters():
                p.requires_grad_(False)

        # Explicit trainable representation adapters (clearly separated from frozen 005R7 weights)
        self.adapter_in = nn.Linear(width + len(TOKEN_ROLES), 1024, bias=False)
        self.adapter_out = nn.Linear(128, width, bias=False)
        self.bind_norm = nn.LayerNorm(width)
        self.rebind_gate = nn.Parameter(torch.tensor(0.0))

    def forward(
        self,
        h_ctx: torch.Tensor,
        h_state: torch.Tensor,
        tok_logits: torch.Tensor,
    ) -> torch.Tensor:
        tok_probs = F.softmax(tok_logits, dim=-1)
        x_1024 = self.adapter_in(torch.cat([h_state, tok_probs], dim=-1))
        # Execute actual frozen 005R7 Typed Binding core
        z = F.relu(self.enc_l1(self.enc_ln(x_1024)))
        z = self.enc_l2(z)
        ep = self.endpoints(z)
        q = self.query(ep)
        bound_delta = self.adapter_out(0.5 * z + 0.5 * q)
        g = torch.sigmoid(self.rebind_gate)
        # Preserve direct anchor to original linguistic evidence `h_ctx`
        return self.bind_norm(0.25 * h_ctx + 0.75 * h_state + 0.35 * g * bound_delta)


class FrozenHRLController006Adapter(nn.Module):
    """Restores exact frozen `006` HRL Rollout Controller (`12->48->48->3`) + explicit adapter."""

    def __init__(self, width: int, ckpt_path: Path = DEFAULT_CKPT_006):
        super().__init__()
        if not ckpt_path.exists():
            raise FileNotFoundError(f"Required historical 006 HRL Controller checkpoint missing: `{ckpt_path}`")
        raw = torch.load(ckpt_path, map_location="cpu", weights_only=False)
        sd = raw["model"]

        self.net = nn.Sequential(
            nn.Linear(12, 48),
            nn.ReLU(),
            nn.Linear(48, 48),
            nn.ReLU(),
            nn.Linear(48, 3),
        )
        self.net.load_state_dict({k[4:] if k.startswith("net.") else k: v for k, v in sd.items()}, strict=True)
        for p in self.net.parameters():
            p.requires_grad_(False)

        # Explicit trainable representation adapter mapping cognitive + verifier diagnostics -> 12-dim 006 state
        self.adapter_in = nn.Sequential(
            nn.Linear(width + 8, 64),
            nn.GELU(),
            nn.Linear(64, 12),
        )

    def forward(
        self,
        h_bound: torch.Tensor,
        pad_mask: torch.Tensor,
        diag_vec: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        valid = (~pad_mask).float().unsqueeze(-1)
        pooled = (h_bound * valid).sum(dim=1) / valid.sum(dim=1).clamp(min=1.0)  # [B, W]
        state_12 = self.adapter_in(torch.cat([pooled, diag_vec], dim=-1))
        # Execute actual frozen 006 HRL controller weights -> 3 native actions: [RECOVER, VERIFY_REBIND, ACCEPT]
        action_logits = self.net(state_12)  # [B, 3]
        action_probs = F.softmax(action_logits, dim=-1)
        return {
            "action_logits": action_logits,
            "action_probs": action_probs,
            "p_recover": action_probs[:, 0],
            "p_verify_rebind": action_probs[:, 1],
            "p_accept": action_probs[:, 2],
        }


class FrozenVerifier008Adapter(nn.Module):
    """Restores exact frozen `008` Verifier (`136->96->64->1` + threshold) + explicit adapter."""

    def __init__(self, width: int, ckpt_path: Path = DEFAULT_CKPT_008):
        super().__init__()
        if not ckpt_path.exists():
            raise FileNotFoundError(f"Required historical 008 Verifier checkpoint missing: `{ckpt_path}`")
        raw = torch.load(ckpt_path, map_location="cpu", weights_only=False)
        sd = raw["model"]
        self.register_buffer("threshold", torch.tensor(float(raw.get("threshold", 0.5))))

        self.net = nn.Sequential(
            nn.Linear(136, 96),
            nn.ReLU(),
            nn.Linear(96, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
        )
        self.net.load_state_dict({
            "0.weight": sd["net.0.weight"], "0.bias": sd["net.0.bias"],
            "2.weight": sd["net.2.weight"], "2.bias": sd["net.2.bias"],
            "4.weight": sd["net.4.weight"], "4.bias": sd["net.4.bias"],
        }, strict=True)
        for p in self.net.parameters():
            p.requires_grad_(False)

        # Explicit trainable adapter: per-token state + 4 structural invariants -> 136-dim 008 verifier input
        self.adapter_in = nn.Linear(width + 4, 136)

    def forward(
        self,
        h_bound: torch.Tensor,
        tok_diag: torch.Tensor,
        pad_mask: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        x_136 = self.adapter_in(torch.cat([h_bound, tok_diag], dim=-1))  # [B, T, 136]
        ver_logits = self.net(x_136).squeeze(-1)  # [B, T]
        ver_probs = torch.sigmoid(ver_logits)
        valid = (~pad_mask).float()
        mean_ver = (ver_probs * valid).sum(dim=-1) / valid.sum(dim=-1).clamp(min=1.0)  # [B]
        return {
            "tok_ver_prob": ver_probs,  # [B, T] in (0, 1); higher = verified valid
            "graph_ver_prob": mean_ver,  # [B]
            "ver_pass": mean_ver >= self.threshold,
        }


class FrozenPremiseVerifier012R6Adapter(nn.Module):
    """Restores exact frozen `012R6` Premise Verifier (`enc: 7->32->32`, `score: 69->48->1`) + explicit adapter."""

    def __init__(self, ckpt_path: Path = DEFAULT_CKPT_012R6):
        super().__init__()
        if not ckpt_path.exists():
            raise FileNotFoundError(f"Required historical 012R6 Premise Verifier checkpoint missing: `{ckpt_path}`")
        raw = torch.load(ckpt_path, map_location="cpu", weights_only=False)
        sd = raw["model"]

        self.enc = nn.Sequential(nn.Linear(7, 32), nn.ReLU(), nn.Linear(32, 32))
        self.score = nn.Sequential(nn.Linear(69, 48), nn.ReLU(), nn.Linear(48, 1))
        self.enc.load_state_dict({
            "0.weight": sd["enc.0.weight"], "0.bias": sd["enc.0.bias"],
            "2.weight": sd["enc.2.weight"], "2.bias": sd["enc.2.bias"],
        }, strict=True)
        self.score.load_state_dict({
            "0.weight": sd["score.0.weight"], "0.bias": sd["score.0.bias"],
            "2.weight": sd["score.2.weight"], "2.bias": sd["score.2.bias"],
        }, strict=True)
        for m in (self.enc, self.score):
            for p in m.parameters():
                p.requires_grad_(False)

        # Explicit trainable adapter: 6 graph-level premise/consistency stats -> 7-dim enc input + 5-dim summary
        self.adapter_enc = nn.Linear(6, 7)
        self.adapter_aux = nn.Linear(6, 5)

    def forward(self, graph_stats_6: torch.Tensor) -> torch.Tensor:
        e = self.enc(self.adapter_enc(graph_stats_6))  # [B, 32]
        aux = self.adapter_aux(graph_stats_6)  # [B, 5]
        s_in = torch.cat([e, e, aux], dim=-1)  # [B, 69]
        return torch.sigmoid(self.score(s_in).squeeze(-1))  # [B]


class TypedDirectionalRelationalFeedback074R5(nn.Module):
    """Section B: Typed, directional per-relation feedback + selective per-pair edit gate (Section C).

    Preserves relation identity (all K types separately), source/destination direction
    (distinct `out_rel_proj` vs `in_rel_proj` per relation type), argument roles,
    and direct access to original linguistic evidence `h_ctx`.
    """

    def __init__(self, width: int, num_rels: int = NUM_RELS):
        super().__init__()
        self.width = width
        self.num_rels = num_rels
        # Per-relation directional embeddings (head->dep vs dep->head)
        self.out_rel_emb = nn.Parameter(torch.randn(num_rels, width) * 0.04)
        self.in_rel_emb = nn.Parameter(torch.randn(num_rels, width) * 0.04)
        self.out_mix = nn.Linear(width, width, bias=False)
        self.in_mix = nn.Linear(width, width, bias=False)
        # Episodic in-context entity working-memory projection (explicitly labeled as episodic buffer)
        self.episodic_coref_proj = nn.Linear(width, width, bias=False)
        # Selective per-pair edit gate (Section C): preserves verified edges, edits suspicious/uncertain ones
        self.edit_gate_head = nn.Sequential(
            nn.Linear(6, 24),
            nn.GELU(),
            nn.Linear(24, 1),
        )

    def compute_typed_messages(
        self,
        h_state: torch.Tensor,
        rel_probs: torch.Tensor,
        pad_mask: torch.Tensor,
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """Aggregate typed directional outgoing (`head->dep`), incoming (`dep->head`), and episodic `COREF_OF` messages."""
        valid_pair = (~pad_mask).unsqueeze(1) & (~pad_mask).unsqueeze(2)
        rp = rel_probs.masked_fill(~valid_pair.unsqueeze(-1), 0.0)  # [B, T, T, K]
        # Exclude NONE (index 0) for active typed edges
        active_rp = rp[..., 1:]  # [B, T, T, K-1]

        # Outgoing typed message for head i: sum_{j, k>=1} P(i->j = k) * (h_j + out_rel_emb[k])
        out_total_w = active_rp.sum(dim=(-2, -1), keepdim=False).clamp(min=1.0).unsqueeze(-1)  # [B, T, 1]
        out_rel_mass = active_rp.sum(dim=2)  # [B, T, K-1]
        out_type_vec = torch.matmul(out_rel_mass, self.out_rel_emb[1:])  # [B, T, W]
        out_node_w = active_rp.sum(dim=-1)  # [B, T, T]
        out_node_vec = torch.bmm(out_node_w, h_state)  # [B, T, W]
        out_msg = self.out_mix((out_node_vec + out_type_vec) / out_total_w)

        # Incoming typed message for dep j: sum_{i, k>=1} P(i->j = k) * (h_i + in_rel_emb[k])
        in_total_w = active_rp.sum(dim=(1, 3), keepdim=False).clamp(min=1.0).unsqueeze(-1)  # [B, T, 1]
        in_rel_mass = active_rp.sum(dim=1)  # [B, T, K-1]
        in_type_vec = torch.matmul(in_rel_mass, self.in_rel_emb[1:])  # [B, T, W]
        in_node_w = active_rp.sum(dim=-1).transpose(1, 2)  # [B, T, T]
        in_node_vec = torch.bmm(in_node_w, h_state)  # [B, T, W]
        in_msg = self.in_mix((in_node_vec + in_type_vec) / in_total_w)

        # Episodic cross-sentence entity memory via COREF_OF
        coref_w = rp[..., COREF_ID]
        coref_norm = coref_w / coref_w.sum(dim=-1, keepdim=True).clamp(min=1.0)
        episodic_msg = self.episodic_coref_proj(torch.bmm(coref_norm, h_state))
        return out_msg, in_msg, episodic_msg

    def compute_selective_edit_gate(
        self,
        rel_probs: torch.Tensor,
        tok_ver_prob: torch.Tensor,
        p_recover: torch.Tensor,
        p_verify_rebind: torch.Tensor,
        pad_mask: torch.Tensor,
    ) -> torch.Tensor:
        """Per-pair selective edit gate `[B, T, T, 1]` driven by 008 verifier + entropy + HRL 006 action."""
        B, T, _, _ = rel_probs.shape
        pair_ent = -(rel_probs * rel_probs.clamp_min(1e-7).log()).sum(dim=-1)  # [B, T, T]
        max_p = rel_probs.max(dim=-1).values  # [B, T, T]
        ver_h = tok_ver_prob.unsqueeze(2).expand(B, T, T)
        ver_d = tok_ver_prob.unsqueeze(1).expand(B, T, T)
        pr = p_recover.view(B, 1, 1).expand(B, T, T)
        pv = p_verify_rebind.view(B, 1, 1).expand(B, T, T)
        feats = torch.stack([pair_ent, 1.0 - max_p, 1.0 - ver_h, 1.0 - ver_d, pr, pv], dim=-1)  # [B, T, T, 6]
        gate = torch.sigmoid(self.edit_gate_head(feats))  # [B, T, T, 1]
        valid_pair = ((~pad_mask).unsqueeze(1) & (~pad_mask).unsqueeze(2)).unsqueeze(-1)
        return gate * valid_pair.float()


class NativeCognitiveRecovery074R5(nn.Module):
    """Full NEXUS-074R5 architecture integrating real frozen 005R7/006/008/012R6 + 073B."""

    def __init__(
        self,
        base: g3.NativeGrowthRelationalGrounderR3,
        ckpt_005r7: Path = DEFAULT_CKPT_005R7,
        ckpt_006: Path = DEFAULT_CKPT_006,
        ckpt_008: Path = DEFAULT_CKPT_008,
        ckpt_012r6: Path = DEFAULT_CKPT_012R6,
    ):
        super().__init__()
        self.base = base
        W = base.width
        # Restored frozen historical TRIL competencies + explicit adapters
        self.typed_binding_005r7 = FrozenTypedBinding005R7Adapter(W, ckpt_005r7)
        self.hrl_controller_006 = FrozenHRLController006Adapter(W, ckpt_006)
        self.verifier_008 = FrozenVerifier008Adapter(W, ckpt_008)
        self.premise_verifier_012r6 = FrozenPremiseVerifier012R6Adapter(ckpt_012r6)
        # Typed directional relational feedback + selective edit gate
        self.rel_feedback = TypedDirectionalRelationalFeedback074R5(W, NUM_RELS)
        self.self_loop_suppress = nn.Parameter(torch.tensor(1.5))

    def growing_linears(self):
        return self.base.growing_linears()

    def consolidate(self) -> None:
        self.base.consolidate()

    def grow(self, init_gate: float = 0.05) -> None:
        self.base.grow(init_gate=init_gate)

    def topology(self) -> dict[str, Any]:
        t = dict(self.base.topology())
        t["restored_frozen_competencies"] = ["005R7_typed_binding", "006_hrl_controller", "008_verifier", "012R6_premise_verifier"]
        return t

    def encode_context(
        self,
        w_ids: torch.Tensor,
        p_ids: torch.Tensor,
        s_ids: torch.Tensor,
        ortho: torch.Tensor,
        sent_ids: torch.Tensor,
        pad_mask: torch.Tensor,
    ) -> torch.Tensor:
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

    @staticmethod
    def _structural_diagnostics(
        rel_logits: torch.Tensor,
        pad_mask: torch.Tensor,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """Compute per-token [B, T, 4] and per-graph [B, 4] structural consistency invariants."""
        B, T, _, _ = rel_logits.shape
        device = rel_logits.device
        valid_tok = ~pad_mask
        valid_pair = valid_tok.unsqueeze(1) & valid_tok.unsqueeze(2)
        probs = F.softmax(rel_logits, dim=-1)

        eye = torch.eye(T, dtype=torch.bool, device=device).unsqueeze(0).expand(B, T, T)
        diag_viol = (1.0 - probs[..., 0]).masked_select(eye).reshape(B, T) * valid_tok.float()
        coref_sum = probs[..., COREF_ID].masked_fill(~valid_pair, 0.0).sum(dim=-1)
        coref_excess = F.relu(coref_sum - 1.0) * valid_tok.float()
        ent = -(probs * probs.clamp_min(1e-7).log()).sum(dim=-1).masked_fill(~valid_pair, 0.0).mean(dim=-1)
        active_mass = (1.0 - probs[..., 0]).masked_fill(~valid_pair, 0.0)
        deg = (active_mass.sum(dim=-1) + active_mass.sum(dim=-2)) / max(1.0, float(T))

        tok_diag = torch.stack([diag_viol, coref_excess, ent, deg], dim=-1)
        denom = valid_tok.float().sum(dim=-1).clamp(min=1.0)
        graph_4 = torch.stack([
            diag_viol.sum(dim=-1) / denom,
            coref_excess.sum(dim=-1) / denom,
            (ent * valid_tok.float()).sum(dim=-1) / denom,
            (deg * valid_tok.float()).sum(dim=-1) / denom,
        ], dim=-1)
        return tok_diag, graph_4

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
        use_hrl_006: bool = True,
        use_typed_binding_005r7: bool = True,
        use_soft_feedback: bool = True,
        use_verifiers: bool = True,
        matched_compute_no_early_halt: bool = False,
    ) -> dict[str, Any]:
        """Run Contextual Encoder -> 005R7 Typed Binding -> 006 HRL Controller -> Recovery -> 008/012R6 Verify -> loop."""
        B, T = w_ids.shape
        device = w_ids.device

        # 1. Contextual Encoder + Complete Original 073B Pass-1/Pass-2 initial candidate when no override
        h_ctx = self.encode_context(w_ids, p_ids, s_ids, ortho, sent_ids, pad_mask)
        c_tok = self.base.coarse_tok_head(h_ctx)
        c_sent = self.base.coarse_sent_head(self.base._pool_sentences(h_ctx, sent_ids, pad_mask, max_s))
        c_rel = self.base.coarse_rel_head(h_ctx)

        # 2. Initial Typed Binding via frozen 005R7
        cur_h = self.typed_binding_005r7(h_ctx, h_ctx, c_tok) if use_typed_binding_005r7 else h_ctx
        cur_tok = c_tok
        cur_sent = c_sent
        cur_rel = init_rel_override if init_rel_override is not None else c_rel

        step_toks: list[torch.Tensor] = [cur_tok]
        step_sents: list[torch.Tensor] = [cur_sent]
        step_rels: list[torch.Tensor] = [cur_rel]
        ctrl_logits_steps: list[torch.Tensor] = []
        ver008_steps: list[torch.Tensor] = []
        ver012_steps: list[torch.Tensor] = []
        hrl_trace: list[dict[str, Any]] = []
        steps_executed = 0

        if max_steps > 0 and use_soft_feedback:
            eye = torch.eye(T, dtype=torch.bool, device=device).unsqueeze(0).expand(B, T, T)
            for st in range(1, max_steps + 1):
                # 3. Structural + Frozen 008 + Frozen 012R6 Verification of current state
                tok_diag, graph_4 = self._structural_diagnostics(cur_rel, pad_mask)
                if use_verifiers:
                    v008 = self.verifier_008(cur_h, tok_diag, pad_mask)
                    tok_ver_prob = v008["tok_ver_prob"]
                    g_ver_008 = v008["graph_ver_prob"]
                    g_stats_6 = torch.cat([
                        graph_4,
                        g_ver_008.unsqueeze(-1),
                        torch.full((B, 1), st / max(1, max_steps), device=device),
                    ], dim=-1)
                    g_ver_012 = self.premise_verifier_012r6(g_stats_6)
                else:
                    tok_ver_prob = torch.full((B, T), 0.5, device=device)
                    g_ver_008 = torch.full((B,), 0.5, device=device)
                    g_ver_012 = torch.full((B,), 0.5, device=device)

                ver008_steps.append(g_ver_008)
                ver012_steps.append(g_ver_012)

                # 4. Frozen 006 HRL Controller decision: [RECOVER, VERIFY_REBIND, ACCEPT]
                diag_8 = torch.cat([
                    graph_4,
                    g_ver_008.unsqueeze(-1),
                    g_ver_012.unsqueeze(-1),
                    torch.full((B, 1), st / max(1, max_steps), device=device),
                    (1.0 - F.softmax(cur_rel.detach(), dim=-1).max(dim=-1).values).mean(dim=(1, 2)).unsqueeze(-1),
                ], dim=-1)

                if use_hrl_006:
                    ctrl = self.hrl_controller_006(cur_h, pad_mask, diag_8)
                    ctrl_logits = ctrl["action_logits"]
                    p_rec = ctrl["p_recover"]
                    p_ver = ctrl["p_verify_rebind"]
                    p_acc = ctrl["p_accept"]
                else:
                    # Matched-compute control: uniform fixed policy, no 006 cognitive selection
                    ctrl_logits = torch.zeros((B, 3), device=device)
                    p_rec = torch.full((B,), 1.0 / 3.0, device=device)
                    p_ver = torch.full((B,), 1.0 / 3.0, device=device)
                    p_acc = torch.full((B,), 1.0 / 3.0, device=device)

                ctrl_logits_steps.append(ctrl_logits)

                # Evidence & verification-based acceptance during inference (Section D)
                if not self.training and use_hrl_006 and not matched_compute_no_early_halt and st > 1:
                    ver_ok = (g_ver_008.min().item() >= float(self.verifier_008.threshold.item())) and (g_ver_012.min().item() >= 0.60)
                    acc_dom = (p_acc > p_rec).all().item() and (p_acc > p_ver).all().item()
                    if ver_ok and acc_dom:
                        hrl_trace.append({
                            "step": st, "halted_by_hrl_006": True,
                            "p_recover": round(float(p_rec.mean().item()), 4),
                            "p_verify_rebind": round(float(p_ver.mean().item()), 4),
                            "p_accept": round(float(p_acc.mean().item()), 4),
                            "ver008": round(float(g_ver_008.mean().item()), 4),
                            "ver012r6": round(float(g_ver_012.mean().item()), 4),
                        })
                        break

                # 5. Typed Directional Relational Feedback (Section B) + Pass-2 Soft Feedback backbone
                tok_fb = cur_tok
                rel_fb = cur_rel
                if self.training and corrupt_prob > 0.0:
                    m_t = (torch.rand((B, T, 1), device=device) < corrupt_prob).float()
                    tok_fb = tok_fb + m_t * torch.randn_like(tok_fb) * 1.5
                    m_r = (torch.rand((B, T, T, 1), device=device) < corrupt_prob).float()
                    rel_fb = rel_fb + m_r * torch.randn_like(rel_fb) * 1.5

                soft_roles = F.softmax(tok_fb, dim=-1)
                rel_probs = F.softmax(rel_fb, dim=-1)
                out_msg, in_msg, epi_msg = self.rel_feedback.compute_typed_messages(cur_h, rel_probs, pad_mask)

                # Preserve direct access to original linguistic evidence `h_ctx`
                h2 = (
                    0.35 * h_ctx
                    + 0.65 * cur_h
                    + self.base.role_fb_emb(soft_roles)
                    + 0.45 * out_msg
                    + 0.35 * in_msg
                    + 0.25 * epi_msg
                )
                for blk in self.base.blocks2:
                    h2 = blk(h2, pad_mask)
                h2 = self.base.norm2(h2)

                cand_tok = self.base.fine_tok_head(h2)
                cand_sent = self.base.fine_sent_head(self.base._pool_sentences(h2, sent_ids, pad_mask, max_s))
                cand_rel = self.base.fine_rel_head(h2)

                # Suppress diagonal self-loops when verifier/controller flags structural repair
                diag_boost = torch.zeros_like(cand_rel)
                diag_boost[..., 0] = eye.float() * F.softplus(self.self_loop_suppress) * p_ver.view(B, 1, 1)
                cand_rel = cand_rel + diag_boost

                # 6. Selective per-pair edit gate (Section C): preserve correct edges, replace suspicious/wrong ones
                edit_gate = self.rel_feedback.compute_selective_edit_gate(
                    rel_probs, tok_ver_prob, p_rec, p_ver, pad_mask
                )  # [B, T, T, 1]
                tok_gate = (1.0 - p_acc).view(B, 1, 1)

                rev_tok = (1.0 - 0.5 * tok_gate) * cur_tok + (0.5 * tok_gate) * cand_tok
                rev_rel = (1.0 - edit_gate) * cur_rel + edit_gate * cand_rel

                # 7. Recurrent feedback loop BACK INTO frozen 005R7 Typed Binding!
                cur_h = self.typed_binding_005r7(h_ctx, h2, rev_tok) if use_typed_binding_005r7 else h2
                cur_tok = rev_tok
                cur_sent = cand_sent
                cur_rel = rev_rel

                step_toks.append(cur_tok)
                step_sents.append(cur_sent)
                step_rels.append(cur_rel)
                steps_executed = st

                hrl_trace.append({
                    "step": st, "halted_by_hrl_006": False,
                    "p_recover": round(float(p_rec.mean().item()), 4),
                    "p_verify_rebind": round(float(p_ver.mean().item()), 4),
                    "p_accept": round(float(p_acc.mean().item()), 4),
                    "ver008": round(float(g_ver_008.mean().item()), 4),
                    "ver012r6": round(float(g_ver_012.mean().item()), 4),
                    "mean_edit_gate": round(float(edit_gate.mean().item()), 4),
                })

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
            "ctrl_logits_steps": ctrl_logits_steps,
            "ver008_steps": ver008_steps,
            "ver012_steps": ver012_steps,
            "steps_executed": steps_executed,
            "hrl_trace": hrl_trace,
        }


@torch.no_grad()
def run_complete_073b_teacher(
    teacher_base: g3.NativeGrowthRelationalGrounderR3,
    w_in: torch.Tensor,
    b: dict[str, Any],
) -> dict[str, torch.Tensor]:
    """Section F: Execute the COMPLETE original 073B inference path (Pass 1 + Pass 2 Soft Feedback)."""
    teacher_base.eval()
    return teacher_base(w_in, b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"])


def recovery_objective_loss_074r5(
    out: dict[str, Any],
    b: dict[str, Any],
    batch_docs: list[dict[str, Any]],
    init_pred_mat: torch.Tensor,
    rel_weights: torch.Tensor,
    max_len: int,
) -> dict[str, torch.Tensor]:
    """Differentiable recovery + direct 006 HRL controller supervision + 008/012R6 verifier alignment."""
    y_tok = b["y_tok"]
    y_sent = b["y_sent"]
    y_rel = b["y_rel"]
    valid_rel = y_rel != -100
    device = y_rel.device

    l_tok = F.cross_entropy(out["f_tok"].reshape(-1, len(TOKEN_ROLES)), y_tok.reshape(-1), ignore_index=-100)
    l_sent = F.cross_entropy(out["f_sent"].reshape(-1, len(SENT_ROLES)), y_sent.reshape(-1), ignore_index=-100)

    init_correct = valid_rel & (init_pred_mat == y_rel)
    init_wrong = valid_rel & (init_pred_mat != y_rel)

    l_pres = torch.tensor(0.0, device=device)
    l_rec = torch.tensor(0.0, device=device)
    l_cons = torch.tensor(0.0, device=device)
    l_cf = torch.tensor(0.0, device=device)
    l_ctrl = torch.tensor(0.0, device=device)
    l_ver = torch.tensor(0.0, device=device)

    step_rels = out["step_rels"][1:] if len(out["step_rels"]) > 1 else out["step_rels"]
    ctrl_steps = out["ctrl_logits_steps"]
    v008_steps = out["ver008_steps"]
    v012_steps = out["ver012_steps"]

    for idx, r_logits in enumerate(step_rels):
        step_w = 1.0 if idx == len(step_rels) - 1 else 0.5
        per_pair = F.cross_entropy(
            r_logits.reshape(-1, NUM_RELS), y_rel.reshape(-1),
            weight=rel_weights, ignore_index=-100, reduction="none",
        ).reshape_as(y_rel)

        if init_correct.any():
            l_pres = l_pres + step_w * per_pair[init_correct].mean()
        if init_wrong.any():
            l_rec = l_rec + step_w * per_pair[init_wrong].mean()

        probs = F.softmax(r_logits, dim=-1)
        B, T, _, _ = probs.shape
        diag_mask = torch.eye(T, dtype=torch.bool, device=device).unsqueeze(0).expand(B, T, T) & valid_rel
        l_diag = (1.0 - probs[..., 0])[diag_mask].mean() if diag_mask.any() else torch.tensor(0.0, device=device)
        coref_sum = probs[..., COREF_ID].masked_fill(~valid_rel, 0.0).sum(dim=-1)
        l_cons = l_cons + step_w * (l_diag + F.relu(coref_sum - 1.0).pow(2).mean())
        l_cf = l_cf + step_w * tr73b._counterfactual_discrimination_loss(r_logits, batch_docs, max_len)

        # Section D: Direct supervision of frozen 006 HRL controller (via adapter_in) & 008/012R6 verifiers!
        if idx < len(ctrl_steps):
            prev_pred = out["step_rels"][idx].detach().argmax(-1)
            has_err = (valid_rel & (prev_pred != y_rel)).any(dim=(1, 2))  # [B]
            # Check structural violation (self-loop or duplicate coref) in previous prediction
            eye = torch.eye(T, dtype=torch.bool, device=device).unsqueeze(0).expand(B, T, T)
            has_struct = (eye & valid_rel & (prev_pred != 0)).any(dim=(1, 2))
            # Target action: 2=ACCEPT (no errors), 1=VERIFY_REBIND (structural violation), 0=RECOVER (binding error)
            target_act = torch.where(
                ~has_err,
                torch.full((B,), 2, dtype=torch.long, device=device),
                torch.where(has_struct, torch.ones(B, dtype=torch.long, device=device), torch.zeros(B, dtype=torch.long, device=device)),
            )
            l_ctrl = l_ctrl + step_w * F.cross_entropy(ctrl_steps[idx], target_act)

            # Supervise 008 & 012R6 verifier adapters so clean graphs score ~1.0 and erroneous graphs score ~0.0
            ver_target = (~has_err).float()
            l_ver = l_ver + step_w * (
                F.binary_cross_entropy(v008_steps[idx].clamp(1e-5, 1.0 - 1e-5), ver_target)
                + F.binary_cross_entropy(v012_steps[idx].clamp(1e-5, 1.0 - 1e-5), ver_target)
            )

    total = l_tok + 0.5 * l_sent + 2.2 * l_pres + 3.0 * l_rec + 1.2 * l_cf + 0.8 * l_cons + 0.7 * l_ctrl + 0.5 * l_ver
    return {
        "total": total,
        "l_tok": l_tok.detach(),
        "l_pres": l_pres.detach(),
        "l_rec": l_rec.detach(),
        "l_cf": l_cf.detach(),
        "l_cons": l_cons.detach(),
        "l_ctrl_006": l_ctrl.detach(),
        "l_ver_008_012r6": l_ver.detach(),
    }


def load_recovery_074r5_from_checkpoint(
    ckpt_path: Path,
    device: torch.device,
    grow_if_consolidated: bool = True,
) -> tuple[NativeCognitiveRecovery074R5, set[int], dict[str, Any], bool]:
    """Load 073B (1-bit consolidated), 073BR3 (unconsolidated), or 074R5 checkpoint cleanly."""
    if not ckpt_path.exists():
        raise FileNotFoundError(f"Checkpoint not found: `{ckpt_path}`")
    ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    topo = ckpt["topology"]
    cfg = dict(ckpt["model_cfg"])
    sd = ckpt["state_dict"]

    b1_idxs = [int(k.split("blocks1.")[1].split(".")[0]) for k in sd.keys() if "blocks1." in k]
    b2_idxs = [int(k.split("blocks2.")[1].split(".")[0]) for k in sd.keys() if "blocks2." in k]
    if b1_idxs:
        cfg["layers1"] = max(b1_idxs) + 1
    if b2_idxs:
        cfg["layers2"] = max(b2_idxs) + 1

    base = g3.NativeGrowthRelationalGrounderR3(
        width=int(cfg["width"]), heads=int(cfg["heads"]),
        layers1=int(cfg["layers1"]), layers2=int(cfg["layers2"]),
        ff_mult=int(cfg["ff_mult"]), rank=int(cfg["rank"]),
        frozen=int(topo["frozen_branches"]), active=bool(topo["active_plastic"]),
    ).to(device)
    model = NativeCognitiveRecovery074R5(base).to(device)

    is_074r5 = any(k.startswith("hrl_controller_006.") for k in sd.keys())
    if is_074r5:
        model.load_state_dict(sd, strict=True)
    else:
        base_sd = {k[5:] if k.startswith("base.") else k: v for k, v in sd.items()
                   if k.startswith("base.") or not any(k.startswith(p) for p in ("in_rel_proj.", "conflict_proj.", "step_gate", "hrl_controller.", "typed_binding.", "memory_branch.", "soft_feedback_branch.", "verifier_branch.", "rev_norm."))}
        model.base.load_state_dict(base_sd, strict=True)

    was_consolidated = not bool(topo["active_plastic"])
    if grow_if_consolidated and was_consolidated:
        model.grow(init_gate=0.05)
        model.to(device)

    seen_set = set(int(x) for x in ckpt.get("seen_word_ids", []))
    return model, seen_set, ckpt, is_074r5


def load_complete_073b_teacher_base(ckpt_path: Path, device: torch.device) -> g3.NativeGrowthRelationalGrounderR3:
    """Section F: Fail explicitly if requested 073B teacher checkpoint is missing; load complete frozen base."""
    if not ckpt_path.exists():
        raise FileNotFoundError(f"Requested 073B retention teacher checkpoint NOT found: `{ckpt_path}`")
    ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    topo = ckpt["topology"]
    cfg = dict(ckpt["model_cfg"])
    sd = ckpt["state_dict"]
    b1_idxs = [int(k.split("blocks1.")[1].split(".")[0]) for k in sd.keys() if "blocks1." in k]
    b2_idxs = [int(k.split("blocks2.")[1].split(".")[0]) for k in sd.keys() if "blocks2." in k]
    if b1_idxs:
        cfg["layers1"] = max(b1_idxs) + 1
    if b2_idxs:
        cfg["layers2"] = max(b2_idxs) + 1

    base = g3.NativeGrowthRelationalGrounderR3(
        width=int(cfg["width"]), heads=int(cfg["heads"]),
        layers1=int(cfg["layers1"]), layers2=int(cfg["layers2"]),
        ff_mult=int(cfg["ff_mult"]), rank=int(cfg["rank"]),
        frozen=int(topo["frozen_branches"]), active=bool(topo["active_plastic"]),
    ).to(device)
    base_sd = {k[5:] if k.startswith("base.") else k: v for k, v in sd.items()
               if k.startswith("base.") or not any(k.startswith(p) for p in ("hrl_", "typed_", "verifier_", "premise_", "rel_feedback.", "self_loop_"))}
    base.load_state_dict(base_sd, strict=True)
    base.eval()
    for p in base.parameters():
        p.requires_grad_(False)
    return base


class NeuralCognitiveRecoveryInterface074R5:
    """Drop-in grounder interface for `NativeCognitiveEngine073A` using NEXUS-074R5."""

    def __init__(self, ckpt_path: Path, device: str = "cuda", recovery_steps: int = 3):
        if not ckpt_path.exists():
            raise FileNotFoundError(f"Explicitly requested NEXUS-074R5 checkpoint not found: `{ckpt_path}`")
        self.ckpt_path = ckpt_path
        self.device = torch.device(device if (device == "cuda" and torch.cuda.is_available()) else "cpu")
        self.recovery_steps = recovery_steps
        self.model, self.seen_word_ids, ckpt, _ = load_recovery_074r5_from_checkpoint(
            ckpt_path, self.device, grow_if_consolidated=False
        )
        self.model.eval()
        self.topology = self.model.topology()
        self.metrics = ckpt.get("metrics", {})
        self.last_recovery_trace: dict[str, Any] = {}

    @torch.no_grad()
    def _ground_window(self, sents: list[str], tokens: list[str], sent_ids: list[int]) -> dict[str, Any]:
        T = len(tokens)
        w = torch.tensor([[gr71r3.hash_tok(t, gr71r3.HASH_BUCKETS) for t in tokens]], dtype=torch.long, device=self.device)
        p = torch.tensor([[gr71r3.hash_tok(t[:3], gr71r3.SUB_BUCKETS) for t in tokens]], dtype=torch.long, device=self.device)
        s = torch.tensor([[gr71r3.hash_tok(t[-3:], gr71r3.SUB_BUCKETS) for t in tokens]], dtype=torch.long, device=self.device)
        ortho = torch.tensor([[gr71r3.ortho_features(t) for t in tokens]], dtype=torch.float32, device=self.device)
        sids = torch.tensor([sent_ids], dtype=torch.long, device=self.device)
        pm = torch.zeros((1, T), dtype=torch.bool, device=self.device)

        # Start from complete Pass-1+Pass-2 initial grounder logits so inference recovers real errors!
        init_full = self.model.base(w, p, s, ortho, sids, pm, len(sents))
        out = self.model.forward_recovery(
            w, p, s, ortho, sids, pm, max_s=len(sents),
            init_rel_override=init_full["f_rel"].detach(),
            max_steps=self.recovery_steps,
        )
        init_rel = out["step_rels"][0][0].argmax(-1)
        final_rel = out["f_rel"][0].argmax(-1)
        self.last_recovery_trace = {
            "checkpoint": str(self.ckpt_path),
            "steps_executed": int(out["steps_executed"]),
            "edges_revised": int((init_rel != final_rel).sum().item()),
            "hrl_006_steps": out["hrl_trace"],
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
