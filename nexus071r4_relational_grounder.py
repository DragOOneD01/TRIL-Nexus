"""NEXUS-071R4A: Neural Relational Language Acquisition (Multi-Sentence Transformer + Biaffine Relational Binding + 005R6 Soft Feedback).

Preserves and extends NEXUS-071R3's contextual Transformer + 005R6 Recurrent Soft-Feedback architecture:
  - Processes multi-sentence documents (with explicit `[SEP]` boundaries & sentence-ID embeddings) so the
    model learns cross-sentence entity continuity & coreference (`COREF_OF`), not isolated sentences.
  - Adds a learned Biaffine Relational Binding head (`005R7` Typed Binding + `019R1` Neural Cartography)
    predicting 11 directed semantic relations between token pairs `(head -> dep)`:
      NONE, HAS_PROPERTY, HAS_VALUE, HAS_UNIT, ARG_OF, QUANTIFIES,
      MODIFIES_TEMP, NEGATES, COND_TO, COREF_OF, REPORTS_STATE.
  - Pass 2 (`005R6` Recurrent Soft Feedback) feeds BOTH continuous expected token-role embeddings AND
    soft relational neighbor messages (`einsum('bijd,bjd->bid', softmax(rel_logits), H1)`) back into
    the refinement encoder — zero hard argmax!
  - Progressive 4-stage generic English curriculum (ZERO Elvar/Factory/Aquatic acceptance problems)
    trained to relational F1 convergence on a strictly held-out unseen-vocabulary & unseen-combination split.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import json
from pathlib import Path
import random
import re
import time
from typing import Any

import torch
from torch import nn
import torch.nn.functional as F

import nexus071r3_grounder as gr71r3

ROOT = Path(__file__).resolve().parent
CKPT_DIR = ROOT / "runs" / "NEXUS-071R4-RELATIONAL"
DEFAULT_CKPT = CKPT_DIR / "relational_grounder_071r4.pt"

TOKEN_ROLES = gr71r3.TOKEN_ROLES
ROLE2ID = gr71r3.ROLE2ID
SENT_ROLES = gr71r3.SENT_ROLES
SROLE2ID = gr71r3.SROLE2ID
HASH_BUCKETS = gr71r3.HASH_BUCKETS

# 11 Directed Relational Binding Types (head -> dep)
REL_TYPES: tuple[str, ...] = (
    "NONE",
    "HAS_PROPERTY",   # ENTITY -> PROPERTY
    "HAS_VALUE",      # ENTITY/PROPERTY -> VALUE
    "HAS_UNIT",       # VALUE -> UNIT
    "ARG_OF",         # ENTITY/VALUE -> PRED_*
    "QUANTIFIES",     # QUANTIFIER -> ENTITY/VALUE
    "MODIFIES_TEMP",  # TEMP_MARKER -> PRED_* / VALUE
    "NEGATES",        # NEGATION -> PRED_* / PROPERTY / ENTITY
    "COND_TO",        # COND_MARKER / antecedent head -> consequent head
    "COREF_OF",       # later mention / pronoun -> earlier canonical ENTITY
    "REPORTS_STATE",  # PRED_OBS / observer -> reported VALUE / ENTITY
)
REL2ID = {r: i for i, r in enumerate(REL_TYPES)}


@dataclass
class RelationalEdge:
    rel: str
    head_idx: int
    dep_idx: int
    head_tok: str
    dep_tok: str
    head_sent: int
    dep_sent: int
    conf: float


@dataclass
class RelationalDocumentGraph:
    sentences: list[str]
    tokens: list[str]
    sent_ids: list[int]
    token_roles: list[str]
    sent_roles: list[str]
    sent_confs: list[float]
    edges: list[RelationalEdge] = field(default_factory=list)

    def to_summary(self) -> dict[str, Any]:
        return {
            "sentences": [
                {"idx": i, "role": r, "conf": c, "text": s}
                for i, (s, r, c) in enumerate(zip(self.sentences, self.sent_roles, self.sent_confs))
            ],
            "edges": [
                {
                    "rel": e.rel,
                    "head": f"{e.head_tok}[s{e.head_sent}:{e.head_idx}]",
                    "dep": f"{e.dep_tok}[s{e.dep_sent}:{e.dep_idx}]",
                    "conf": e.conf,
                }
                for e in self.edges
            ],
        }


class BiaffineRelationHead(nn.Module):
    """Typed Biaffine scorer (`005R7` Typed Binding) over `(head, dep)` token pairs."""

    def __init__(self, d_model: int, d_rel: int = 96, num_rels: int = len(REL_TYPES)):
        super().__init__()
        self.head_proj = nn.Sequential(nn.Linear(d_model, d_rel), nn.GELU())
        self.dep_proj = nn.Sequential(nn.Linear(d_model, d_rel), nn.GELU())
        # Bilinear weight + linear head/dep bias per relation
        self.U = nn.Parameter(torch.empty(num_rels, d_rel, d_rel))
        nn.init.xavier_uniform_(self.U)
        self.W_lin = nn.Linear(d_rel * 2, num_rels)

    def forward(self, h: torch.Tensor) -> torch.Tensor:
        # h: [B, T, D] -> logits: [B, T, T, num_rels]
        u = self.head_proj(h)  # [B, T, R]
        v = self.dep_proj(h)   # [B, T, R]
        # Bilinear term: [B, T, T, num_rels]
        bi = torch.einsum("bir,krs,bjs->bijk", u, self.U, v)
        T = h.size(1)
        u_exp = u.unsqueeze(2).expand(-1, -1, T, -1)
        v_exp = v.unsqueeze(1).expand(-1, T, -1, -1)
        lin = self.W_lin(torch.cat([u_exp, v_exp], dim=-1))
        return bi + lin


class RelationalSoftFeedbackGrounder(nn.Module):
    """Multi-sentence Contextual Transformer + Biaffine Relational Binding + 005R6 Soft-Feedback Refinement."""

    def __init__(
        self,
        d_model: int = 192,
        nhead: int = 6,
        num_layers: int = 3,
        max_len: int = 256,
        max_sents: int = 24,
    ):
        super().__init__()
        self.d_model = d_model
        self.max_len = max_len
        self.max_sents = max_sents

        self.word_emb = nn.Embedding(HASH_BUCKETS, d_model, padding_idx=0)
        self.pref_emb = nn.Embedding(HASH_BUCKETS, d_model, padding_idx=0)
        self.suff_emb = nn.Embedding(HASH_BUCKETS, d_model, padding_idx=0)
        self.ortho_proj = nn.Linear(2, d_model)
        self.pos_emb = nn.Embedding(max_len, d_model)
        self.sent_emb = nn.Embedding(max_sents, d_model)

        enc_layer = nn.TransformerEncoderLayer(
            d_model=d_model, nhead=nhead, dim_feedforward=d_model * 3,
            dropout=0.1, batch_first=True, activation="gelu",
        )
        self.encoder1 = nn.TransformerEncoder(enc_layer, num_layers=num_layers)
        self.coarse_tok_head = nn.Linear(d_model, len(TOKEN_ROLES))
        self.coarse_sent_head = nn.Linear(d_model, len(SENT_ROLES))
        self.coarse_rel_head = BiaffineRelationHead(d_model, d_rel=96, num_rels=len(REL_TYPES))

        # 005R6 Soft-Feedback continuous role + relational message injection (no hard argmax!)
        self.role_fb_emb = nn.Linear(len(TOKEN_ROLES), d_model, bias=False)
        self.rel_msg_proj = nn.Linear(d_model, d_model, bias=False)
        ref_layer = nn.TransformerEncoderLayer(
            d_model=d_model, nhead=nhead, dim_feedforward=d_model * 3,
            dropout=0.1, batch_first=True, activation="gelu",
        )
        self.encoder2 = nn.TransformerEncoder(ref_layer, num_layers=2)
        self.fine_tok_head = nn.Linear(d_model, len(TOKEN_ROLES))
        self.fine_sent_head = nn.Linear(d_model, len(SENT_ROLES))
        self.fine_rel_head = BiaffineRelationHead(d_model, d_rel=96, num_rels=len(REL_TYPES))

    def _pool_sentences(
        self,
        h: torch.Tensor,
        sent_ids: torch.Tensor,
        pad_mask: torch.Tensor,
        max_s: int,
    ) -> torch.Tensor:
        # Mean-pool hidden states per sentence id `0..max_s-1` -> [B, max_s, D]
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

        # Pass 1: Contextual Encoder + Coarse Roles & Relations
        h1 = self.encoder1(x, src_key_padding_mask=pad_mask)
        c_tok = self.coarse_tok_head(h1)
        c_sent = self.coarse_sent_head(self._pool_sentences(h1, sent_ids, pad_mask, max_s))
        c_rel = self.coarse_rel_head(h1)  # [B, T, T, K]

        # 005R6 Soft-Feedback corruption during training
        tok_fb_logits = c_tok
        rel_fb_logits = c_rel
        if self.training and corrupt_prob > 0.0:
            m_tok = (torch.rand((B, T, 1), device=w_ids.device) < corrupt_prob).float()
            tok_fb_logits = tok_fb_logits + m_tok * torch.randn_like(tok_fb_logits) * 2.5
            m_rel = (torch.rand((B, T, T, 1), device=w_ids.device) < corrupt_prob).float()
            rel_fb_logits = rel_fb_logits + m_rel * torch.randn_like(rel_fb_logits) * 2.5

        soft_roles = F.softmax(tok_fb_logits, dim=-1)  # [B, T, R]
        # Aggregate non-NONE relational attention weights across pairs for continuous relational feedback
        rel_probs = F.softmax(rel_fb_logits, dim=-1)   # [B, T, T, K]
        rel_strength = 1.0 - rel_probs[..., 0]         # [B, T, T] probability of ANY relation
        rel_strength = rel_strength.masked_fill(pad_mask.unsqueeze(1), 0.0)
        rel_attn = rel_strength / rel_strength.sum(dim=-1, keepdim=True).clamp(min=1.0)
        rel_msg = torch.bmm(rel_attn, h1)              # [B, T, D]

        # Pass 2: Recurrent Soft-Feedback Refinement
        h2_in = h1 + self.role_fb_emb(soft_roles) + 0.5 * self.rel_msg_proj(rel_msg)
        h2 = self.encoder2(h2_in, src_key_padding_mask=pad_mask)
        f_tok = self.fine_tok_head(h2)
        f_sent = self.fine_sent_head(self._pool_sentences(h2, sent_ids, pad_mask, max_s))
        f_rel = self.fine_rel_head(h2)

        return {
            "c_tok": c_tok, "f_tok": f_tok,
            "c_sent": c_sent, "f_sent": f_sent,
            "c_rel": c_rel, "f_rel": f_rel,
        }


# ============================================================================
# GENERIC COMPOSITIONAL MULTI-SENTENCE RELATIONAL CURRICULUM
# (100% domain-agnostic; strictly disjoint TRAIN vs UNSEEN-DEV vocabularies;
#  ZERO Elvar / Factory / Aquatic Ecosystem acceptance sentences!)
# ============================================================================

TRAIN_VOCAB = {
    "entities": [
        "Container", "Reservoir", "Battery", "Chamber", "Vault", "Module",
        "Relay", "Silo", "Unit", "Pod", "Vessel", "Depot", "Node", "Cell",
    ],
    "names": [
        "Alpha", "Beta", "Gamma", "Delta", "North", "South", "East", "West",
        "Prime", "Apex", "Nova", "Core", "Red", "Blue", "Cyan", "Amber",
    ],
    "props": [
        "volume", "charge", "stock", "mass", "pressure", "level", "reserve", "load", "balance", "supply",
    ],
    "units": [
        "liters", "units", "crates", "kilograms", "watts", "blocks", "packs", "tokens", "meters", "bars",
    ],
    "add_verbs": ["gains", "receives", "collects", "adds", "absorbs", "acquires"],
    "sub_verbs": ["loses", "consumes", "drains", "spends", "ships", "removes", "drops"],
    "obs_agents": ["gauge", "meter", "log", "readout", "monitor", "scanner", "counter"],
    "obs_verbs": ["reports", "shows", "reads", "records", "indicates", "displays"],
    "periods": ["hour", "day", "cycle", "week", "shift", "round"],
    "consequents": [
        ("the", "O"), ("signal", "ENTITY"), ("activates", "PRED_SET"),
    ],
    "alt_consequents": [
        ("the", "O"), ("gate", "ENTITY"), ("locks", "PRED_SET"),
    ],
    "pronouns": ["It", "The unit", "That vessel"],
}

UNSEEN_DEV_VOCAB = {
    "entities": [
        "Cistern", "Canister", "Bunker", "Cartridge", "Hopper", "Tanker", "Capsule", "Locker",
    ],
    "names": [
        "Kestrel", "Vega", "Orion", "Cobalt", "Onyx", "Zenith", "Solis", "Vortex",
    ],
    "props": [
        "coolant", "payload", "flux", "capacity", "output", "inventory",
    ],
    "units": [
        "gallons", "barrels", "joules", "tons", "bundles", "litres",
    ],
    "add_verbs": ["accumulates", "intakes", "replenishes", "loads"],
    "sub_verbs": ["depletes", "expends", "discharges", "releases"],
    "obs_agents": ["dial", "tracker", "ledger", "probe"],
    "obs_verbs": ["registers", "measures", "logs", "signals"],
    "periods": ["minute", "step", "phase", "epoch"],
    "consequents": [
        ("the", "O"), ("beacon", "ENTITY"), ("triggers", "PRED_SET"),
    ],
    "alt_consequents": [
        ("the", "O"), ("latch", "ENTITY"), ("engages", "PRED_SET"),
    ],
    "pronouns": ["It", "The canister", "That unit"],
}


def _add_sent(
    doc_toks: list[str],
    doc_roles: list[str],
    doc_sids: list[int],
    sent_roles: list[str],
    tok_role_pairs: list[tuple[str, str]],
    s_role: str,
) -> int:
    """Append a sentence to the multi-sentence document and return its starting token offset."""
    s_idx = len(sent_roles)
    if doc_toks:
        doc_toks.append("[SEP]")
        doc_roles.append("O")
        doc_sids.append(s_idx)
    start = len(doc_toks)
    for tk, rl in tok_role_pairs:
        doc_toks.append(tk)
        doc_roles.append(rl)
        doc_sids.append(s_idx)
    sent_roles.append(s_role)
    return start


def _sample_relational_doc(rng: random.Random, vocab: dict[str, Any], stage: int) -> dict[str, Any]:
    """Generate a compositional multi-sentence training/validation example with exact relational edges."""
    toks: list[str] = []
    roles: list[str] = []
    sids: list[int] = []
    s_roles: list[str] = []
    edges: list[tuple[int, int, str]] = []  # (head_idx, dep_idx, rel_name)

    ent1 = rng.choice(vocab["entities"])
    name1 = rng.choice(vocab["names"])
    prop1 = rng.choice(vocab["props"])
    unit1 = rng.choice(vocab["units"])
    v_init = str(rng.choice([20, 40, 50, 60, 80, 100, 120, 150, 200, 240, 300]))
    v_delta = str(rng.choice([5, 8, 10, 12, 15, 20, 25, 30]))
    v_thr = str(rng.choice([30, 45, 60, 75, 90, 110, 140]))
    v_hor = str(rng.choice([2, 3, 4, 5, 6]))
    period = rng.choice(vocab["periods"])
    add_v = rng.choice(vocab["add_verbs"])
    sub_v = rng.choice(vocab["sub_verbs"])
    obs_a = rng.choice(vocab["obs_agents"])
    obs_v = rng.choice(vocab["obs_verbs"])

    # Sentence 1: FACT_INITIAL (variations including quantifier cardinality in stage >= 2)
    if stage >= 2 and rng.random() < 0.35:
        card = str(rng.choice([2, 3, 4, 5]))
        per_v = str(rng.choice([15, 20, 25, 30, 40, 50]))
        s0 = _add_sent(toks, roles, sids, s_roles, [
            ("There", "O"), ("are", "PRED_SET"), (card, "VALUE"), (ent1 + "s", "ENTITY"),
            (",", "O"), ("each", "QUANTIFIER"), ("holds", "PRED_SET"), (per_v, "VALUE"),
            (unit1, "UNIT"), ("of", "O"), (prop1, "PROPERTY"), (".", "O"),
        ], "FACT_INITIAL")
        e_idx = s0 + 3
        edges.extend([
            (e_idx, s0 + 2, "HAS_VALUE"),
            (s0 + 5, e_idx, "QUANTIFIES"),
            (s0 + 5, s0 + 7, "QUANTIFIES"),
            (e_idx, s0 + 7, "HAS_VALUE"),
            (s0 + 7, s0 + 8, "HAS_UNIT"),
            (e_idx, s0 + 10, "HAS_PROPERTY"),
            (e_idx, s0 + 6, "ARG_OF"),
        ])
    elif rng.random() < 0.5:
        s0 = _add_sent(toks, roles, sids, s_roles, [
            (ent1, "ENTITY"), (name1, "ENTITY"), ("starts", "PRED_SET"), ("with", "O"),
            (v_init, "VALUE"), (unit1, "UNIT"), ("of", "O"), (prop1, "PROPERTY"), (".", "O"),
        ], "FACT_INITIAL")
        e_idx = s0 + 1
        edges.extend([
            (e_idx, s0 + 4, "HAS_VALUE"),
            (s0 + 4, s0 + 5, "HAS_UNIT"),
            (e_idx, s0 + 7, "HAS_PROPERTY"),
            (e_idx, s0 + 2, "ARG_OF"),
            (s0 + 4, s0 + 2, "ARG_OF"),
        ])
    else:
        s0 = _add_sent(toks, roles, sids, s_roles, [
            ("The", "O"), (prop1, "PROPERTY"), ("of", "O"), (ent1, "ENTITY"), (name1, "ENTITY"),
            ("is", "PRED_SET"), (v_init, "VALUE"), (unit1, "UNIT"), (".", "O"),
        ], "FACT_INITIAL")
        e_idx = s0 + 4
        edges.extend([
            (e_idx, s0 + 1, "HAS_PROPERTY"),
            (s0 + 1, s0 + 6, "HAS_VALUE"),
            (e_idx, s0 + 6, "HAS_VALUE"),
            (s0 + 6, s0 + 7, "HAS_UNIT"),
            (e_idx, s0 + 5, "ARG_OF"),
        ])

    # Stage 1 stops at 1-2 simple sentences
    if stage == 1:
        if rng.random() < 0.5:
            is_add = rng.random() < 0.5
            verb, p_role = (add_v, "PRED_ADD") if is_add else (sub_v, "PRED_SUB")
            s1 = _add_sent(toks, roles, sids, s_roles, [
                (name1, "ENTITY"), (verb, p_role), (v_delta, "VALUE"), (unit1, "UNIT"), (".", "O"),
            ], "TRANSITION_EVENT")
            edges.extend([
                (s1 + 0, e_idx, "COREF_OF"),
                (s1 + 0, s1 + 1, "ARG_OF"),
                (s1 + 2, s1 + 1, "ARG_OF"),
                (s1 + 2, s1 + 3, "HAS_UNIT"),
            ])
        return {"toks": toks, "roles": roles, "sids": sids, "s_roles": s_roles, "edges": edges}

    # Stage >= 2: Multi-relationship sentence with temporal scope / negation / second entity
    is_add = rng.random() < 0.45
    verb, p_role = (add_v, "PRED_ADD") if is_add else (sub_v, "PRED_SUB")
    neg_branch = rng.random() < 0.25
    if neg_branch:
        s1 = _add_sent(toks, roles, sids, s_roles, [
            ("Each", "TEMP_MARKER"), (period, "TEMP_MARKER"), (",", "O"), ("It", "ENTITY"),
            ("does", "O"), ("not", "NEGATION"), (verb[:-1] if verb.endswith("s") else verb, p_role),
            (v_delta, "VALUE"), (unit1, "UNIT"), (".", "O"),
        ], "TRANSITION_EVENT")
        edges.extend([
            (s1 + 3, e_idx, "COREF_OF"),
            (s1 + 1, s1 + 6, "MODIFIES_TEMP"),
            (s1 + 5, s1 + 6, "NEGATES"),
            (s1 + 3, s1 + 6, "ARG_OF"),
            (s1 + 7, s1 + 6, "ARG_OF"),
            (s1 + 7, s1 + 8, "HAS_UNIT"),
        ])
    else:
        pron = rng.choice(["It", name1])
        s1 = _add_sent(toks, roles, sids, s_roles, [
            ("Every", "TEMP_MARKER"), (period, "TEMP_MARKER"), (pron, "ENTITY"),
            (verb, p_role), (v_delta, "VALUE"), (unit1, "UNIT"), ("of", "O"), (prop1, "PROPERTY"), (".", "O"),
        ], "TRANSITION_EVENT")
        edges.extend([
            (s1 + 2, e_idx, "COREF_OF"),
            (s1 + 1, s1 + 3, "MODIFIES_TEMP"),
            (s1 + 2, s1 + 3, "ARG_OF"),
            (s1 + 4, s1 + 3, "ARG_OF"),
            (s1 + 4, s1 + 5, "HAS_UNIT"),
            (s1 + 2, s1 + 7, "HAS_PROPERTY"),
        ])

    # Stage >= 3: Conditional rule (`COND_TO`) + Cross-sentence coreference
    if stage >= 3:
        if rng.random() < 0.6:
            cmp_w = rng.choice(["below", "above", "under", "exceeds"])
            c_seq = vocab["consequents"] if rng.random() < 0.5 else vocab["alt_consequents"]
            s2 = _add_sent(toks, roles, sids, s_roles, [
                ("If", "COND_MARKER"), (prop1, "PROPERTY"), ("drops" if cmp_w in ("below", "under") else "goes", "PRED_OBS"),
                (cmp_w, "O"), (v_thr, "VALUE"), (unit1, "UNIT"), (",", "O"),
                c_seq[0], c_seq[1], c_seq[2], (".", "O"),
            ], "CONDITIONAL_RULE")
            edges.extend([
                (s2 + 1, s2 + 4, "HAS_VALUE"),
                (s2 + 4, s2 + 5, "HAS_UNIT"),
                (s2 + 0, s2 + 9, "COND_TO"),
                (s2 + 2, s2 + 9, "COND_TO"),
                (s2 + 8, s2 + 9, "ARG_OF"),
            ])
        else:
            # Universal propositional rule for Modus Tollens learning
            c_seq = vocab["consequents"]
            s2 = _add_sent(toks, roles, sids, s_roles, [
                ("Whenever", "COND_MARKER"), (ent1, "ENTITY"), (name1, "ENTITY"), ("is", "PRED_SET"),
                ("active", "PROPERTY"), (",", "O"), c_seq[0], c_seq[1], c_seq[2], (".", "O"),
            ], "CONDITIONAL_RULE")
            edges.extend([
                (s2 + 2, e_idx, "COREF_OF"),
                (s2 + 2, s2 + 4, "HAS_PROPERTY"),
                (s2 + 0, s2 + 8, "COND_TO"),
                (s2 + 3, s2 + 8, "COND_TO"),
                (s2 + 7, s2 + 8, "ARG_OF"),
            ])

    # Stage == 4: Contradictory or independent OBSERVATION_REPORT + OBJECTIVE_REQUEST with horizon
    if stage >= 4:
        if rng.random() < 0.5:
            v_obs = str(rng.choice([10, 35, 65, 95, 130, 180]))
            s3 = _add_sent(toks, roles, sids, s_roles, [
                ("However", "O"), (",", "O"), ("the", "O"), (obs_a, "ENTITY"),
                (obs_v, "PRED_OBS"), (v_obs, "VALUE"), (unit1, "UNIT"), ("for", "O"), (name1, "ENTITY"), (".", "O"),
            ], "OBSERVATION_REPORT")
            edges.extend([
                (s3 + 3, s3 + 4, "ARG_OF"),
                (s3 + 4, s3 + 5, "REPORTS_STATE"),
                (s3 + 5, s3 + 6, "HAS_UNIT"),
                (s3 + 8, e_idx, "COREF_OF"),
                (s3 + 8, s3 + 5, "HAS_VALUE"),
            ])
        else:
            c_seq = vocab["consequents"]
            s3 = _add_sent(toks, roles, sids, s_roles, [
                ("The", "O"), (c_seq[1][0], "ENTITY"), ("does", "O"), ("not", "NEGATION"),
                (c_seq[2][0][:-1] if c_seq[2][0].endswith("s") else c_seq[2][0], "PRED_OBS"), (".", "O"),
            ], "OBSERVATION_REPORT")
            edges.extend([
                (s3 + 3, s3 + 4, "NEGATES"),
                (s3 + 1, s3 + 4, "ARG_OF"),
            ])

        s4 = _add_sent(toks, roles, sids, s_roles, [
            ("How", "OBJ_VERB"), ("many", "QUANTIFIER"), (unit1, "UNIT"), ("remain", "OBJ_VERB"),
            ("after", "TEMP_MARKER"), (v_hor, "VALUE"), (period + "s", "TEMP_MARKER"), ("?", "O"),
        ], "OBJECTIVE_REQUEST")
        edges.extend([
            (s4 + 1, s4 + 2, "QUANTIFIES"),
            (s4 + 4, s4 + 5, "MODIFIES_TEMP"),
            (s4 + 6, s4 + 5, "MODIFIES_TEMP"),
        ])

    return {"toks": toks, "roles": roles, "sids": sids, "s_roles": s_roles, "edges": edges}


def _collate_docs(batch: list[dict[str, Any]], max_len: int, device: torch.device) -> dict[str, Any]:
    B = len(batch)
    T = min(max_len, max(len(x["toks"]) for x in batch))
    max_s = max(len(x["s_roles"]) for x in batch)

    w = torch.zeros((B, T), dtype=torch.long, device=device)
    p = torch.zeros((B, T), dtype=torch.long, device=device)
    s = torch.zeros((B, T), dtype=torch.long, device=device)
    ortho = torch.zeros((B, T, 2), dtype=torch.float32, device=device)
    sids = torch.zeros((B, T), dtype=torch.long, device=device)
    pm = torch.ones((B, T), dtype=torch.bool, device=device)

    y_tok = torch.full((B, T), -100, dtype=torch.long, device=device)
    y_sent = torch.full((B, max_s), -100, dtype=torch.long, device=device)
    y_rel = torch.full((B, T, T), -100, dtype=torch.long, device=device)

    for bi, ex in enumerate(batch):
        n = min(T, len(ex["toks"]))
        pm[bi, :n] = False
        y_rel[bi, :n, :n] = 0  # Default NONE for valid token pairs
        for ti in range(n):
            hw, hp, hs, is_num, is_cap = gr71r3.token_features(ex["toks"][ti])
            w[bi, ti], p[bi, ti], s[bi, ti] = hw, hp, hs
            ortho[bi, ti, 0], ortho[bi, ti, 1] = float(is_num), float(is_cap)
            sids[bi, ti] = ex["sids"][ti]
            y_tok[bi, ti] = ROLE2ID[ex["roles"][ti]]
        for si, sr in enumerate(ex["s_roles"]):
            y_sent[bi, si] = SROLE2ID[sr]
        for hi, di, rname in ex["edges"]:
            if hi < n and di < n:
                y_rel[bi, hi, di] = REL2ID[rname]

    return {
        "w": w, "p": p, "s": s, "ortho": ortho, "sids": sids, "pm": pm,
        "max_s": max_s, "y_tok": y_tok, "y_sent": y_sent, "y_rel": y_rel,
    }


@torch.no_grad()
def evaluate_relational_split(
    model: RelationalSoftFeedbackGrounder,
    docs: list[dict[str, Any]],
    device: torch.device,
    batch_size: int = 16,
) -> dict[str, float]:
    model.eval()
    tok_ok = tok_tot = 0
    sent_ok = sent_tot = 0
    rel_tp = rel_fp = rel_fn = 0
    coref_tp = coref_fp = coref_fn = 0
    coref_id = REL2ID["COREF_OF"]

    for i in range(0, len(docs), batch_size):
        b = _collate_docs(docs[i:i + batch_size], model.max_len, device)
        out = model(b["w"], b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"], corrupt_prob=0.0)

        pt = out["f_tok"].argmax(-1)
        mt = b["y_tok"] != -100
        tok_ok += int((pt[mt] == b["y_tok"][mt]).sum().item())
        tok_tot += int(mt.sum().item())

        ps = out["f_sent"].argmax(-1)
        ms = b["y_sent"] != -100
        sent_ok += int((ps[ms] == b["y_sent"][ms]).sum().item())
        sent_tot += int(ms.sum().item())

        pr = out["f_rel"].argmax(-1)
        mr = b["y_rel"] != -100
        gold_r = b["y_rel"][mr]
        pred_r = pr[mr]
        rel_tp += int(((pred_r == gold_r) & (gold_r > 0)).sum().item())
        rel_fp += int(((pred_r > 0) & (pred_r != gold_r)).sum().item())
        rel_fn += int(((gold_r > 0) & (pred_r != gold_r)).sum().item())

        coref_tp += int(((pred_r == coref_id) & (gold_r == coref_id)).sum().item())
        coref_fp += int(((pred_r == coref_id) & (gold_r != coref_id)).sum().item())
        coref_fn += int(((pred_r != coref_id) & (gold_r == coref_id)).sum().item())

    def _f1(tp: int, fp: int, fn: int) -> float:
        denom = 2 * tp + fp + fn
        return round((2.0 * tp / denom) if denom > 0 else 0.0, 4)

    return {
        "unseen_tok_acc": round(tok_ok / max(1, tok_tot), 4),
        "unseen_sent_acc": round(sent_ok / max(1, sent_tot), 4),
        "unseen_rel_f1": _f1(rel_tp, rel_fp, rel_fn),
        "unseen_coref_f1": _f1(coref_tp, coref_fp, coref_fn),
    }


def train_relational_grounder(
    ckpt_path: Path = DEFAULT_CKPT,
    device_str: str = "cuda",
    max_steps: int = 2400,
    batch_size: int = 16,
    eval_every: int = 200,
    target_rel_f1: float = 0.94,
    patience: int = 3,
    seed: int = 71401,
) -> dict[str, Any]:
    """Progressive 4-stage curriculum training to relational F1 convergence on GTX 1060 6 GB."""
    t0 = time.perf_counter()
    rng = random.Random(seed)
    torch.manual_seed(seed)
    device = torch.device(device_str if (device_str == "cpu" or torch.cuda.is_available()) else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    # Build strictly disjoint unseen-vocab & unseen-combination held-out dev split (stages 1..4)
    dev_docs = [_sample_relational_doc(rng, UNSEEN_DEV_VOCAB, stage=(i % 4) + 1) for i in range(160)]

    model = RelationalSoftFeedbackGrounder().to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=1.8e-3, weight_decay=1e-2)
    # Upweight non-NONE relations (sparse matrix) so relational edges learn sharply!
    rel_weights = torch.ones(len(REL_TYPES), device=device)
    rel_weights[0] = 0.08
    rel_weights[1:] = 3.5

    best_f1 = -1.0
    best_metrics: dict[str, float] = {}
    hits_above_target = 0
    history: list[dict[str, Any]] = []
    ckpt_path.parent.mkdir(parents=True, exist_ok=True)

    for step in range(1, max_steps + 1):
        # Progressive curriculum stage schedule (1 -> 2 -> 3 -> 4 + replay of earlier stages)
        frac = step / max(1, max_steps)
        if frac < 0.15:
            stage = 1
        elif frac < 0.35:
            stage = rng.choice([1, 2, 2])
        elif frac < 0.60:
            stage = rng.choice([1, 2, 3, 3])
        else:
            stage = rng.choice([1, 2, 3, 4, 4, 4])

        model.train()
        batch_docs = [_sample_relational_doc(rng, TRAIN_VOCAB, stage=stage) for _ in range(batch_size)]
        b = _collate_docs(batch_docs, model.max_len, device)
        out = model(b["w"], b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"], corrupt_prob=0.25)

        l_tok = (
            F.cross_entropy(out["c_tok"].reshape(-1, len(TOKEN_ROLES)), b["y_tok"].reshape(-1), ignore_index=-100)
            + F.cross_entropy(out["f_tok"].reshape(-1, len(TOKEN_ROLES)), b["y_tok"].reshape(-1), ignore_index=-100)
        )
        l_sent = (
            F.cross_entropy(out["c_sent"].reshape(-1, len(SENT_ROLES)), b["y_sent"].reshape(-1), ignore_index=-100)
            + F.cross_entropy(out["f_sent"].reshape(-1, len(SENT_ROLES)), b["y_sent"].reshape(-1), ignore_index=-100)
        )
        l_rel = (
            F.cross_entropy(out["c_rel"].reshape(-1, len(REL_TYPES)), b["y_rel"].reshape(-1), weight=rel_weights, ignore_index=-100)
            + F.cross_entropy(out["f_rel"].reshape(-1, len(REL_TYPES)), b["y_rel"].reshape(-1), weight=rel_weights, ignore_index=-100)
        )
        loss = l_tok + 0.8 * l_sent + 1.5 * l_rel

        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()

        if step % eval_every == 0 or step == max_steps:
            metrics = evaluate_relational_split(model, dev_docs, device)
            entry = {"step": step, "stage": stage, "loss": round(float(loss.item()), 4), **metrics}
            history.append(entry)
            print(
                f"[NEXUS-071R4 step {step}/{max_steps} | stage={stage}] "
                f"loss={entry['loss']:.4f} | rel_F1={metrics['unseen_rel_f1']:.4f} | "
                f"coref_F1={metrics['unseen_coref_f1']:.4f} | tok={metrics['unseen_tok_acc']:.4f} | sent={metrics['unseen_sent_acc']:.4f}",
                flush=True,
            )
            if metrics["unseen_rel_f1"] > best_f1:
                best_f1 = metrics["unseen_rel_f1"]
                best_metrics = dict(metrics)
                torch.save({
                    "state_dict": model.state_dict(),
                    "token_roles": TOKEN_ROLES,
                    "sent_roles": SENT_ROLES,
                    "rel_types": REL_TYPES,
                    "best_step": step,
                    "metrics": best_metrics,
                }, ckpt_path)
            if metrics["unseen_rel_f1"] >= target_rel_f1 and step >= int(max_steps * 0.45):
                hits_above_target += 1
                if hits_above_target >= patience:
                    print(f"[NEXUS-071R4] Converged early at step {step} (unseen_rel_f1={metrics['unseen_rel_f1']:.4f}).", flush=True)
                    break

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
    summary = {
        "version": "NEXUS-071R4",
        "ckpt": str(ckpt_path),
        "device": str(device),
        "best_metrics": best_metrics,
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "history": history,
    }
    (ckpt_path.parent / "train_summary_071r4.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


class NeuralRelationalGroundingInterface:
    """Inference wrapper exposing the learned multi-sentence relational graph to TRIL's cognitive engine."""

    def __init__(self, ckpt_path: Path = DEFAULT_CKPT, device: str = "cuda", rel_threshold: float = 0.45):
        self.device = torch.device(device if (device == "cpu" or torch.cuda.is_available()) else "cpu")
        self.rel_threshold = rel_threshold
        self.ckpt_path = ckpt_path
        if not ckpt_path.exists():
            raise FileNotFoundError(
                f"NEXUS-071R4 relational checkpoint not found at `{ckpt_path}`. "
                "Run training first: `.\\.venv-neural\\Scripts\\python.exe nexus071r4_relational_grounder.py --device cuda`"
            )
        ckpt = torch.load(ckpt_path, map_location=self.device, weights_only=False)
        self.model = RelationalSoftFeedbackGrounder().to(self.device)
        self.model.load_state_dict(ckpt["state_dict"])
        self.model.eval()
        self.metrics = ckpt.get("metrics", {})

    @torch.no_grad()
    def ground_document(self, sentences: list[str]) -> RelationalDocumentGraph:
        if not sentences:
            return RelationalDocumentGraph([], [], [], [], [], [], [])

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
            return RelationalDocumentGraph(sentences, [], [], [], [], [], [])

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

        r_probs = F.softmax(out["f_rel"][0], dim=-1)  # [T, T, K]
        r_vals, r_ids = r_probs.max(dim=-1)           # [T, T]
        edges: list[RelationalEdge] = []
        for hi in range(T):
            if toks[hi] == "[SEP]":
                continue
            for di in range(T):
                if hi == di or toks[di] == "[SEP]":
                    continue
                rid = int(r_ids[hi, di].item())
                conf = float(r_vals[hi, di].item())
                if rid > 0 and conf >= self.rel_threshold:
                    edges.append(RelationalEdge(
                        rel=REL_TYPES[rid],
                        head_idx=hi,
                        dep_idx=di,
                        head_tok=toks[hi],
                        dep_tok=toks[di],
                        head_sent=sids[hi],
                        dep_sent=sids[di],
                        conf=round(conf, 3),
                    ))

        return RelationalDocumentGraph(
            sentences=sentences[:max_s],
            tokens=toks,
            sent_ids=sids,
            token_roles=tok_roles,
            sent_roles=s_roles,
            sent_confs=s_confs,
            edges=edges,
        )


def main() -> int:
    ap = argparse.ArgumentParser(description="Train NEXUS-071R4 Neural Relational Language Grounder")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--max-steps", type=int, default=2400)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--eval-every", type=int, default=200)
    ap.add_argument("--target-rel-f1", type=float, default=0.94)
    ap.add_argument("--seed", type=int, default=71401)
    args = ap.parse_args()
    rep = train_relational_grounder(
        device_str=args.device,
        max_steps=args.max_steps,
        batch_size=args.batch_size,
        eval_every=args.eval_every,
        target_rel_f1=args.target_rel_f1,
        seed=args.seed,
    )
    print(json.dumps({k: v for k, v in rep.items() if k != "history"}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
