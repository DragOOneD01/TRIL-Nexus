"""NEXUS-074R1: Progressive 7-Stage Semantic Graph Recovery Curriculum (R0..R6).

Stages:
  - R0_preserve_clean_graphs:       Preservation of correct semantic graphs (0% corruption).
  - R1_single_entity_identity:      Single entity identity & cross-sentence coreference recovery.
  - R2_typed_relation_binding:      Typed relationship & argument binding recovery (prop/val/arg).
  - R3_missing_and_spurious:        Missing & spurious relationship recovery.
  - R4_interacting_compositional:   Interacting compositional errors + ambiguous inputs.
  - R5_autonomous_real_errors:      Autonomous recovery of actual grounder prediction errors.
  - R6_unseen_structure_generalization: Unseen semantic structures & linguistic formulations.

Key methodology invariants:
  - Lexical dropout and random feedback noise are DISABLED during elementary recovery (R0..R3)
    and introduced gently only after elementary recovery is demonstrated (R4..R6).
  - Isolated real grounder errors are gradually incorporated from earliest applicable stages (R1+).
  - Strictly disjoint train/dev/exam/transfer vocabularies; zero Elvar/Factory/Aquatic leakage.
"""
from __future__ import annotations

import random
from typing import Any

import torch

import nexus071r4_relational_grounder as r4
import nexus073b_identity_trainer as tr73b
import nexus074_corruption_curriculum as corr74

RECOVERY_STAGES_074R1 = [
    "R0_preserve_clean_graphs",
    "R1_single_entity_identity",
    "R2_typed_relation_binding",
    "R3_missing_and_spurious",
    "R4_interacting_compositional",
    "R5_autonomous_real_errors",
    "R6_unseen_structure_generalization",
]

STAGE_POLICY_074R1: dict[str, dict[str, Any]] = {
    "R0_preserve_clean_graphs": {
        "allowed_corruptions": [],
        "num_corruptions": (0, 0),
        "clean_ratio": 1.0,
        "lex_drop_prob": 0.0,
        "fb_noise_prob": 0.0,
        "real_error_mix": 0.0,
    },
    "R1_single_entity_identity": {
        "allowed_corruptions": ["ENTITY_IDENTITY", "CROSS_SENTENCE_IDENTITY"],
        "num_corruptions": (1, 1),
        "clean_ratio": 0.25,
        "lex_drop_prob": 0.0,
        "fb_noise_prob": 0.0,
        "real_error_mix": 0.10,
    },
    "R2_typed_relation_binding": {
        "allowed_corruptions": ["ENTITY_PROPERTY", "ENTITY_VALUE", "PREDICATE_ARGUMENT"],
        "num_corruptions": (1, 1),
        "clean_ratio": 0.25,
        "lex_drop_prob": 0.0,
        "fb_noise_prob": 0.0,
        "real_error_mix": 0.15,
    },
    "R3_missing_and_spurious": {
        "allowed_corruptions": ["MISSING_RELATION", "SPURIOUS_RELATION"],
        "num_corruptions": (1, 1),
        "clean_ratio": 0.25,
        "lex_drop_prob": 0.0,
        "fb_noise_prob": 0.0,
        "real_error_mix": 0.20,
    },
    "R4_interacting_compositional": {
        "allowed_corruptions": list(corr74.CORRUPTION_TYPES),
        "num_corruptions": (2, 3),
        "clean_ratio": 0.25,
        "lex_drop_prob": 0.05,
        "fb_noise_prob": 0.05,
        "real_error_mix": 0.35,
    },
    "R5_autonomous_real_errors": {
        "allowed_corruptions": list(corr74.CORRUPTION_TYPES),
        "num_corruptions": (1, 2),
        "clean_ratio": 0.20,
        "lex_drop_prob": 0.05,
        "fb_noise_prob": 0.05,
        "real_error_mix": 1.0,
    },
    "R6_unseen_structure_generalization": {
        "allowed_corruptions": list(corr74.CORRUPTION_TYPES),
        "num_corruptions": (1, 3),
        "clean_ratio": 0.25,
        "lex_drop_prob": 0.05,
        "fb_noise_prob": 0.05,
        "real_error_mix": 0.50,
    },
}


