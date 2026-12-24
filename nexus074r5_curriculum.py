"""NEXUS-074R5: Elementary-to-Compositional Semantic Recovery Curriculum (Section E).

Stages:
  - R0_preserve_clean_graphs:    Preserve clean graphs with zero regression.
  - R1A_entity_to_value:         Elementary single-binding recovery (incorrect entity -> value).
  - R1B_entity_to_property:      Elementary single-binding recovery (incorrect entity -> property).
  - R1C_competing_entities:      Two competing entities with distinct properties & values.
  - R1D_cross_sentence_identity: Cross-sentence entity identity recovery (`COREF_OF`).
  - R1E_pronominal_identity:     Pronominal identity recovery (`She/He/It -> COREF_OF`).
  - R2_missing_and_spurious:     Missing and spurious relationship recovery.
  - R3_interacting_compositional:Interacting multi-error compositional recovery.
  - R4_real_grounder_errors:     Autonomous recovery of actual 073B grounder errors.
  - R5_unseen_structure_transfer:Unseen multi-clause linguistic structures & transfer.

Also implements calibrated corruption logit construction (Section C) — eliminating
artificial ±5 confidence walls and distinguishing `confident_wrong` from `uncertain`.
"""
from __future__ import annotations

import random
from typing import Any

import torch
import torch.nn.functional as F

import nexus071r4_relational_grounder as r4
import nexus073b_identity_trainer as tr73b
import nexus074_corruption_curriculum as corr74
import nexus074r3_curriculum as cur74r3

REL2ID = r4.REL2ID
NUM_RELS = len(r4.REL_TYPES)

RECOVERY_STAGES_074R5 = [
    "R0_preserve_clean_graphs",
    "R1A_entity_to_value",
    "R1B_entity_to_property",
    "R1C_competing_entities",
    "R1D_cross_sentence_identity",
    "R1E_pronominal_identity",
    "R2_missing_and_spurious",
    "R3_interacting_compositional",
    "R4_real_grounder_errors",
    "R5_unseen_structure_transfer",
]

R1_ELEMENTARY_STAGES = [
    "R1A_entity_to_value",
    "R1B_entity_to_property",
    "R1C_competing_entities",
    "R1D_cross_sentence_identity",
    "R1E_pronominal_identity",
]

STAGE_POLICY_074R5: dict[str, dict[str, Any]] = {
    "R0_preserve_clean_graphs": {
        "allowed_corruptions": [], "num_corruptions": (0, 0), "clean_ratio": 1.0,
        "lex_drop_prob": 0.0, "fb_noise_prob": 0.0, "real_error_mix": 0.0, "uncertain_ratio": 0.0,
    },
    "R1A_entity_to_value": {
        "allowed_corruptions": ["ENTITY_VALUE"], "num_corruptions": (1, 1), "clean_ratio": 0.25,
        "lex_drop_prob": 0.0, "fb_noise_prob": 0.0, "real_error_mix": 0.10, "uncertain_ratio": 0.35,
    },
    "R1B_entity_to_property": {
        "allowed_corruptions": ["ENTITY_PROPERTY"], "num_corruptions": (1, 1), "clean_ratio": 0.25,
        "lex_drop_prob": 0.0, "fb_noise_prob": 0.0, "real_error_mix": 0.10, "uncertain_ratio": 0.35,
    },
    "R1C_competing_entities": {
        "allowed_corruptions": ["ENTITY_VALUE", "ENTITY_PROPERTY", "ENTITY_IDENTITY"], "num_corruptions": (1, 1), "clean_ratio": 0.25,
        "lex_drop_prob": 0.0, "fb_noise_prob": 0.0, "real_error_mix": 0.15, "uncertain_ratio": 0.35,
    },
    "R1D_cross_sentence_identity": {
        "allowed_corruptions": ["CROSS_SENTENCE_IDENTITY", "ENTITY_IDENTITY"], "num_corruptions": (1, 1), "clean_ratio": 0.25,
        "lex_drop_prob": 0.0, "fb_noise_prob": 0.0, "real_error_mix": 0.15, "uncertain_ratio": 0.35,
    },
    "R1E_pronominal_identity": {
        "allowed_corruptions": ["CROSS_SENTENCE_IDENTITY", "ENTITY_IDENTITY"], "num_corruptions": (1, 1), "clean_ratio": 0.25,
        "lex_drop_prob": 0.0, "fb_noise_prob": 0.0, "real_error_mix": 0.20, "uncertain_ratio": 0.35,
    },
    "R2_missing_and_spurious": {
        "allowed_corruptions": ["MISSING_RELATION", "SPURIOUS_RELATION"], "num_corruptions": (1, 1), "clean_ratio": 0.25,
        "lex_drop_prob": 0.0, "fb_noise_prob": 0.0, "real_error_mix": 0.25, "uncertain_ratio": 0.30,
    },
    "R3_interacting_compositional": {
        "allowed_corruptions": list(corr74.CORRUPTION_TYPES), "num_corruptions": (2, 3), "clean_ratio": 0.25,
        "lex_drop_prob": 0.05, "fb_noise_prob": 0.05, "real_error_mix": 0.35, "uncertain_ratio": 0.30,
    },
    "R4_real_grounder_errors": {
        "allowed_corruptions": list(corr74.CORRUPTION_TYPES), "num_corruptions": (1, 2), "clean_ratio": 0.20,
        "lex_drop_prob": 0.05, "fb_noise_prob": 0.05, "real_error_mix": 1.0, "uncertain_ratio": 0.0,
    },
    "R5_unseen_structure_transfer": {
        "allowed_corruptions": list(corr74.CORRUPTION_TYPES), "num_corruptions": (1, 3), "clean_ratio": 0.25,
        "lex_drop_prob": 0.05, "fb_noise_prob": 0.05, "real_error_mix": 0.50, "uncertain_ratio": 0.30,
    },
}


