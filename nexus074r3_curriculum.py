"""NEXUS-074R3: Progressive 7-Stage Curriculum (fixes R6 schema to match `r4._collate_docs`).

Preserves `nexus074r1_curriculum.py` untouched and fixes `sample_unseen_structure_doc`
to emit the exact required keys: `toks, roles, sids, s_roles, edges, cf_neg`.
"""
from __future__ import annotations

import random
from typing import Any

import nexus073b_identity_trainer as tr73b
import nexus074_corruption_curriculum as corr74
import nexus074r1_curriculum as cur74r1

RECOVERY_STAGES_074R3 = cur74r1.RECOVERY_STAGES_074R1
STAGE_POLICY_074R3 = cur74r1.STAGE_POLICY_074R1
parse_r3_stages = cur74r1.parse_r1_stages
apply_stage_corruption = cur74r1.apply_stage_corruption


def sample_unseen_structure_doc_074r3(rng: random.Random, vocab: dict[str, list[str]]) -> dict[str, Any]:
    """Generate structurally distinct multi-clause formulations for R6 with exact `r4._collate_docs` schema."""
    entity_pool = list(vocab["fem"]) + list(vocab["masc"]) + list(vocab["n_names"])
    e1, e2, e3 = rng.sample(entity_pool, 3)
    prop = rng.choice(vocab["props"])
    prop2 = rng.choice(vocab["props"])
    unit = rng.choice(vocab["units"])
    q1 = str(rng.randint(15, 95))
    q2 = str(rng.randint(10, 60))
    q3 = str(rng.randint(5, 25))
    thr = str(rng.randint(40, 120))

    pattern = rng.choice([0, 1])
    if pattern == 0:
        toks = [
            "Initially", ",", q1, unit, "of", prop, "belong", "to", e1, ".",
            "Meanwhile", ",", e2, "maintains", q2, unit, "of", prop2, ".",
            "Whenever", e1, "exceeds", thr, unit, ",", e3, "receives", q3, unit, "from", e1, ".",
        ]
        roles = [
            "TEMP_MARKER", "O", "VALUE", "UNIT", "O", "PROPERTY", "PRED_SET", "O", "ENTITY", "O",
            "O", "O", "ENTITY", "PRED_SET", "VALUE", "UNIT", "O", "PROPERTY", "O",
            "COND_MARKER", "ENTITY", "PRED_SET", "VALUE", "UNIT", "O", "ENTITY", "PRED_ADD", "VALUE", "UNIT", "O", "ENTITY", "O",
        ]
        sids = [0] * 10 + [1] * 9 + [2] * 13
        s_roles = ["FACT_INITIAL", "FACT_INITIAL", "CONDITIONAL_RULE"]
        edges = [
            (8, 2, "HAS_VALUE"), (8, 5, "HAS_PROPERTY"), (2, 3, "HAS_UNIT"), (6, 8, "ARG_OF"),
            (12, 14, "HAS_VALUE"), (12, 17, "HAS_PROPERTY"), (14, 15, "HAS_UNIT"), (13, 12, "ARG_OF"),
            (20, 8, "COREF_OF"), (21, 20, "ARG_OF"), (21, 22, "HAS_VALUE"), (22, 23, "HAS_UNIT"),
            (26, 25, "ARG_OF"), (26, 27, "HAS_VALUE"), (27, 28, "HAS_UNIT"),
            (30, 8, "COREF_OF"), (26, 21, "COND_TO"),
        ]
        cf_neg = [(12, 2), (8, 14), (20, 12), (25, 2)]
    else:
        pron = "She" if e1 in vocab["fem"] else ("He" if e1 in vocab["masc"] else "It")
        toks = [
            "Between", e1, "and", e2, ",", e1, "holds", q1, unit, "of", prop, "while", e2, "holds", q2, unit, ".",
            pron, "transfers", q3, unit, "to", e3, ".",
        ]
        roles = [
            "O", "ENTITY", "O", "ENTITY", "O", "ENTITY", "PRED_SET", "VALUE", "UNIT", "O", "PROPERTY",
            "O", "ENTITY", "PRED_SET", "VALUE", "UNIT", "O",
            "ENTITY", "PRED_SUB", "VALUE", "UNIT", "O", "ENTITY", "O",
        ]
        sids = [0] * 17 + [1] * 7
        s_roles = ["FACT_INITIAL", "TRANSITION_EVENT"]
        edges = [
            (5, 1, "COREF_OF"), (5, 7, "HAS_VALUE"), (5, 10, "HAS_PROPERTY"), (7, 8, "HAS_UNIT"), (6, 5, "ARG_OF"),
            (12, 3, "COREF_OF"), (12, 14, "HAS_VALUE"), (14, 15, "HAS_UNIT"), (13, 12, "ARG_OF"),
            (17, 1, "COREF_OF"), (18, 17, "ARG_OF"), (18, 19, "HAS_VALUE"), (19, 20, "HAS_UNIT"),
        ]
        cf_neg = [(12, 7), (5, 14), (17, 3), (22, 7)]
    return {
        "toks": toks,
        "roles": roles,
        "sids": sids,
        "s_roles": s_roles,
        "edges": edges,
        "cf_neg": cf_neg,
        "is_ambiguous": False,
        "is_unseen_structure": True,
    }


def build_recovery_dataset_074r3(
    seed: int = 74101,
    n_train: int = 480,
    n_dev: int = 80,
    n_exam: int = 80,
    n_transfer: int = 80,
) -> dict[str, dict[str, list[dict[str, Any]]]]:
    """Build strictly disjoint train/dev/exam/transfer datasets for R0..R6."""
    rng = random.Random(seed)
    counts = {"train": n_train, "dev": n_dev, "exam": n_exam, "transfer": n_transfer}
    data: dict[str, dict[str, list[dict[str, Any]]]] = {st: {} for st in RECOVERY_STAGES_074R3}

    for st_name in RECOVERY_STAGES_074R3:
        pol = STAGE_POLICY_074R3[st_name]
        lo_c, hi_c = pol["num_corruptions"]
        clean_ratio = float(pol["clean_ratio"])
        for sp, cnt in counts.items():
            vocab = tr73b.VOCABS_073B[sp]
            rows: list[dict[str, Any]] = []
            for k in range(cnt):
                if st_name == "R6_unseen_structure_generalization":
                    doc = sample_unseen_structure_doc_074r3(rng, vocab)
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