def parse_r1_stages(spec: str) -> list[str]:
    """Parse `--stages R0,R1` or `all` into ordered `RECOVERY_STAGES_074R1` names."""
    s = spec.strip().lower()
    if s in ("all", "*"):
        return list(RECOVERY_STAGES_074R1)
    by_short = {f"r{i}": name for i, name in enumerate(RECOVERY_STAGES_074R1)}
    out: list[str] = []
    for part in s.split(","):
        p = part.strip().lower()
        if not p:
            continue
        if p in by_short:
            out.append(by_short[p])
        else:
            matches = [n for n in RECOVERY_STAGES_074R1 if n.lower() == p]
            if not matches:
                raise ValueError(f"Unknown stage `{part}`. Valid: R0..R6 or all.")
            out.append(matches[0])
    return out


def sample_unseen_structure_doc(rng: random.Random, vocab: dict[str, list[str]]) -> dict[str, Any]:
    """Generate structurally distinct multi-clause formulations for R6 transfer/generalization."""
    entity_pool = list(vocab["fem"]) + list(vocab["masc"]) + list(vocab["n_names"])
    e1, e2, e3 = rng.sample(entity_pool, 3)
    prop = rng.choice(vocab["props"])
    prop2 = rng.choice(vocab["props"])
    unit = rng.choice(vocab["units"])
    q1 = str(rng.randint(15, 95))
    q2 = str(rng.randint(10, 60))
    q3 = str(rng.randint(5, 25))
    thr = str(rng.randint(40, 120))

    # Reversed / nested / comparative formulations not seen in R0..R5 templates
    pattern = rng.choice([0, 1])
    if pattern == 0:
        # Passive/fronted quantity + cross-sentence coreference + conditional threshold
        toks = [
            "Initially", ",", q1, unit, "of", prop, "belong", "to", e1, ".",
            "Meanwhile", ",", e2, "maintains", q2, unit, "of", prop2, ".",
            "Whenever", e1, "exceeds", thr, unit, ",", e3, "receives", q3, unit, "from", e1, ".",
        ]
        roles = [
            "O", "O", "QUANTITY", "UNIT", "O", "PROPERTY", "PREDICATE", "O", "ENTITY", "O",
            "O", "O", "ENTITY", "PREDICATE", "QUANTITY", "UNIT", "O", "PROPERTY", "O",
            "CONDITION", "ENTITY", "PREDICATE", "QUANTITY", "UNIT", "O", "ENTITY", "PREDICATE", "QUANTITY", "UNIT", "O", "ENTITY", "O",
        ]
        sids = [0] * 10 + [1] * 9 + [2] * 13
        sroles = ["STATE", "STATE", "CONDITION"]
        rels = [
            (8, 2, "HAS_QTY"), (8, 5, "HAS_PROP"), (2, 3, "UNIT_OF"),
            (12, 14, "HAS_QTY"), (12, 17, "HAS_PROP"), (14, 15, "UNIT_OF"),
            (20, 8, "COREF_OF"), (21, 20, "SUBJECT_OF"), (21, 22, "OBJECT_OF"),
            (26, 25, "SUBJECT_OF"), (26, 27, "OBJECT_OF"), (27, 28, "UNIT_OF"),
            (30, 8, "COREF_OF"), (26, 21, "COND_THEN"),
        ]
    else:
        # Three-entity transfer chain with gender-consistent pronoun & property contrast
        pron = "She" if e1 in vocab["fem"] else ("He" if e1 in vocab["masc"] else "It")
        toks = [
            "Between", e1, "and", e2, ",", e1, "holds", q1, unit, "of", prop, "while", e2, "holds", q2, unit, ".",
            pron, "transfers", q3, unit, "to", e3, ".",
        ]
        roles = [
            "O", "ENTITY", "O", "ENTITY", "O", "ENTITY", "PREDICATE", "QUANTITY", "UNIT", "O", "PROPERTY",
            "O", "ENTITY", "PREDICATE", "QUANTITY", "UNIT", "O",
            "PRONOUN", "PREDICATE", "QUANTITY", "UNIT", "O", "ENTITY", "O",
        ]
        sids = [0] * 17 + [1] * 7
        sroles = ["STATE", "ACTION"]
        rels = [
            (5, 1, "COREF_OF"), (5, 7, "HAS_QTY"), (5, 10, "HAS_PROP"), (7, 8, "UNIT_OF"),
            (12, 3, "COREF_OF"), (12, 14, "HAS_QTY"), (14, 15, "UNIT_OF"),
            (17, 1, "COREF_OF"), (18, 17, "SUBJECT_OF"), (18, 19, "OBJECT_OF"), (19, 20, "UNIT_OF"),
        ]
    return {
        "toks": toks,
        "roles": roles,
        "sids": sids,
        "sroles": sroles,
        "rels": rels,
        "is_ambiguous": False,
        "is_unseen_structure": True,
    }