def parse_r5_stages(spec: str) -> list[str]:
    """Parse `--stages R0,R1,R1A..R1E,R2..R5` or `all` into ordered stage names."""
    s = spec.strip().lower()
    if s in ("all", "*"):
        return list(RECOVERY_STAGES_074R5)
    aliases: dict[str, list[str]] = {
        "r0": ["R0_preserve_clean_graphs"],
        "r1": list(R1_ELEMENTARY_STAGES),
        "r1a": ["R1A_entity_to_value"],
        "r1b": ["R1B_entity_to_property"],
        "r1c": ["R1C_competing_entities"],
        "r1d": ["R1D_cross_sentence_identity"],
        "r1e": ["R1E_pronominal_identity"],
        "r2": ["R2_missing_and_spurious"],
        "r3": ["R3_interacting_compositional"],
        "r4": ["R4_real_grounder_errors"],
        "r5": ["R5_unseen_structure_transfer"],
    }
    out: list[str] = []
    for part in s.split(","):
        p = part.strip().lower()
        if not p:
            continue
        if p in aliases:
            for nm in aliases[p]:
                if nm not in out:
                    out.append(nm)
        else:
            matches = [n for n in RECOVERY_STAGES_074R5 if n.lower() == p]
            if not matches:
                raise ValueError(f"Unknown stage `{part}`. Valid: R0, R1, R1A..R1E, R2..R5, or all.")
            if matches[0] not in out:
                out.append(matches[0])
    return out


def _sample_r1a_doc(rng: random.Random, vocab: dict[str, list[str]]) -> dict[str, Any]:
    """Elementary single-entity / two-entity value binding (`HAS_VALUE`, `HAS_UNIT`)."""
    e1, e2 = rng.sample(list(vocab["fem"]) + list(vocab["masc"]) + list(vocab["n_names"]), 2)
    q1, q2 = str(rng.randint(5, 80)), str(rng.randint(5, 80))
    u = rng.choice(vocab["units"])
    toks = [e1, "has", q1, u, ".", e2, "has", q2, u, "."]
    roles = ["ENTITY", "PRED_SET", "VALUE", "UNIT", "O", "ENTITY", "PRED_SET", "VALUE", "UNIT", "O"]
    sids = [0, 0, 0, 0, 0, 1, 1, 1, 1, 1]
    s_roles = ["FACT_INITIAL", "FACT_INITIAL"]
    edges = [
        (0, 2, "HAS_VALUE"), (2, 3, "HAS_UNIT"), (1, 0, "ARG_OF"),
        (5, 7, "HAS_VALUE"), (7, 8, "HAS_UNIT"), (6, 5, "ARG_OF"),
    ]
    cf_neg = [(0, 7), (5, 2)]
    return {"toks": toks, "roles": roles, "sids": sids, "s_roles": s_roles, "edges": edges, "cf_neg": cf_neg}


