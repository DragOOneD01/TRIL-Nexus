"""NEXUS-071R5A: Elementary Competence #1 — Entity-Identity Conservation & Transfer Binding.

Focused 1-bit TRIL architecture (`nexus/growth/model.py` `GrowingLinear rank=64` + `005R6` Recurrent
Soft Feedback + `005R7` Typed Biaffine Binding) learning ONE foundational semantic competence cleanly
before composing higher-level conditions/temporality/contradictions:
  - Given 2..4 entities with initial item quantities and 1..3 transfer events (with pronouns,
    coreference, active/passive/reversed voice, and unseen entities/items/verbs), learn:
      1. `INIT_QTY`   : entity -> initial quantity
      2. `ITEM_OF`    : quantity -> item noun
      3. `COREF_OF`   : pronoun / later mention -> canonical entity
      4. `SOURCE_OF`  : transfer predicate -> donor (loses quantity)
      5. `TARGET_OF`  : transfer predicate -> recipient (gains quantity)
      6. `AMOUNT_OF`  : transfer predicate -> transferred quantity
  - Executes transfers via `nexus065_skill_acquisition`'s inert safe math AST and verifies the
    native Conservation Invariant (`sum_before == sum_after`, `donor != recipient`, `after >= 0`),
    with soft-probability top-2 recovery if a coreference binding violates `donor != recipient`!
  - Evaluates actual **end-to-end final-state exact match + conservation** on strictly disjoint
    unseen `dev`, `exam`, and `transfer` splits, then packs 1-bit (`model.consolidate()`) -> `selected.pt`.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass, field
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import time
from typing import Any

import torch
from torch import nn
import torch.nn.functional as F

from nexus.growth.model import GrowingLinear
import nexus065_skill_acquisition as acq65
import nexus071r3_grounder as gr71r3
import nexus071r4r3_growth_grounder as g3

ROOT = Path(__file__).resolve().parent
DEFAULT_RUN_DIR = ROOT / "runs" / "NEXUS-071R5-CONSERVATION"
DEFAULT_CKPT = DEFAULT_RUN_DIR / "selected.pt"

HASH_BUCKETS = gr71r3.HASH_BUCKETS

# Strict, minimal 8 token roles
TOK_ROLES_R5: tuple[str, ...] = (
    "O",
    "ENTITY",
    "PRONOUN",
    "QTY",
    "ITEM",
    "PRED_INIT",
    "PRED_GIVE",
    "PRED_RECV",
)
TROLE2ID = {r: i for i, r in enumerate(TOK_ROLES_R5)}

# Strict, minimal 7 directed relations (head -> dep)
REL_TYPES_R5: tuple[str, ...] = (
    "NONE",
    "INIT_QTY",   # ENTITY -> QTY
    "ITEM_OF",    # QTY -> ITEM
    "COREF_OF",   # PRONOUN / later ENTITY -> canonical earlier ENTITY
    "SOURCE_OF",  # PRED_GIVE / PRED_RECV -> donor (loses amount)
    "TARGET_OF",  # PRED_GIVE / PRED_RECV -> recipient (gains amount)
    "AMOUNT_OF",  # PRED_GIVE / PRED_RECV -> transferred QTY
)
REL2ID = {r: i for i, r in enumerate(REL_TYPES_R5)}

FEM_PRONOUNS = frozenset({"she", "her"})
MASC_PRONOUNS = frozenset({"he", "him"})
NEUT_PRONOUNS = frozenset({"it", "they", "them"})


def _safe_math(expr: str, bindings: dict[str, float]) -> float:
    tree, _, err = acq65.parse_safe_math_ast(expr)
    if tree is None:
        raise ValueError(err or expr)
    return float(acq65.eval_safe_math_ast(tree, bindings))


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass
class ConservationEdge:
    rel: str
    head_idx: int
    dep_idx: int
    head_tok: str
    dep_tok: str
    conf: float


@dataclass
class ConservationGraph:
    tokens: list[str]
    sent_ids: list[int]
    token_roles: list[str]
    edges: list[ConservationEdge]
    # Soft coref probabilities for 008-style error recovery if top-1 violates `donor != recipient`
    coref_probs: dict[int, list[tuple[int, float]]] = field(default_factory=dict)


class BiaffineHeadR5(nn.Module):
    def __init__(self, width: int, d_rel: int = 96, num_rels: int = len(REL_TYPES_R5)):
        super().__init__()
        self.head_proj = nn.Sequential(nn.Linear(width, d_rel), nn.GELU())
        self.dep_proj = nn.Sequential(nn.Linear(width, d_rel), nn.GELU())
        self.U = nn.Parameter(torch.empty(num_rels, d_rel, d_rel))
        nn.init.xavier_uniform_(self.U)
        self.W_lin = nn.Linear(d_rel * 2, num_rels)

    def forward(self, h: torch.Tensor) -> torch.Tensor:
        u = self.head_proj(h)
        v = self.dep_proj(h)
        bi = torch.einsum("bir,krs,bjs->bijk", u, self.U, v)
        T = h.size(1)
        lin = self.W_lin(torch.cat([u.unsqueeze(2).expand(-1, -1, T, -1), v.unsqueeze(1).expand(-1, T, -1, -1)], dim=-1))
        return bi + lin


class NativeConservationGrounderR5(nn.Module):
    """Native 1-Bit TRIL `GrowingLinear` Backbone + `005R6` Soft Feedback + `005R7` Biaffine Conservation Binding."""

    def __init__(
        self,
        width: int = 192,
        heads: int = 6,
        layers1: int = 3,
        layers2: int = 2,
        ff_mult: int = 3,
        rank: int = 64,
        max_len: int = 160,
        max_sents: int = 16,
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

        self.word_emb = nn.Embedding(HASH_BUCKETS, width, padding_idx=0)
        self.pref_emb = nn.Embedding(HASH_BUCKETS, width, padding_idx=0)
        self.suff_emb = nn.Embedding(HASH_BUCKETS, width, padding_idx=0)
        self.ortho_proj = nn.Linear(4, width)  # [is_num, is_cap, ends_fem_vowel, is_pronoun]
        self.pos_emb = nn.Embedding(max_len, width)
        self.sent_emb = nn.Embedding(max_sents, width)

        self.blocks1 = nn.ModuleList([
            g3.BidirectionalGrowthBlockR3(width, heads, ff_mult, rank, frozen, active) for _ in range(layers1)
        ])
        self.norm1 = nn.LayerNorm(width)
        self.coarse_tok = nn.Linear(width, len(TOK_ROLES_R5))
        self.coarse_rel = BiaffineHeadR5(width, 96, len(REL_TYPES_R5))

        # 005R6 Continuous Soft-Feedback (no hard argmax!)
        self.role_fb = nn.Linear(len(TOK_ROLES_R5), width, bias=False)
        self.rel_fb = nn.Linear(width, width, bias=False)

        self.blocks2 = nn.ModuleList([
            g3.BidirectionalGrowthBlockR3(width, heads, ff_mult, rank, frozen, active) for _ in range(layers2)
        ])
        self.norm2 = nn.LayerNorm(width)
        self.fine_tok = nn.Linear(width, len(TOK_ROLES_R5))
        self.fine_rel = BiaffineHeadR5(width, 96, len(REL_TYPES_R5))

    def growing_linears(self) -> list[GrowingLinear]:
        return [m for m in self.modules() if isinstance(m, GrowingLinear)]

    def consolidate(self) -> None:
        if not self.active:
            raise RuntimeError("Already consolidated")
        for m in self.growing_linears():
            m.consolidate()
        self.frozen_count += 1
        self.active = False

    def topology(self) -> dict[str, Any]:
        packed = sum(c.left.numel() + c.right.numel() for m in self.growing_linears() for c in m.frozen)
        trainable = sum(p.numel() for p in self.parameters() if p.requires_grad)
        return {
            "frozen_branches": self.frozen_count,
            "active_plastic": self.active,
            "packed_1bit_bytes": packed,
            "trainable_params": trainable,
        }

    def forward(
        self,
        w_ids: torch.Tensor,
        p_ids: torch.Tensor,
        s_ids: torch.Tensor,
        ortho: torch.Tensor,
        sent_ids: torch.Tensor,
        pad_mask: torch.Tensor,
        corrupt_prob: float = 0.0,
    ) -> dict[str, torch.Tensor]:
        B, T = w_ids.shape
        pos = torch.arange(T, device=w_ids.device).unsqueeze(0).expand(B, T)
        x = (
            self.word_emb(w_ids)
            + 0.5 * self.pref_emb(p_ids)
            + 0.5 * self.suff_emb(s_ids)
            + self.ortho_proj(ortho)
            + self.pos_emb(pos)
            + self.sent_emb(sent_ids.clamp(0, self.max_sents - 1))
        )

        h1 = x
        for blk in self.blocks1:
            h1 = blk(h1, pad_mask)
        h1 = self.norm1(h1)

        c_tok = self.coarse_tok(h1)
        c_rel = self.coarse_rel(h1)

        tok_fb = c_tok
        rel_fb = c_rel
        if self.training and corrupt_prob > 0.0:
            m_t = (torch.rand((B, T, 1), device=w_ids.device) < corrupt_prob).float()
            tok_fb = tok_fb + m_t * torch.randn_like(tok_fb) * 2.5
            m_r = (torch.rand((B, T, T, 1), device=w_ids.device) < corrupt_prob).float()
            rel_fb = rel_fb + m_r * torch.randn_like(rel_fb) * 2.5

        soft_roles = F.softmax(tok_fb, dim=-1)
        rel_probs = F.softmax(rel_fb, dim=-1)
        rel_strength = (1.0 - rel_probs[..., 0]).masked_fill(pad_mask.unsqueeze(1), 0.0)
        rel_attn = rel_strength / rel_strength.sum(dim=-1, keepdim=True).clamp(min=1.0)
        rel_msg = torch.bmm(rel_attn, h1)

        h2 = h1 + self.role_fb(soft_roles) + 0.5 * self.rel_fb(rel_msg)
        for blk in self.blocks2:
            h2 = blk(h2, pad_mask)
        h2 = self.norm2(h2)

        return {
            "c_tok": c_tok, "f_tok": self.fine_tok(h2),
            "c_rel": c_rel, "f_rel": self.fine_rel(h2),
        }


def token_features_r5(tok: str) -> tuple[int, int, int, float, float, float, float]:
    hw, hp, hs, is_num, is_cap = gr71r3.token_features(tok)
    low = tok.lower()
    ends_fem = 1.0 if (is_cap and len(low) >= 3 and low[-1] in ("a", "e", "y")) else 0.0
    is_pron = 1.0 if low in (FEM_PRONOUNS | MASC_PRONOUNS | NEUT_PRONOUNS) else 0.0
    return hw, hp, hs, float(is_num), float(is_cap), ends_fem, is_pron


# ============================================================================
# STRICTLY DISJOINT TRAIN / DEV / EXAM / TRANSFER VOCABULARIES
# ============================================================================

SPLIT_VOCABS_R5: dict[str, dict[str, Any]] = {
    "train": {
        "fem": ["Alice", "Clara", "Nora", "Maya", "Sofia", "Hanna", "Julia", "Paula"],
        "masc": ["Bob", "David", "Tom", "Lucas", "Mark", "Victor", "Oscar", "Kevin"],
        "neut": ["Alpha", "Beta", "North", "South", "Depot", "Vault", "Unit", "Pod"],
        "items": ["books", "coins", "apples", "cards", "marbles", "pencils", "tokens", "gems"],
        "init_v": ["owns", "has", "holds", "keeps", "possesses"],
        "give_v": ["gives", "hands", "sends", "passes", "transfers"],
        "recv_v": ["receives", "gets", "takes", "collects", "obtains"],
    },
    "dev": {
        "fem": ["Elena", "Diana", "Vera", "Lina"],
        "masc": ["Doran", "Felix", "Simon", "Anton"],
        "neut": ["Kestrel", "Orion", "Harbor", "Bunker"],
        "items": ["crates", "bottles", "tickets", "plates"],
        "init_v": ["owns", "has", "holds"],
        "give_v": ["gives", "delivers", "sends", "transfers"],
        "recv_v": ["receives", "accepts", "takes"],
    },
    "exam": {
        "fem": ["Mira", "Sonia", "Tessa", "Kira"],
        "masc": ["Bruno", "Caleb", "Gavin", "Milan"],
        "neut": ["Vega", "Helios", "Sector", "Basin"],
        "items": ["crystals", "batteries", "scrolls", "lanterns"],
        "init_v": ["owns", "holds", "keeps"],
        "give_v": ["gives", "lends", "passes", "transfers"],
        "recv_v": ["receives", "borrows", "collects"],
    },
    "transfer": {
        "fem": ["Anya", "Freya", "Nadia", "Petra"],
        "masc": ["Rowan", "Tarik", "Boris", "Darius"],
        "neut": ["Zephyr", "Cobalt", "Citadel", "Station"],
        "items": ["modules", "barrels", "pearls", "keys"],
        "init_v": ["owns", "has", "possesses"],
        "give_v": ["gives", "ships", "hands", "delivers"],
        "recv_v": ["receives", "gets", "obtains"],
    },
}


def _append_sent_r5(
    toks: list[str],
    roles: list[str],
    sids: list[int],
    s_idx: int,
    pairs: list[tuple[str, str]],
) -> int:
    if toks:
        toks.append("[SEP]")
        roles.append("O")
        sids.append(s_idx)
    off = len(toks)
    for tk, rl in pairs:
        toks.append(tk)
        roles.append(rl)
        sids.append(s_idx)
    return off


def sample_conservation_example(rng: random.Random, vocab: dict[str, Any], max_transfers: int = 2) -> dict[str, Any]:
    """Generate a transfer/conservation example with exact gold relational graph & gold final state."""
    toks: list[str] = []
    roles: list[str] = []
    sids: list[int] = []
    edges: list[tuple[int, int, str]] = []

    item = rng.choice(vocab["items"])
    init_v = rng.choice(vocab["init_v"])
    n_actors = rng.choice([2, 2, 2, 3])

    # Choose actors with clear gender/neutral tags for natural pronoun coreference
    mode = rng.choice(["fm", "mf", "neut"])
    actors: list[dict[str, Any]] = []
    if mode == "fm":
        f_name = rng.choice(vocab["fem"])
        m_name = rng.choice(vocab["masc"])
        actors.append({"name": f_name, "sub": "She", "obj": "her", "qty": rng.randint(8, 30)})
        actors.append({"name": m_name, "sub": "He", "obj": "him", "qty": rng.randint(8, 30)})
        if n_actors == 3:
            n_name = rng.choice(vocab["neut"])
            actors.append({"name": n_name, "sub": "It", "obj": "it", "qty": rng.randint(8, 30)})
    elif mode == "mf":
        m_name = rng.choice(vocab["masc"])
        f_name = rng.choice(vocab["fem"])
        actors.append({"name": m_name, "sub": "He", "obj": "him", "qty": rng.randint(8, 30)})
        actors.append({"name": f_name, "sub": "She", "obj": "her", "qty": rng.randint(8, 30)})
        if n_actors == 3:
            n_name = rng.choice(vocab["neut"])
            actors.append({"name": n_name, "sub": "It", "obj": "it", "qty": rng.randint(8, 30)})
    else:
        ns = rng.sample(vocab["neut"], n_actors)
        for nm in ns:
            actors.append({"name": nm, "sub": nm, "obj": nm, "qty": rng.randint(10, 40)})

    # Initial state sentences
    s_idx = 0
    for act in actors:
        off = _append_sent_r5(toks, roles, sids, s_idx, [
            (act["name"], "ENTITY"), (init_v, "PRED_INIT"), (str(act["qty"]), "QTY"), (item, "ITEM"), (".", "O"),
        ])
        act["idx"] = off + 0
        edges.extend([
            (off + 0, off + 2, "INIT_QTY"),
            (off + 2, off + 3, "ITEM_OF"),
        ])
        s_idx += 1

    gold_state = {a["name"]: float(a["qty"]) for a in actors}
    n_tr = rng.randint(1, max_transfers)

    for _ in range(n_tr):
        donor, recip = rng.sample(actors, 2)
        cur_d = int(gold_state[donor["name"]])
        if cur_d < 2:
            continue
        amt = rng.randint(1, min(cur_d - 1, 10))
        gold_state[donor["name"]] -= amt
        gold_state[recip["name"]] += amt

        use_pron = (mode in ("fm", "mf")) and (donor["sub"] != recip["sub"]) and (rng.random() < 0.7)
        d_sub = donor["sub"] if use_pron else donor["name"]
        d_obj = donor["obj"] if use_pron else donor["name"]
        r_sub = recip["sub"] if use_pron else recip["name"]
        r_obj = recip["obj"] if use_pron else recip["name"]
        d_role = "PRONOUN" if use_pron else "ENTITY"
        r_role = "PRONOUN" if use_pron else "ENTITY"

        give_v = rng.choice(vocab["give_v"])
        recv_v = rng.choice(vocab["recv_v"])
        form = rng.randrange(5)

        if form == 0:
            # "She gives him 3 books."
            off = _append_sent_r5(toks, roles, sids, s_idx, [
                (d_sub, d_role), (give_v, "PRED_GIVE"), (r_obj, r_role), (str(amt), "QTY"), (item, "ITEM"), (".", "O"),
            ])
            edges.extend([
                (off + 0, donor["idx"], "COREF_OF"),
                (off + 2, recip["idx"], "COREF_OF"),
                (off + 1, off + 0, "SOURCE_OF"),
                (off + 1, off + 2, "TARGET_OF"),
                (off + 1, off + 3, "AMOUNT_OF"),
                (off + 3, off + 4, "ITEM_OF"),
            ])
        elif form == 1:
            # "She gives 3 books to him."
            off = _append_sent_r5(toks, roles, sids, s_idx, [
                (d_sub, d_role), (give_v, "PRED_GIVE"), (str(amt), "QTY"), (item, "ITEM"), ("to", "O"), (r_obj, r_role), (".", "O"),
            ])
            edges.extend([
                (off + 0, donor["idx"], "COREF_OF"),
                (off + 5, recip["idx"], "COREF_OF"),
                (off + 1, off + 0, "SOURCE_OF"),
                (off + 1, off + 5, "TARGET_OF"),
                (off + 1, off + 2, "AMOUNT_OF"),
                (off + 2, off + 3, "ITEM_OF"),
            ])
        elif form == 2:
            # Reversed voice: "He receives 3 books from her."
            off = _append_sent_r5(toks, roles, sids, s_idx, [
                (r_sub, r_role), (recv_v, "PRED_RECV"), (str(amt), "QTY"), (item, "ITEM"), ("from", "O"), (d_obj, d_role), (".", "O"),
            ])
            edges.extend([
                (off + 0, recip["idx"], "COREF_OF"),
                (off + 5, donor["idx"], "COREF_OF"),
                (off + 1, off + 5, "SOURCE_OF"),
                (off + 1, off + 0, "TARGET_OF"),
                (off + 1, off + 2, "AMOUNT_OF"),
                (off + 2, off + 3, "ITEM_OF"),
            ])
        elif form == 3:
            # Passive voice: "3 books are transferred from Alice to Bob."
            off = _append_sent_r5(toks, roles, sids, s_idx, [
                (str(amt), "QTY"), (item, "ITEM"), ("are", "O"), ("transferred", "PRED_GIVE"),
                ("from", "O"), (d_obj, d_role), ("to", "O"), (r_obj, r_role), (".", "O"),
            ])
            edges.extend([
                (off + 5, donor["idx"], "COREF_OF"),
                (off + 7, recip["idx"], "COREF_OF"),
                (off + 3, off + 5, "SOURCE_OF"),
                (off + 3, off + 7, "TARGET_OF"),
                (off + 3, off + 0, "AMOUNT_OF"),
                (off + 0, off + 1, "ITEM_OF"),
            ])
        else:
            # Explicit names with preposition: "Alice transfers 3 books to Bob."
            off = _append_sent_r5(toks, roles, sids, s_idx, [
                (donor["name"], "ENTITY"), (give_v, "PRED_GIVE"), (str(amt), "QTY"), (item, "ITEM"), ("to", "O"), (recip["name"], "ENTITY"), (".", "O"),
            ])
            edges.extend([
                (off + 0, donor["idx"], "COREF_OF"),
                (off + 5, recip["idx"], "COREF_OF"),
                (off + 1, off + 0, "SOURCE_OF"),
                (off + 1, off + 5, "TARGET_OF"),
                (off + 1, off + 2, "AMOUNT_OF"),
                (off + 2, off + 3, "ITEM_OF"),
            ])
        s_idx += 1

    return {
        "toks": toks,
        "roles": roles,
        "sids": sids,
        "edges": edges,
        "item": item,
        "gold_state": gold_state,
    }


def execute_conservation_graph(g: ConservationGraph) -> dict[str, Any]:
    """Execute transfers strictly from predicted neural edges & verify the Conservation Invariant!"""
    out_by_rel: dict[tuple[int, str], list[ConservationEdge]] = defaultdict(list)
    for e in g.edges:
        out_by_rel[(e.head_idx, e.rel)].append(e)

    # 1. Extract initial entity states (`INIT_QTY` + `ITEM_OF`)
    state: dict[str, float] = {}
    idx_to_canon: dict[int, str] = {}
    item_noun = ""
    init_steps: list[str] = []

    for e in g.edges:
        if e.rel == "INIT_QTY":
            try:
                val = float(g.tokens[e.dep_idx])
            except ValueError:
                continue
            ent = g.tokens[e.head_idx]
            state[ent] = val
            idx_to_canon[e.head_idx] = ent
            it_es = out_by_rel.get((e.dep_idx, "ITEM_OF"), [])
            if it_es and not item_noun:
                item_noun = it_es[0].dep_tok
            init_steps.append(f"{ent}={val:g}")

    if not state:
        return {"ok": False, "conserved": False, "state": {}, "steps": [], "coref": [], "errors": ["No initial entity quantities grounded."]}

    total_before = sum(state.values())

    # 2. Build coreference resolver (`COREF_OF`) with 008-style top-2 soft recovery!
    coref_map: dict[int, int] = {}
    coref_log: list[str] = []
    for e in sorted(g.edges, key=lambda x: -x.conf):
        if e.rel == "COREF_OF" and e.head_idx not in coref_map and e.dep_idx in idx_to_canon:
            coref_map[e.head_idx] = e.dep_idx
            coref_log.append(f"{e.head_tok} -> {idx_to_canon[e.dep_idx]} ({e.conf:.2f})")

    def resolve_mention(m_idx: int, exclude_name: str | None = None) -> tuple[str | None, bool]:
        if m_idx in idx_to_canon and idx_to_canon[m_idx] != exclude_name:
            return idx_to_canon[m_idx], False
        # Exact name match if canonical entity was repeated
        if g.tokens[m_idx] in state and g.tokens[m_idx] != exclude_name:
            return g.tokens[m_idx], False
        if m_idx in coref_map:
            cand = idx_to_canon.get(coref_map[m_idx])
            if cand and cand != exclude_name:
                return cand, False
        # 008-style soft recovery: pick next highest-probability canonical entity from `coref_probs`
        for dep_i, _prob in g.coref_probs.get(m_idx, []):
            cand = idx_to_canon.get(dep_i)
            if cand and cand != exclude_name:
                return cand, True
        return None, False

    # 3. Execute transfer events (`SOURCE_OF`, `TARGET_OF`, `AMOUNT_OF`) in sentence order
    pred_indices = sorted({e.head_idx for e in g.edges if e.rel in ("SOURCE_OF", "TARGET_OF", "AMOUNT_OF")})
    steps: list[str] = [f"Initial state ({item_noun or 'items'}): " + ", ".join(init_steps) + f" (Total = {total_before:g})"]
    errors: list[str] = []
    recovered_count = 0

    for p_idx in pred_indices:
        src_es = sorted(out_by_rel.get((p_idx, "SOURCE_OF"), []), key=lambda x: -x.conf)
        tgt_es = sorted(out_by_rel.get((p_idx, "TARGET_OF"), []), key=lambda x: -x.conf)
        amt_es = sorted(out_by_rel.get((p_idx, "AMOUNT_OF"), []), key=lambda x: -x.conf)
        if not (src_es and tgt_es and amt_es):
            continue
        try:
            amt = float(g.tokens[amt_es[0].dep_idx])
        except ValueError:
            continue

        donor, rec_d = resolve_mention(src_es[0].dep_idx)
        recip, rec_r = resolve_mention(tgt_es[0].dep_idx, exclude_name=donor)
        if rec_d or rec_r:
            recovered_count += 1
        if not donor or not recip:
            errors.append(f"Unresolved transfer actor at `{g.tokens[p_idx]}` (donor={donor}, recipient={recip}).")
            continue
        if donor == recip:
            errors.append(f"Invariant violation: donor == recipient (`{donor}`) at `{g.tokens[p_idx]}`.")
            continue

        d_before, r_before = state[donor], state[recip]
        d_after = _safe_math("a - b", {"a": d_before, "b": amt})
        r_after = _safe_math("a + b", {"a": r_before, "b": amt})
        if d_after < -1e-6:
            errors.append(f"Invariant violation: `{donor}` would become negative ({d_before:g} - {amt:g} = {d_after:g}).")
            continue

        state[donor] = d_after
        state[recip] = r_after
        steps.append(
            f"Transfer `{g.tokens[p_idx]}` ({amt:g} {item_noun}): "
            f"{donor} {d_before:g} -> **{d_after:g}** (-{amt:g}), "
            f"{recip} {r_before:g} -> **{r_after:g}** (+{amt:g})."
        )

    total_after = sum(state.values())
    conserved = abs(total_before - total_after) < 1e-6 and not errors
    steps.append(
        f"Conservation Invariant: Total before = **{total_before:g}**, Total after = **{total_after:g}** -> "
        + ("**CONSERVED**" if conserved else "**VIOLATED**")
    )
    return {
        "ok": conserved and len(steps) >= 3,
        "conserved": conserved,
        "state": state,
        "item": item_noun,
        "total_before": total_before,
        "total_after": total_after,
        "coref": coref_log,
        "recovered": recovered_count,
        "steps": steps,
        "errors": errors,
    }


def _collate_r5(batch: list[dict[str, Any]], max_len: int, device: torch.device) -> dict[str, torch.Tensor]:
    B = len(batch)
    T = min(max_len, max(len(x["toks"]) for x in batch))
    w = torch.zeros((B, T), dtype=torch.long, device=device)
    p = torch.zeros((B, T), dtype=torch.long, device=device)
    s = torch.zeros((B, T), dtype=torch.long, device=device)
    ortho = torch.zeros((B, T, 4), dtype=torch.float32, device=device)
    sids = torch.zeros((B, T), dtype=torch.long, device=device)
    pm = torch.ones((B, T), dtype=torch.bool, device=device)
    y_tok = torch.full((B, T), -100, dtype=torch.long, device=device)
    y_rel = torch.full((B, T, T), -100, dtype=torch.long, device=device)

    for bi, ex in enumerate(batch):
        n = min(T, len(ex["toks"]))
        pm[bi, :n] = False
        y_rel[bi, :n, :n] = 0
        for ti in range(n):
            hw, hp, hs, f0, f1, f2, f3 = token_features_r5(ex["toks"][ti])
            w[bi, ti], p[bi, ti], s[bi, ti] = hw, hp, hs
            ortho[bi, ti, 0], ortho[bi, ti, 1], ortho[bi, ti, 2], ortho[bi, ti, 3] = f0, f1, f2, f3
            sids[bi, ti] = ex["sids"][ti]
            y_tok[bi, ti] = TROLE2ID[ex["roles"][ti]]
        for hi, di, rn in ex["edges"]:
            if hi < n and di < n:
                y_rel[bi, hi, di] = REL2ID[rn]
    return {"w": w, "p": p, "s": s, "ortho": ortho, "sids": sids, "pm": pm, "y_tok": y_tok, "y_rel": y_rel}


def _decode_graph_single(
    toks: list[str],
    sids: list[int],
    f_tok: torch.Tensor,
    f_rel: torch.Tensor,
    rel_threshold: float = 0.45,
) -> ConservationGraph:
    T = len(toks)
    tok_roles = [TOK_ROLES_R5[i] for i in f_tok.argmax(-1).tolist()]
    r_probs = F.softmax(f_rel, dim=-1)  # [T, T, K]
    r_vals, r_ids = r_probs.max(dim=-1)
    edges: list[ConservationEdge] = []
    coref_id = REL2ID["COREF_OF"]
    coref_probs: dict[int, list[tuple[int, float]]] = {}

    for hi in range(T):
        if toks[hi] == "[SEP]":
            continue
        # Record top-3 soft coref targets for 008-style recovery
        c_scores = [(di, float(r_probs[hi, di, coref_id].item())) for di in range(hi) if toks[di] != "[SEP]"]
        if c_scores:
            c_scores.sort(key=lambda x: -x[1])
            coref_probs[hi] = c_scores[:3]
        for di in range(T):
            if hi == di or toks[di] == "[SEP]":
                continue
            rid = int(r_ids[hi, di].item())
            conf = float(r_vals[hi, di].item())
            if rid > 0 and conf >= rel_threshold:
                edges.append(ConservationEdge(
                    rel=REL_TYPES_R5[rid], head_idx=hi, dep_idx=di,
                    head_tok=toks[hi], dep_tok=toks[di], conf=round(conf, 3),
                ))
    return ConservationGraph(tokens=toks, sent_ids=sids, token_roles=tok_roles, edges=edges, coref_probs=coref_probs)


@torch.no_grad()
def evaluate_conservation_split(
    model: NativeConservationGrounderR5,
    docs: list[dict[str, Any]],
    seen_mask: torch.Tensor,
    device: torch.device,
    batch_size: int = 32,
) -> dict[str, float]:
    """Evaluate BOTH relational F1 AND actual end-to-end final-state exact match + conservation!"""
    model.eval()
    rel_tp = rel_fp = rel_fn = 0
    exact_ok = conserved_ok = 0

    for i in range(0, len(docs), batch_size):
        chunk = docs[i:i + batch_size]
        b = _collate_r5(chunk, model.max_len, device)
        w_in = torch.where(seen_mask[b["w"]], b["w"], torch.zeros_like(b["w"]))
        out = model(w_in, b["p"], b["s"], b["ortho"], b["sids"], b["pm"], corrupt_prob=0.0)

        pr = out["f_rel"].argmax(-1)
        mr = b["y_rel"] != -100
        g_r, p_r = b["y_rel"][mr], pr[mr]
        rel_tp += int(((p_r == g_r) & (g_r > 0)).sum().item())
        rel_fp += int(((p_r > 0) & (p_r != g_r)).sum().item())
        rel_fn += int(((g_r > 0) & (p_r != g_r)).sum().item())

        for bi, ex in enumerate(chunk):
            n = min(model.max_len, len(ex["toks"]))
            cg = _decode_graph_single(ex["toks"][:n], ex["sids"][:n], out["f_tok"][bi, :n], out["f_rel"][bi, :n, :n])
            res = execute_conservation_graph(cg)
            if res["conserved"]:
                conserved_ok += 1
            gold = ex["gold_state"]
            pred = res["state"]
            if res["conserved"] and set(pred.keys()) == set(gold.keys()) and all(abs(pred[k] - gold[k]) < 1e-6 for k in gold):
                exact_ok += 1

    denom = 2 * rel_tp + rel_fp + rel_fn
    rel_f1 = round((2.0 * rel_tp / denom) if denom > 0 else 0.0, 4)
    return {
        "rel_f1": rel_f1,
        "final_state_exact": round(exact_ok / max(1, len(docs)), 4),
        "conserved_rate": round(conserved_ok / max(1, len(docs)), 4),
    }


def train_conservation_r5(
    run_dir: Path = DEFAULT_RUN_DIR,
    device_str: str = "cuda",
    epochs: int = 18,
    batch_size: int = 32,
    lr: float = 2.2e-3,
    rank: int = 64,
    word_drop: float = 0.30,
    seed: int = 715001,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    rng = random.Random(seed)
    torch.manual_seed(seed)
    device = torch.device(device_str if (device_str == "cpu" or torch.cuda.is_available()) else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    run_dir.mkdir(parents=True, exist_ok=True)
    train_docs = [sample_conservation_example(rng, SPLIT_VOCABS_R5["train"], max_transfers=2) for _ in range(1280)]
    dev_docs = [sample_conservation_example(rng, SPLIT_VOCABS_R5["dev"], max_transfers=2) for _ in range(120)]
    exam_docs = [sample_conservation_example(rng, SPLIT_VOCABS_R5["exam"], max_transfers=2) for _ in range(120)]
    transfer_docs = [sample_conservation_example(rng, SPLIT_VOCABS_R5["transfer"], max_transfers=3) for _ in range(120)]

    # Register seen training hashes (function words + pronouns + verbs stay grounded; unseen names -> <UNK>)
    seen_set: set[int] = set()
    seen_mask = torch.zeros(HASH_BUCKETS, dtype=torch.bool, device=device)
    for d in train_docs:
        for tk in d["toks"]:
            hw, _, _, _, _, _, _ = token_features_r5(tk)
            seen_set.add(hw)
            seen_mask[hw] = True

    model = NativeConservationGrounderR5(rank=rank, frozen=0, active=True).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-2)
    rel_w = torch.ones(len(REL_TYPES_R5), device=device)
    rel_w[0] = 0.25
    rel_w[1:] = 2.0

    best_exact = -1.0
    best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
    history: list[dict[str, Any]] = []
    updates = 0

    for ep in range(1, epochs + 1):
        cos_m = 0.15 + 0.85 * 0.5 * (1.0 + math.cos(math.pi * (ep - 1) / max(1, epochs)))
        ep_lr = lr * cos_m
        for pg in opt.param_groups:
            pg["lr"] = ep_lr

        rng.shuffle(train_docs)
        for i in range(0, len(train_docs), batch_size):
            grp = train_docs[i:i + batch_size]
            model.train()
            opt.zero_grad(set_to_none=True)
            b = _collate_r5(grp, model.max_len, device)
            w_in = torch.where(seen_mask[b["w"]], b["w"], torch.zeros_like(b["w"]))
            drop = torch.rand_like(w_in.float()) < word_drop
            w_in = torch.where(drop, torch.zeros_like(w_in), w_in)

            out = model(w_in, b["p"], b["s"], b["ortho"], b["sids"], b["pm"], corrupt_prob=0.25)
            l_tok = (
                F.cross_entropy(out["c_tok"].reshape(-1, len(TOK_ROLES_R5)), b["y_tok"].reshape(-1), ignore_index=-100)
                + F.cross_entropy(out["f_tok"].reshape(-1, len(TOK_ROLES_R5)), b["y_tok"].reshape(-1), ignore_index=-100)
            )
            l_rel = (
                F.cross_entropy(out["c_rel"].reshape(-1, len(REL_TYPES_R5)), b["y_rel"].reshape(-1), weight=rel_w, ignore_index=-100)
                + F.cross_entropy(out["f_rel"].reshape(-1, len(REL_TYPES_R5)), b["y_rel"].reshape(-1), weight=rel_w, ignore_index=-100)
            )
            loss = l_tok + 1.5 * l_rel
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            updates += 1

        dev_m = evaluate_conservation_split(model, dev_docs, seen_mask, device, batch_size)
        history.append({"epoch": ep, "lr": round(ep_lr, 5), **dev_m})
        print(
            f"[NEXUS-071R5 ep {ep}/{epochs} | lr={ep_lr:.5f}] "
            f"dev_exact={dev_m['final_state_exact']:.4f} | dev_rel_F1={dev_m['rel_f1']:.4f} | "
            f"conserved={dev_m['conserved_rate']:.4f}",
            flush=True,
        )
        if dev_m["final_state_exact"] > best_exact + 1e-4:
            best_exact = dev_m["final_state_exact"]
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        if dev_m["final_state_exact"] >= 0.98 and ep >= 8:
            break

    model.load_state_dict(best_state)
    exam_m = evaluate_conservation_split(model, exam_docs, seen_mask, device, batch_size)
    transfer_m = evaluate_conservation_split(model, transfer_docs, seen_mask, device, batch_size)

    # Single final 1-bit consolidation!
    model.consolidate()
    ckpt_path = run_dir / "selected.pt"
    tmp = ckpt_path.with_suffix(".tmp")
    torch.save({
        "stage": "NEXUS-071R5-CONSERVATION",
        "updates": updates,
        "seen_hashes": sorted(seen_set),
        "topology": model.topology(),
        "model_cfg": {"width": model.width, "heads": model.heads, "layers1": model.layers1, "layers2": model.layers2, "ff_mult": model.ff_mult, "rank": model.rank},
        "metrics": {"dev_exact": best_exact, "exam": exam_m, "transfer": transfer_m},
        "state_dict": {k: v.detach().cpu().clone() for k, v in model.state_dict().items()},
    }, tmp)
    os.replace(tmp, ckpt_path)

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
    summary = {
        "version": "NEXUS-071R5-CONSERVATION",
        "device": str(device),
        "updates": updates,
        "topology": model.topology(),
        "selected_ckpt": str(ckpt_path),
        "selected_sha256": _sha256_file(ckpt_path),
        "dev_best_exact": best_exact,
        "exam": exam_m,
        "transfer_3step_unseen": transfer_m,
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return summary


class NeuralConservationInterfaceR5:
    """Inference interface loading the 1-bit consolidated NEXUS-071R5 conservation model."""

    def __init__(self, ckpt_path: Path = DEFAULT_CKPT, device: str = "cuda", rel_threshold: float = 0.45):
        self.device = torch.device(device if (device == "cpu" or torch.cuda.is_available()) else "cpu")
        self.rel_threshold = rel_threshold
        self.ckpt_path = ckpt_path
        if not ckpt_path.exists():
            raise FileNotFoundError(
                f"NEXUS-071R5 checkpoint not found at `{ckpt_path}`. Run local training first:\n"
                f"  .\\.venv-neural\\Scripts\\python.exe nexus071r5_conservation_grounder.py --device cuda"
            )
        ckpt = torch.load(ckpt_path, map_location=self.device, weights_only=False)
        topo = ckpt["topology"]
        cfg = ckpt["model_cfg"]
        self.model = NativeConservationGrounderR5(
            width=cfg["width"], heads=cfg["heads"], layers1=cfg["layers1"], layers2=cfg["layers2"],
            ff_mult=cfg["ff_mult"], rank=cfg["rank"],
            frozen=int(topo["frozen_branches"]), active=bool(topo["active_plastic"]),
        ).to(self.device)
        self.model.load_state_dict(ckpt["state_dict"])
        self.model.eval()
        self.seen_hashes = set(ckpt.get("seen_hashes", []))
        self.topology = topo
        self.metrics = ckpt.get("metrics", {})

    @torch.no_grad()
    def ground_text(self, text: str) -> ConservationGraph:
        sents = [p.strip() for p in re.split(r"(?:\r?\n+|(?<![0-9])[.?!]+(?=\s+|[A-Z]|$))", text.strip()) if p.strip()]
        toks: list[str] = []
        sids: list[int] = []
        for si, sent in enumerate(sents[:self.model.max_sents]):
            stoks = gr71r3.tokenize_words(sent)
            if not stoks:
                continue
            if toks:
                toks.append("[SEP]")
                sids.append(si)
            for tk in stoks:
                if len(toks) >= self.model.max_len:
                    break
                toks.append(tk)
                sids.append(si)
            if len(toks) >= self.model.max_len:
                break
        if not toks:
            return ConservationGraph([], [], [], [])

        T = len(toks)
        w = torch.zeros((1, T), dtype=torch.long, device=self.device)
        p = torch.zeros((1, T), dtype=torch.long, device=self.device)
        s = torch.zeros((1, T), dtype=torch.long, device=self.device)
        ortho = torch.zeros((1, T, 4), dtype=torch.float32, device=self.device)
        sid_t = torch.tensor([sids], dtype=torch.long, device=self.device)
        pm = torch.zeros((1, T), dtype=torch.bool, device=self.device)

        for ti, tk in enumerate(toks):
            hw, hp, hs, f0, f1, f2, f3 = token_features_r5(tk)
            w[0, ti] = hw if (not self.seen_hashes or hw in self.seen_hashes) else 0
            p[0, ti], s[0, ti] = hp, hs
            ortho[0, ti, 0], ortho[0, ti, 1], ortho[0, ti, 2], ortho[0, ti, 3] = f0, f1, f2, f3

        out = self.model(w, p, s, ortho, sid_t, pm, corrupt_prob=0.0)
        return _decode_graph_single(toks, sids, out["f_tok"][0], out["f_rel"][0], self.rel_threshold)


def main() -> int:
    ap = argparse.ArgumentParser(description="Train NEXUS-071R5 Elementary Identity-Conservation Competence")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--epochs", type=int, default=18)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=2.2e-3)
    ap.add_argument("--rank", type=int, default=64)
    ap.add_argument("--seed", type=int, default=715001)
    args = ap.parse_args()
    train_conservation_r5(
        device_str=args.device, epochs=args.epochs, batch_size=args.batch_size,
        lr=args.lr, rank=args.rank, seed=args.seed,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