def apply_stage_corruption(
    gold_rel_mat: torch.Tensor,
    doc: dict[str, Any],
    stage_name: str,
    rng: random.Random,
) -> tuple[torch.Tensor, list[str]]:
    """Apply corruption strictly constrained to `stage_name`'s allowed corruption family."""
    pol = STAGE_POLICY_074R1[stage_name]
    lvl = int(doc.get("corruption_level", 0))
    allowed = pol["allowed_corruptions"]
    if lvl <= 0 or not allowed:
        return gold_rel_mat.clone(), []
    return corr74.apply_controlled_corruption(
        gold_rel_mat, doc, rng, num_corruptions=lvl, allowed_types=allowed
    )


def build_recovery_dataset_074r1(
    seed: int = 74101,
    n_train: int = 480,
    n_dev: int = 80,
    n_exam: int = 80,
    n_transfer: int = 80,
) -> dict[str, dict[str, list[dict[str, Any]]]]:
    """Build strictly disjoint train/dev/exam/transfer datasets for R0..R6."""
    rng = random.Random(seed)
    counts = {"train": n_train, "dev": n_dev, "exam": n_exam, "transfer": n_transfer}
    data: dict[str, dict[str, list[dict[str, Any]]]] = {st: {} for st in RECOVERY_STAGES_074R1}

    for st_name in RECOVERY_STAGES_074R1:
        pol = STAGE_POLICY_074R1[st_name]
        lo_c, hi_c = pol["num_corruptions"]
        clean_ratio = float(pol["clean_ratio"])
        for sp, cnt in counts.items():
            vocab = tr73b.VOCABS_073B[sp]
            rows: list[dict[str, Any]] = []
            for k in range(cnt):
                if st_name == "R6_unseen_structure_generalization":
                    doc = sample_unseen_structure_doc(rng, vocab)
                elif st_name == "R4_interacting_compositional" and k % 8 == 0:
                    doc = corr74.sample_ambiguous_doc(rng, vocab)
                else:
                    if st_name == "R1_single_entity_identity":
                        base_stage = rng.choice([3, 4])
                    elif st_name == "R2_typed_relation_binding":
                        base_stage = rng.choice([2, 5])
                    else:
                        base_stage = rng.choice([2, 3, 4, 5])
                    doc = tr73b.sample_stage_doc(rng, vocab, base_stage)
                    doc["is_ambiguous"] = False
                    doc["is_unseen_structure"] = False

                is_clean = (hi_c == 0) or (rng.random() < clean_ratio)
                doc["corruption_level"] = 0 if is_clean else rng.randint(lo_c, hi_c)
                doc["stage_name"] = st_name
                rows.append(doc)
            data[st_name][sp] = rows
    return data