def _sample_r1b_doc(rng: random.Random, vocab: dict[str, list[str]]) -> dict[str, Any]:
    """Elementary entity-to-property binding (`HAS_PROPERTY`, `HAS_VALUE`)."""
    e1, e2 = rng.sample(list(vocab["fem"]) + list(vocab["masc"]) + list(vocab["n_names"]), 2)
    p1, p2 = rng.sample(vocab["props"], 2)
    q1 = str(rng.randint(10, 90))
    u = rng.choice(vocab["units"])
    toks = [e1, "stores", p1, "of", q1, u, ".", e2, "tracks", p2, "."]
    roles = ["ENTITY", "PRED_SET", "PROPERTY", "O", "VALUE", "UNIT", "O", "ENTITY", "PRED_SET", "PROPERTY", "O"]
    sids = [0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1]
    s_roles = ["FACT_INITIAL", "FACT_INITIAL"]
    edges = [
        (0, 2, "HAS_PROPERTY"), (0, 4, "HAS_VALUE"), (4, 5, "HAS_UNIT"), (1, 0, "ARG_OF"),
        (7, 9, "HAS_PROPERTY"), (8, 7, "ARG_OF"),
    ]
    cf_neg = [(0, 9), (7, 2), (7, 4)]
    return {"toks": toks, "roles": roles, "sids": sids, "s_roles": s_roles, "edges": edges, "cf_neg": cf_neg}


def _sample_r1c_doc(rng: random.Random, vocab: dict[str, list[str]]) -> dict[str, Any]:
    """Two competing entities with distinct properties & values."""
    e1, e2 = rng.sample(list(vocab["fem"]) + list(vocab["masc"]) + list(vocab["n_names"]), 2)
    p1, p2 = rng.sample(vocab["props"], 2)
    u1, u2 = rng.sample(vocab["units"], 2)
    q1, q2 = str(rng.randint(10, 75)), str(rng.randint(10, 75))
    toks = [e1, "holds", q1, u1, "of", p1, ".", e2, "holds", q2, u2, "of", p2, "."]
    roles = [
        "ENTITY", "PRED_SET", "VALUE", "UNIT", "O", "PROPERTY", "O",
        "ENTITY", "PRED_SET", "VALUE", "UNIT", "O", "PROPERTY", "O",
    ]
    sids = [0] * 7 + [1] * 7
    s_roles = ["FACT_INITIAL", "FACT_INITIAL"]
    edges = [
        (0, 2, "HAS_VALUE"), (2, 3, "HAS_UNIT"), (0, 5, "HAS_PROPERTY"), (1, 0, "ARG_OF"),
        (7, 9, "HAS_VALUE"), (9, 10, "HAS_UNIT"), (7, 12, "HAS_PROPERTY"), (8, 7, "ARG_OF"),
    ]
    cf_neg = [(0, 9), (0, 12), (7, 2), (7, 5)]
    return {"toks": toks, "roles": roles, "sids": sids, "s_roles": s_roles, "edges": edges, "cf_neg": cf_neg}


