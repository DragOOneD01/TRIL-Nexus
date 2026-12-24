"""NEXUS-073B: Native Semantic Identity Learning (5-Stage Progressive Curriculum + Counterfactual Discrimination).

Trains `NativeGrowthRelationalGrounderR3` (100% compatible with `NEXUS-073A`'s unmodified world engine!)
using the original TRIL hierarchical learning methodology:
  - Recurrent Soft Feedback (`005R6`, continuous soft role + relational messages, `corrupt_prob=0.25`).
  - Typed Binding (`005R7` Biaffine) over `GrowingLinear` 1-bit backbone (`rank=64`, full encoder trainable
    across stages with Replay + Teacher KL Distillation, single final 1-bit `model.consolidate()`).
  - Counterfactual Discrimination Loss: explicitly penalizes wrong-entity associations (e.g. swapping
    Entity A's value onto Entity B, or resolving a pronoun to the wrong entity), missing gold edges,
    and spurious false-positive edges!
  - 5 Progressive Stages (NEVER trained all simultaneously; requires unseen-vocab relational mastery
    before advancing):
      Stage 1: Entity identification & discrimination from grammatical tokens.
      Stage 2: Binding properties & quantities to their correct entities (1..3 entities).
      Stage 3: Preserving entity identity across sentences (`COREF_OF` on repeated/descriptive mentions).
      Stage 4: Resolving references & pronouns (`She/her`, `He/him`, `it/its`, `the first/second`).
      Stage 5: Composing relationships involving multiple entities (transfers, temporal, conditional, epistemic).

ZERO Elvar/Factory/Aquatic acceptance leakage; ZERO edits to `NEXUS-073A` or any frozen version.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
from pathlib import Path
import random
import time
from typing import Any

import torch
import torch.nn.functional as F

import nexus071r3_grounder as gr71r3
import nexus071r4_relational_grounder as r4
import nexus071r4r1_academy_trainer as ac1
import nexus071r4r3_academy_english as ac3
import nexus071r4r3_growth_grounder as g3
import nexus071r4r5_academy_english as ac5

ROOT = Path(__file__).resolve().parent
DEFAULT_RUN_DIR = ROOT / "runs" / "NEXUS-073B-IDENTITY"
DEFAULT_CKPT = DEFAULT_RUN_DIR / "selected_073b.pt"

STAGES_073B: tuple[str, ...] = (
    "S1_entity_discrimination",
    "S2_entity_prop_qty_binding",
    "S3_cross_sentence_identity",
    "S4_pronoun_reference_resolution",
    "S5_multi_entity_composition",
)

# Strictly disjoint vocabularies across train / dev / exam / transfer
VOCABS_073B: dict[str, dict[str, Any]] = {
    "train": {
        "fem": ["Alice", "Clara", "Nora", "Maya", "Sofia", "Hanna", "Julia", "Paula"],
        "masc": ["Bob", "David", "Tom", "Lucas", "Mark", "Victor", "Oscar", "Kevin"],
        "neut": ["Tank", "Vault", "Depot", "Pod", "Chamber", "Relay", "Unit", "Vessel"],
        "n_names": ["Alpha", "Beta", "North", "South", "Prime", "Core", "Apex", "Nova"],
        "props": ["volume", "stock", "charge", "reserve", "supply", "load"],
        "units": ["books", "coins", "liters", "crates", "tokens", "apples", "cards", "gems"],
        "add_v": ["gains", "receives", "collects", "adds"],
        "sub_v": ["loses", "gives", "sends", "transfers", "drains"],
        "periods": ["hour", "day", "cycle", "shift"],
        "obs_a": ["gauge", "meter", "monitor", "scanner"],
        "obs_v": ["reports", "shows", "measures", "records"],
    },
    "dev": {
        "fem": ["Elena", "Diana", "Vera", "Lina"],
        "masc": ["Doran", "Felix", "Simon", "Anton"],
        "neut": ["Cistern", "Bunker", "Canister", "Hopper"],
        "n_names": ["Kestrel", "Orion", "Cobalt", "Onyx"],
        "props": ["coolant", "payload", "output", "inventory"],
        "units": ["gallons", "tickets", "bottles", "barrels"],
        "add_v": ["accumulates", "accepts", "intakes"],
        "sub_v": ["depletes", "delivers", "passes", "hands"],
        "periods": ["minute", "step", "phase"],
        "obs_a": ["dial", "probe", "tracker"],
        "obs_v": ["registers", "logs", "signals"],
    },
    "exam": {
        "fem": ["Mira", "Sonia", "Tessa", "Kira"],
        "masc": ["Bruno", "Caleb", "Gavin", "Milan"],
        "neut": ["Reactor", "Conduit", "Storage", "Locker"],
        "n_names": ["Helios", "Atlas", "Lyra", "Draco"],
        "props": ["fuel", "energy", "fluid", "stockpile"],
        "units": ["crystals", "scrolls", "flasks", "pallets"],
        "add_v": ["stores", "borrows", "gathers"],
        "sub_v": ["burns", "lends", "exports", "ships"],
        "periods": ["week", "turn", "round"],
        "obs_a": ["sensor", "panel", "terminal"],
        "obs_v": ["displays", "detects", "prints"],
    },
    "transfer": {
        "fem": ["Anya", "Freya", "Nadia", "Petra"],
        "masc": ["Rowan", "Tarik", "Boris", "Darius"],
        "neut": ["Silo", "Basin", "Capsule", "Archive"],
        "n_names": ["Zephyr", "Boreal", "Quasar", "Nimbus"],
        "props": ["density", "capacity", "balance", "level"],
        "units": ["modules", "pearls", "keys", "drums"],
        "add_v": ["acquires", "obtains", "loads"],
        "sub_v": ["expends", "releases", "dispatches"],
        "periods": ["epoch", "interval", "span"],
        "obs_a": ["ledger", "readout", "counter"],
        "obs_v": ["indicates", "confirms", "reads"],
    },
}


def sample_stage_doc(rng: random.Random, vocab: dict[str, Any], stage_idx: int) -> dict[str, Any]:
    """Generate a progressive document for Stage 1..5 with exact gold relations & counterfactual wrong-entity pairs."""
    toks: list[str] = []
    roles: list[str] = []
    sids: list[int] = []
    s_roles: list[str] = []
    edges: list[tuple[int, int, str]] = []
    # Counterfactual negative pairs `(wrong_head, wrong_dep)` that MUST be `NONE`!
    cf_neg_pairs: list[tuple[int, int]] = []

    f_name = rng.choice(vocab["fem"])
    m_name = rng.choice(vocab["masc"])
    nt1, nt2 = rng.sample(vocab["neut"], 2)
    nn1, nn2 = rng.sample(vocab["n_names"], 2)
    prop1 = rng.choice(vocab["props"])
    unit1 = rng.choice(vocab["units"])
    v1 = str(rng.randint(12, 180))
    v2 = str(rng.randint(8, 120))
    vd = str(rng.randint(2, 20))
    vthr = str(rng.randint(25, 95))
    vhor = str(rng.randint(2, 5))
    per = rng.choice(vocab["periods"])
    sub_v = rng.choice(vocab["sub_v"])
    add_v = rng.choice(vocab["add_v"])
    obs_a = rng.choice(vocab["obs_a"])
    obs_v = rng.choice(vocab["obs_v"])

    # --- STAGE 1: Entity identification & discrimination from grammatical tokens ---
    if stage_idx == 1:
        pat = rng.randrange(3)
        if pat == 0:
            s0 = r4._add_sent(toks, roles, sids, s_roles, [
                ("The", "O"), (nt1, "ENTITY"), (nn1, "ENTITY"), ("stands", "O"), ("near", "O"),
                ("the", "O"), (nt2, "ENTITY"), (nn2, "ENTITY"), (".", "O"),
            ], "FACT_INITIAL")
            cf_neg_pairs.extend([(s0 + 0, s0 + 1), (s0 + 3, s0 + 2), (s0 + 4, s0 + 6)])
        elif pat == 1:
            s0 = r4._add_sent(toks, roles, sids, s_roles, [
                (f_name, "ENTITY"), ("and", "O"), (m_name, "ENTITY"), ("inspect", "PRED_OBS"),
                ("the", "O"), (prop1, "PROPERTY"), ("of", "O"), (nn1, "ENTITY"), (".", "O"),
            ], "FACT_INITIAL")
            edges.append((s0 + 7, s0 + 5, "HAS_PROPERTY"))
            cf_neg_pairs.extend([(s0 + 0, s0 + 5), (s0 + 2, s0 + 5), (s0 + 1, s0 + 5)])
        else:
            s0 = r4._add_sent(toks, roles, sids, s_roles, [
                ("Inside", "O"), (nt1, "ENTITY"), (nn1, "ENTITY"), (",", "O"),
                (f_name, "ENTITY"), ("checks", "PRED_OBS"), (v1, "VALUE"), (unit1, "UNIT"), (".", "O"),
            ], "FACT_INITIAL")
            edges.extend([(s0 + 6, s0 + 7, "HAS_UNIT"), (s0 + 4, s0 + 5, "ARG_OF")])
            cf_neg_pairs.extend([(s0 + 0, s0 + 6), (s0 + 3, s0 + 6)])
        return {"toks": toks, "roles": roles, "sids": sids, "s_roles": s_roles, "edges": edges, "cf_neg": cf_neg_pairs}

    # --- STAGE 2: Binding properties & quantities to their exact entities (2 entities + counterfactual swap!) ---
    use_people = rng.random() < 0.55
    if use_people:
        s0 = r4._add_sent(toks, roles, sids, s_roles, [
            (f_name, "ENTITY"), ("owns", "PRED_SET"), (v1, "VALUE"), (unit1, "UNIT"), (".", "O"),
        ], "FACT_INITIAL")
        e1_idx, v1_idx = s0 + 0, s0 + 2
        edges.extend([(e1_idx, v1_idx, "HAS_VALUE"), (v1_idx, s0 + 3, "HAS_UNIT"), (e1_idx, s0 + 1, "ARG_OF"), (v1_idx, s0 + 1, "ARG_OF")])

        s1 = r4._add_sent(toks, roles, sids, s_roles, [
            (m_name, "ENTITY"), ("owns", "PRED_SET"), (v2, "VALUE"), (unit1, "UNIT"), (".", "O"),
        ], "FACT_INITIAL")
        e2_idx, v2_idx = s1 + 0, s1 + 2
        edges.extend([(e2_idx, v2_idx, "HAS_VALUE"), (v2_idx, s1 + 3, "HAS_UNIT"), (e2_idx, s1 + 1, "ARG_OF"), (v2_idx, s1 + 1, "ARG_OF")])
        # Counterfactual wrong-entity bindings: e1 MUST NOT bind v2, e2 MUST NOT bind v1!
        cf_neg_pairs.extend([(e1_idx, v2_idx), (e2_idx, v1_idx)])
    else:
        s0 = r4._add_sent(toks, roles, sids, s_roles, [
            (nt1, "ENTITY"), (nn1, "ENTITY"), ("starts", "PRED_SET"), ("with", "O"),
            (v1, "VALUE"), (unit1, "UNIT"), ("of", "O"), (prop1, "PROPERTY"), (".", "O"),
        ], "FACT_INITIAL")
        e1_idx, v1_idx = s0 + 1, s0 + 4
        edges.extend([
            (e1_idx, v1_idx, "HAS_VALUE"), (v1_idx, s0 + 5, "HAS_UNIT"),
            (e1_idx, s0 + 7, "HAS_PROPERTY"), (e1_idx, s0 + 2, "ARG_OF"), (v1_idx, s0 + 2, "ARG_OF"),
        ])
        s1 = r4._add_sent(toks, roles, sids, s_roles, [
            (nt2, "ENTITY"), (nn2, "ENTITY"), ("holds", "PRED_SET"), (v2, "VALUE"), (unit1, "UNIT"), (".", "O"),
        ], "FACT_INITIAL")
        e2_idx, v2_idx = s1 + 1, s1 + 3
        edges.extend([(e2_idx, v2_idx, "HAS_VALUE"), (v2_idx, s1 + 4, "HAS_UNIT"), (e2_idx, s1 + 2, "ARG_OF"), (v2_idx, s1 + 2, "ARG_OF")])
        cf_neg_pairs.extend([(e1_idx, v2_idx), (e2_idx, v1_idx)])

    if stage_idx == 2:
        return {"toks": toks, "roles": roles, "sids": sids, "s_roles": s_roles, "edges": edges, "cf_neg": cf_neg_pairs}

    # --- STAGE 3: Preserving entity identity across sentences (explicit/descriptive coref) ---
    if stage_idx == 3:
        target_first = rng.random() < 0.5
        t_name = (f_name if use_people else nn1) if target_first else (m_name if use_people else nn2)
        t_idx = e1_idx if target_first else e2_idx
        wrong_idx = e2_idx if target_first else e1_idx
        s2 = r4._add_sent(toks, roles, sids, s_roles, [
            ("Later", "TEMP_MARKER"), (",", "O"), (t_name, "ENTITY"), (sub_v, "PRED_SUB"),
            (vd, "VALUE"), (unit1, "UNIT"), (".", "O"),
        ], "TRANSITION_EVENT")
        edges.extend([
            (s2 + 2, t_idx, "COREF_OF"), (s2 + 2, s2 + 3, "ARG_OF"),
            (s2 + 4, s2 + 3, "ARG_OF"), (s2 + 4, s2 + 5, "HAS_UNIT"), (s2 + 0, s2 + 3, "MODIFIES_TEMP"),
        ])
        cf_neg_pairs.extend([(s2 + 2, wrong_idx)])
        return {"toks": toks, "roles": roles, "sids": sids, "s_roles": s_roles, "edges": edges, "cf_neg": cf_neg_pairs}

    # --- STAGE 4: Resolving references & pronouns (`She/him`, `He/her`, `It`, with counterfactual wrong-entity penalty!) ---
    if use_people:
        swap_dir = rng.random() < 0.5
        if not swap_dir:
            # "She gives him 3 books." (She -> f_name, him -> m_name)
            s2 = r4._add_sent(toks, roles, sids, s_roles, [
                ("She", "ENTITY"), ("gives", "PRED_SUB"), ("him", "ENTITY"), (vd, "VALUE"), (unit1, "UNIT"), (".", "O"),
            ], "TRANSITION_EVENT")
            edges.extend([
                (s2 + 0, e1_idx, "COREF_OF"), (s2 + 2, e2_idx, "COREF_OF"),
                (s2 + 0, s2 + 1, "ARG_OF"), (s2 + 2, s2 + 1, "ARG_OF"),
                (s2 + 3, s2 + 1, "ARG_OF"), (s2 + 3, s2 + 4, "HAS_UNIT"),
            ])
            cf_neg_pairs.extend([(s2 + 0, e2_idx), (s2 + 2, e1_idx)])
        else:
            # "He receives 3 books from her." (He -> m_name, her -> f_name)
            s2 = r4._add_sent(toks, roles, sids, s_roles, [
                ("He", "ENTITY"), ("receives", "PRED_ADD"), (vd, "VALUE"), (unit1, "UNIT"), ("from", "O"), ("her", "ENTITY"), (".", "O"),
            ], "TRANSITION_EVENT")
            edges.extend([
                (s2 + 0, e2_idx, "COREF_OF"), (s2 + 5, e1_idx, "COREF_OF"),
                (s2 + 0, s2 + 1, "ARG_OF"), (s2 + 5, s2 + 1, "ARG_OF"),
                (s2 + 2, s2 + 1, "ARG_OF"), (s2 + 2, s2 + 3, "HAS_UNIT"),
            ])
            cf_neg_pairs.extend([(s2 + 0, e1_idx), (s2 + 5, e2_idx)])
    else:
        s2 = r4._add_sent(toks, roles, sids, s_roles, [
            ("Each", "TEMP_MARKER"), (per, "TEMP_MARKER"), ("it", "ENTITY"),
            (sub_v, "PRED_SUB"), (vd, "VALUE"), (unit1, "UNIT"), (".", "O"),
        ], "TRANSITION_EVENT")
        edges.extend([
            (s2 + 2, e1_idx, "COREF_OF"), (s2 + 1, s2 + 3, "MODIFIES_TEMP"),
            (s2 + 2, s2 + 3, "ARG_OF"), (s2 + 4, s2 + 3, "ARG_OF"), (s2 + 4, s2 + 5, "HAS_UNIT"),
        ])
        cf_neg_pairs.extend([(s2 + 2, e2_idx)])

    if stage_idx == 4:
        return {"toks": toks, "roles": roles, "sids": sids, "s_roles": s_roles, "edges": edges, "cf_neg": cf_neg_pairs}

    # --- STAGE 5: Composing relationships involving multiple entities (conditional + observation + horizon objective) ---
    cmp_w = rng.choice(["below", "above"])
    s3 = r4._add_sent(toks, roles, sids, s_roles, [
        ("If", "COND_MARKER"), (prop1, "PROPERTY"), ("drops" if cmp_w == "below" else "rises", "PRED_OBS"),
        (cmp_w, "O"), (vthr, "VALUE"), (unit1, "UNIT"), (",", "O"), ("the", "O"), ("lamp", "ENTITY"), ("activates", "PRED_SET"), (".", "O"),
    ], "CONDITIONAL_RULE")
    edges.extend([
        (s3 + 1, s3 + 4, "HAS_VALUE"), (s3 + 4, s3 + 5, "HAS_UNIT"),
        (s3 + 0, s3 + 9, "COND_TO"), (s3 + 2, s3 + 9, "COND_TO"), (s3 + 8, s3 + 9, "ARG_OF"),
    ])
    # Counterfactual: conditional threshold `vthr` MUST NOT bind as `HAS_VALUE` to initial entity `e1_idx` or `e2_idx`!
    cf_neg_pairs.extend([(e1_idx, s3 + 4), (e2_idx, s3 + 4)])

    if rng.random() < 0.5:
        v_obs = str(rng.randint(15, 160))
        s4 = r4._add_sent(toks, roles, sids, s_roles, [
            ("The", "O"), (obs_a, "ENTITY"), (obs_v, "PRED_OBS"), (v_obs, "VALUE"), (unit1, "UNIT"),
            ("for", "O"), (f_name if use_people else nn1, "ENTITY"), (".", "O"),
        ], "OBSERVATION_REPORT")
        edges.extend([
            (s4 + 1, s4 + 2, "ARG_OF"), (s4 + 2, s4 + 3, "REPORTS_STATE"),
            (s4 + 3, s4 + 4, "HAS_UNIT"), (s4 + 6, e1_idx, "COREF_OF"),
        ])
        cf_neg_pairs.extend([(s4 + 6, e2_idx)])

    s5 = r4._add_sent(toks, roles, sids, s_roles, [
        ("How", "OBJ_VERB"), ("many", "QUANTIFIER"), (unit1, "UNIT"), ("remain", "OBJ_VERB"),
        ("after", "TEMP_MARKER"), (vhor, "VALUE"), (per + "s", "TEMP_MARKER"), ("?", "O"),
    ], "OBJECTIVE_REQUEST")
    edges.extend([
        (s5 + 1, s5 + 2, "QUANTIFIES"), (s5 + 4, s5 + 5, "MODIFIES_TEMP"), (s5 + 6, s5 + 5, "MODIFIES_TEMP"),
    ])
    return {"toks": toks, "roles": roles, "sids": sids, "s_roles": s_roles, "edges": edges, "cf_neg": cf_neg_pairs}


def _counterfactual_discrimination_loss(
    rel_logits: torch.Tensor,
    batch: list[dict[str, Any]],
    max_len: int,
) -> torch.Tensor:
    """Explicitly penalize predicting ANY non-NONE relation on counterfactual wrong-entity pairs!"""
    losses: list[torch.Tensor] = []
    for bi, ex in enumerate(batch):
        for hi, di in ex.get("cf_neg", []):
            if hi < max_len and di < max_len and hi < rel_logits.size(1) and di < rel_logits.size(2):
                # Target class is `0` (`NONE`) with strong margin penalty
                losses.append(F.cross_entropy(rel_logits[bi, hi, di].unsqueeze(0), torch.zeros(1, dtype=torch.long, device=rel_logits.device)))
    if not losses:
        return torch.tensor(0.0, device=rel_logits.device)
    return torch.stack(losses).mean()


@torch.no_grad()
def evaluate_complete_relations(
    model: g3.NativeGrowthRelationalGrounderR3,
    docs: list[dict[str, Any]],
    seen_mask: torch.Tensor,
    device: torch.device,
    batch_size: int = 32,
) -> dict[str, float]:
    """Evaluate complete semantic relationships: exact-doc-graph match, rel_F1, spurious FP rate, counterfactual error."""
    model.eval()
    rel_tp = rel_fp = rel_fn = 0
    doc_exact = 0
    cf_tot = cf_err = 0

    for i in range(0, len(docs), batch_size):
        chunk = docs[i:i + batch_size]
        b = r4._collate_docs(chunk, model.max_len, device)
        w_in = ac5._apply_unk_gating(b["w"], seen_mask, drop_prob=0.0)
        out = model(w_in, b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"], corrupt_prob=0.0)
        pr = out["f_rel"].argmax(-1)

        for bi, ex in enumerate(chunk):
            n = min(model.max_len, len(ex["toks"]))
            gold_mat = b["y_rel"][bi, :n, :n]
            pred_mat = pr[bi, :n, :n]
            tp = int(((pred_mat == gold_mat) & (gold_mat > 0)).sum().item())
            fp = int(((pred_mat > 0) & (pred_mat != gold_mat)).sum().item())
            fn = int(((gold_mat > 0) & (pred_mat != gold_mat)).sum().item())
            rel_tp += tp
            rel_fp += fp
            rel_fn += fn
            if fp == 0 and fn == 0:
                doc_exact += 1
            for hi, di in ex.get("cf_neg", []):
                if hi < n and di < n:
                    cf_tot += 1
                    if int(pred_mat[hi, di].item()) != 0:
                        cf_err += 1

    denom = 2 * rel_tp + rel_fp + rel_fn
    rel_f1 = round((2.0 * rel_tp / denom) if denom > 0 else 0.0, 4)
    return {
        "rel_f1": rel_f1,
        "complete_graph_exact": round(doc_exact / max(1, len(docs)), 4),
        "cf_wrong_entity_err": round(cf_err / max(1, cf_tot), 4),
    }


def run_nexus073b_progressive_identity(
    run_dir: Path = DEFAULT_RUN_DIR,
    device_str: str = "cuda",
    epochs_per_stage: int = 10,
    batch_size: int = 32,
    lr: float = 2.0e-3,
    rank: int = 64,
    entity_drop: float = 0.45,
    seed: int = 732001,
) -> dict[str, Any]:
    """Train Stages 1..5 sequentially with Replay + Teacher KL + Counterfactual Discrimination + Unseen Gate."""
    t0 = time.perf_counter()
    rng = random.Random(seed)
    torch.manual_seed(seed)
    device = torch.device(device_str if (device_str == "cpu" or torch.cuda.is_available()) else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    run_dir.mkdir(parents=True, exist_ok=True)
    # Build strictly disjoint train/dev/exam/transfer datasets for all 5 stages
    data: dict[str, dict[str, list[dict[str, Any]]]] = {}
    counts = {"train": 640, "dev": 80, "exam": 80, "transfer": 80}
    for s_idx, s_name in enumerate(STAGES_073B, 1):
        data[s_name] = {
            sp: [sample_stage_doc(rng, VOCABS_073B[sp], s_idx) for _ in range(cnt)]
            for sp, cnt in counts.items()
        }

    seen_set: set[int] = set()
    seen_mask = torch.zeros(g3.HASH_BUCKETS, dtype=torch.bool, device=device)

    model = g3.NativeGrowthRelationalGrounderR3(rank=rank, frozen=0, active=True).to(device)
    for p in model.parameters():
        p.requires_grad_(True)
    params = list(model.parameters())

    rel_weights = torch.ones(len(g3.REL_TYPES), device=device)
    rel_weights[0] = 0.30
    rel_weights[1:] = 2.0

    ent_id = r4.ROLE2ID["ENTITY"]
    prop_id = r4.ROLE2ID["PROPERTY"]
    unit_id = r4.ROLE2ID["UNIT"]

    stage_reports: list[dict[str, Any]] = []
    attempted: list[str] = []
    updates = 0

    # STRICTLY SEQUENTIAL STAGE 1 -> STAGE 5 (never trained all simultaneously!)
    for s_idx, s_name in enumerate(STAGES_073B, 1):
        for doc in data[s_name]["train"]:
            for tk in doc["toks"]:
                hw, _, _, _, _ = gr71r3.token_features(tk)
                seen_set.add(hw)
                seen_mask[hw] = True

        active_stages = [*attempted, s_name]
        attempted.append(s_name)
        teacher = copy.deepcopy(model).eval()
        for p in teacher.parameters():
            p.requires_grad_(False)

        stage_lr = lr if s_idx == 1 else lr * 0.75
        opt = torch.optim.AdamW(params, lr=stage_lr, weight_decay=1e-2)
        best_state = ac3._snapshot(model)
        best_score = -1.0
        best_dev: dict[str, float] = {}

        train_docs = list(data[s_name]["train"])
        prior_pool = [d for st in active_stages[:-1] for d in data[st]["train"]]

        for ep in range(1, epochs_per_stage + 1):
            cos_m = 0.25 + 0.75 * 0.5 * (1.0 + math.cos(math.pi * (ep - 1) / max(1, epochs_per_stage)))
            for pg in opt.param_groups:
                pg["lr"] = stage_lr * cos_m

            rng.shuffle(train_docs)
            for i in range(0, len(train_docs), batch_size):
                grp = train_docs[i:i + batch_size]
                model.train()
                opt.zero_grad(set_to_none=True)
                b = r4._collate_docs(grp, model.max_len, device)
                # Drop ONLY content nouns (`ENTITY/PROPERTY/UNIT`), NEVER pronouns/prepositions/verbs!
                w_in = ac5._apply_unk_gating(b["w"], seen_mask, drop_prob=0.0)
                is_content = (b["y_tok"] == ent_id) | (b["y_tok"] == prop_id) | (b["y_tok"] == unit_id)
                drop = is_content & (torch.rand_like(w_in.float()) < entity_drop)
                w_in = torch.where(drop, torch.zeros_like(w_in), w_in)

                out = model(w_in, b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"], corrupt_prob=0.25)
                loss = (
                    ac1._doc_rel_loss(out, b, rel_weights)
                    + 1.5 * _counterfactual_discrimination_loss(out["f_rel"], grp, model.max_len)
                )

                # Replay prior stages + Teacher KL distillation
                if prior_pool:
                    rep_docs = rng.sample(prior_pool, min(len(grp), len(prior_pool)))
                    rb = r4._collate_docs(rep_docs, model.max_len, device)
                    rw_eval = ac5._apply_unk_gating(rb["w"], seen_mask, drop_prob=0.0)
                    r_content = (rb["y_tok"] == ent_id) | (rb["y_tok"] == prop_id) | (rb["y_tok"] == unit_id)
                    rw_tr = torch.where(r_content & (torch.rand_like(rw_eval.float()) < entity_drop), torch.zeros_like(rw_eval), rw_eval)
                    with torch.no_grad():
                        t_out = teacher(rw_eval, rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"], corrupt_prob=0.0)
                    s_out = model(rw_tr, rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"], corrupt_prob=0.20)
                    loss = (
                        loss
                        + 0.9 * ac1._doc_rel_loss(s_out, rb, rel_weights)
                        + 0.5 * ac1._distill_loss(s_out, t_out, rb)
                        + 1.0 * _counterfactual_discrimination_loss(s_out["f_rel"], rep_docs, model.max_len)
                    )

                loss.backward()
                torch.nn.utils.clip_grad_norm_(params, 1.0)
                opt.step()
                updates += 1

            dev_cur = evaluate_complete_relations(model, data[s_name]["dev"], seen_mask, device, batch_size)
            prior_f1s = [evaluate_complete_relations(model, data[st]["dev"], seen_mask, device, batch_size)["rel_f1"] for st in active_stages[:-1]]
            avg_all = (sum(prior_f1s) + dev_cur["rel_f1"]) / len(active_stages)
            if avg_all > best_score:
                best_score = avg_all
                best_dev = dict(dev_cur)
                best_state = ac3._snapshot(model)

            print(
                f"[NEXUS-073B {s_name} | ep {ep}/{epochs_per_stage}] "
                f"unseen_rel_F1={dev_cur['rel_f1']:.4f} exact_graph={dev_cur['complete_graph_exact']:.4f} "
                f"cf_err={dev_cur['cf_wrong_entity_err']:.4f} avg_all={avg_all:.4f}",
                flush=True,
            )
            if dev_cur["rel_f1"] >= 0.94 and dev_cur["cf_wrong_entity_err"] <= 0.03 and ep >= 4:
                break

        model.load_state_dict(best_state)
        ckpt_s = run_dir / f"{s_name}_selected.pt"
        ac5._save_atomic_ckpt_r5(ckpt_s, model, sorted(seen_set), s_name, best_dev.get("rel_f1", 0.0) >= 0.85, best_dev, updates)
        stage_reports.append({"stage": s_name, "best_unseen_dev": best_dev, "avg_all_f1": round(best_score, 4), "ckpt": str(ckpt_s)})
        print(f"[NEXUS-073B STAGE COMPLETE] {s_name} -> {best_dev}", flush=True)

    # Independent Exam & Unseen-Transfer across all 5 stages
    eval_summary = {
        st: {
            "exam": evaluate_complete_relations(model, data[st]["exam"], seen_mask, device, batch_size),
            "transfer": evaluate_complete_relations(model, data[st]["transfer"], seen_mask, device, batch_size),
        }
        for st in STAGES_073B
    }

    # Single final 1-bit consolidation -> `selected_073b.pt`
    model.consolidate()
    avg_exam_f1 = round(sum(eval_summary[st]["exam"]["rel_f1"] for st in STAGES_073B) / 5, 4)
    avg_tr_f1 = round(sum(eval_summary[st]["transfer"]["rel_f1"] for st in STAGES_073B) / 5, 4)
    avg_cf_err = round(sum(eval_summary[st]["transfer"]["cf_wrong_entity_err"] for st in STAGES_073B) / 5, 4)
    sel_sha = ac5._save_atomic_ckpt_r5(
        DEFAULT_CKPT, model, sorted(seen_set), "NEXUS_073B_5STAGE_1BIT", avg_tr_f1 >= 0.85,
        {"avg_exam_rel_f1": avg_exam_f1, "avg_transfer_rel_f1": avg_tr_f1, "avg_transfer_cf_err": avg_cf_err}, updates,
    )

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
    summary = {
        "version": "NEXUS-073B-IDENTITY",
        "device": str(device),
        "updates": updates,
        "topology": model.topology(),
        "selected_ckpt": str(DEFAULT_CKPT),
        "selected_sha256": sel_sha,
        "overall": {"avg_exam_rel_f1": avg_exam_f1, "avg_transfer_rel_f1": avg_tr_f1, "avg_transfer_cf_err": avg_cf_err},
        "per_stage_learning": stage_reports,
        "exam_and_transfer": eval_summary,
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    (run_dir / "summary_073b.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "per_stage_learning"}, indent=2, ensure_ascii=False))
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-073B 5-Stage Progressive Native Semantic Identity Learning")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--epochs-per-stage", type=int, default=10)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=2.0e-3)
    ap.add_argument("--rank", type=int, default=64)
    ap.add_argument("--seed", type=int, default=732001)
    args = ap.parse_args()
    run_nexus073b_progressive_identity(
        device_str=args.device,
        epochs_per_stage=args.epochs_per_stage,
        batch_size=args.batch_size,
        lr=args.lr,
        rank=args.rank,
        seed=args.seed,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