def calibrated_corruption_logits(
    gold_mat: torch.Tensor,
    corrupted_mat: torch.Tensor,
    natural_logits: torch.Tensor,
    mode: str = "confident_wrong",
    margin_wrong: float = 1.8,
    margin_uncertain: float = 0.35,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Build calibrated initial candidate logits WITHOUT artificial ±5 confidence walls (Section C).

    - Uncorrupted pairs keep the grounder's natural logit scale (anchored softly to `gold_mat`
      so clean edges are realistic, not ±5 saturated walls).
    - Corrupted pairs (`corrupted_mat != gold_mat`):
        * `confident_wrong`: wrong class receives calibrated margin `margin_wrong` (~1.8)
          above the true class — confident enough to be wrong, never an artificial ±5 wall.
        * `uncertain`: true and competing classes have small flat margin `margin_uncertain`
          (~0.35) — high entropy, explicitly distinguishing uncertainty from confident error.
    Returns `(candidate_logits, is_corrupted_mask)`.
    """
    valid = gold_mat != -100
    changed = valid & (corrupted_mat != gold_mat)
    # Start from calibrated natural logits (detached, temperature-normalized to realistic scale)
    nat = natural_logits.detach()
    nat_std = nat.std(dim=-1, keepdim=True).clamp(min=0.5, max=3.0)
    base_cal = (nat / nat_std) * 1.4

    # On uncorrupted valid pairs, softly anchor to gold class at realistic confidence (~2.0)
    safe_gold = gold_mat.clamp(min=0, max=NUM_RELS - 1)
    gold_oh = F.one_hot(safe_gold, num_classes=NUM_RELS).float()
    clean_logits = 0.5 * base_cal + 2.0 * gold_oh

    if not changed.any():
        return clean_logits, changed

    safe_cor = corrupted_mat.clamp(min=0, max=NUM_RELS - 1)
    cor_oh = F.one_hot(safe_cor, num_classes=NUM_RELS).float()
    if mode == "uncertain":
        # High-entropy / uncertain candidate: nearly tied between corrupted & true/none
        cor_logits = 0.25 * base_cal + margin_uncertain * cor_oh + (margin_uncertain * 0.85) * gold_oh
    else:
        # Confident-but-wrong calibrated candidate (margin ~1.8, NOT ±5!)
        cor_logits = 0.35 * base_cal + margin_wrong * cor_oh - 0.4 * gold_oh

    out = torch.where(changed.unsqueeze(-1), cor_logits, clean_logits)
    return out, changed


def apply_stage_corruption_074r5(
    gold_rel_mat: torch.Tensor,
    doc: dict[str, Any],
    stage_name: str,
    rng: random.Random,
) -> tuple[torch.Tensor, list[str], str]:
    """Apply stage-specific corruption and select calibrated mode (`clean`, `confident_wrong`, `uncertain`)."""
    pol = STAGE_POLICY_074R5[stage_name]
    lvl = int(doc.get("corruption_level", 0))
    allowed = pol["allowed_corruptions"]
    if lvl <= 0 or not allowed:
        return gold_rel_mat.clone(), [], "clean"
    cm, applied = corr74.apply_controlled_corruption(
        gold_rel_mat, doc, rng, num_corruptions=lvl, allowed_types=allowed
    )
    mode = "uncertain" if (rng.random() < float(pol["uncertain_ratio"])) else "confident_wrong"
    return cm, applied, mode


def build_recovery_dataset_074r5(
    seed: int = 74501,
    n_train: int = 400,
    n_dev: int = 80,
    n_exam: int = 80,
    n_transfer: int = 80,
) -> dict[str, dict[str, list[dict[str, Any]]]]:
    """Build strictly disjoint train/dev/exam/transfer datasets for R0, R1A..R1E, R2..R5."""
    rng = random.Random(seed)
    counts = {"train": n_train, "dev": n_dev, "exam": n_exam, "transfer": n_transfer}
    data: dict[str, dict[str, list[dict[str, Any]]]] = {st: {} for st in RECOVERY_STAGES_074R5}

    for st_name in RECOVERY_STAGES_074R5:
        pol = STAGE_POLICY_074R5[st_name]
        lo_c, hi_c = pol["num_corruptions"]
        clean_ratio = float(pol["clean_ratio"])
        for sp, cnt in counts.items():
            vocab = tr73b.VOCABS_073B[sp]
            rows: list[dict[str, Any]] = []
            for k in range(cnt):
                if st_name == "R1A_entity_to_value":
                    doc = _sample_r1a_doc(rng, vocab)
                elif st_name == "R1B_entity_to_property":
                    doc = _sample_r1b_doc(rng, vocab)
                elif st_name == "R1C_competing_entities":
                    doc = _sample_r1c_doc(rng, vocab)
                elif st_name == "R1D_cross_sentence_identity":
                    doc = tr73b.sample_stage_doc(rng, vocab, 3)
                elif st_name == "R1E_pronominal_identity":
                    doc = tr73b.sample_stage_doc(rng, vocab, 4)
                elif st_name == "R5_unseen_structure_transfer":
                    doc = cur74r3.sample_unseen_structure_doc_074r3(rng, vocab)
                elif st_name == "R3_interacting_compositional" and k % 8 == 0:
                    doc = corr74.sample_ambiguous_doc(rng, vocab)
                else:
                    base_stage = rng.choice([2, 3, 4, 5])
                    doc = tr73b.sample_stage_doc(rng, vocab, base_stage)

                is_clean = (hi_c == 0) or (rng.random() < clean_ratio)
                doc["corruption_level"] = 0 if is_clean else rng.randint(lo_c, hi_c)
                doc["stage_name"] = st_name
                rows.append(doc)
            data[st_name][sp] = rows
    return data
