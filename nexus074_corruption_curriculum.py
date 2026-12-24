"""NEXUS-074A: Progressive Semantic Corruption Curriculum (Phase B).

Generates complete semantic graphs and controlled corruptions across all 8 required corruption types:
  1. ENTITY_IDENTITY          : reassigns entity-bearing edge to a wrong entity.
  2. ENTITY_PROPERTY          : detaches or mis-attaches `HAS_PROPERTY` to wrong entity.
  3. ENTITY_VALUE             : swaps `HAS_VALUE` onto a wrong numeric value / entity.
  4. PREDICATE_ARGUMENT       : corrupts `ARG_OF` target to a wrong token/predicate.
  5. CROSS_SENTENCE_IDENTITY  : corrupts a cross-sentence `COREF_OF` edge to a wrong antecedent.
  6. MISSING_RELATION         : drops gold edge(s) (`-> NONE`).
  7. SPURIOUS_RELATION        : injects false non-NONE edge(s) on `NONE` pairs.
  8. CONFLICTING_RELATION     : injects a second conflicting `COREF_OF` or `HAS_VALUE` on the same head.

Includes:
  - Clean graphs (0 corruptions) that MUST remain unchanged (tests regression rate).
  - Ambiguous inputs where preserving uncertainty (no invented edge) is the correct behavior.
  - 4 progressive stages (`R1_single`, `R2_dual_interacting`, `R3_multi_and_ambiguous`, `R4_real_grounder_errors`).
  - Strictly disjoint `train / dev / exam / transfer` vocabularies (ZERO Elvar/Factory/Aquatic leakage).
"""
from __future__ import annotations

import random
from typing import Any

import torch

import nexus071r4_relational_grounder as r4
import nexus073b_identity_trainer as tr73b

REL2ID = r4.REL2ID
REL_TYPES = r4.REL_TYPES

CORRUPTION_TYPES: tuple[str, ...] = (
    "ENTITY_IDENTITY",
    "ENTITY_PROPERTY",
    "ENTITY_VALUE",
    "PREDICATE_ARGUMENT",
    "CROSS_SENTENCE_IDENTITY",
    "MISSING_RELATION",
    "SPURIOUS_RELATION",
    "CONFLICTING_RELATION",
)

RECOVERY_STAGES: tuple[str, ...] = (
    "R1_single_corruption",
    "R2_dual_interacting",
    "R3_multi_and_ambiguous",
    "R4_real_grounder_errors",
)

STAGE_ALIASES_074: dict[str, int] = {
    "R1": 1, "1": 1, "R1_SINGLE_CORRUPTION": 1,
    "R2": 2, "2": 2, "R2_DUAL_INTERACTING": 2,
    "R3": 3, "3": 3, "R3_MULTI_AND_AMBIGUOUS": 3,
    "R4": 4, "4": 4, "R4_REAL_GROUNDER_ERRORS": 4,
}


def parse_recovery_stages(spec: str) -> list[int]:
    raw = spec.strip().upper()
    if raw in ("ALL", "*"):
        return [1, 2, 3, 4]
    out: list[int] = []
    for tok in raw.split(","):
        t = tok.strip()
        if not t:
            continue
        if t not in STAGE_ALIASES_074:
            raise ValueError(f"Unknown recovery stage `{t}`. Use R1..R4 or `all`.")
        idx = STAGE_ALIASES_074[t]
        if idx not in out:
            out.append(idx)
    if not out:
        raise ValueError("Empty stage selection.")
    return sorted(out)


def sample_ambiguous_doc(rng: random.Random, vocab: dict[str, Any]) -> dict[str, Any]:
    """Ambiguous reference input where two same-gender entities share a pronoun: correct behavior is NO invented COREF_OF."""
    toks: list[str] = []
    roles: list[str] = []
    sids: list[int] = []
    s_roles: list[str] = []
    edges: list[tuple[int, int, str]] = []
    cf_neg: list[tuple[int, int]] = []

    f1, f2 = rng.sample(vocab["fem"], 2)
    u1 = rng.choice(vocab["units"])
    v1, v2, vd = str(rng.randint(10, 50)), str(rng.randint(10, 50)), str(rng.randint(2, 9))
    s0 = r4._add_sent(toks, roles, sids, s_roles, [
        (f1, "ENTITY"), ("owns", "PRED_SET"), (v1, "VALUE"), (u1, "UNIT"), (".", "O"),
    ], "FACT_INITIAL")
    s1 = r4._add_sent(toks, roles, sids, s_roles, [
        (f2, "ENTITY"), ("owns", "PRED_SET"), (v2, "VALUE"), (u1, "UNIT"), (".", "O"),
    ], "FACT_INITIAL")
    s2 = r4._add_sent(toks, roles, sids, s_roles, [
        ("She", "ENTITY"), ("loses", "PRED_SUB"), (vd, "VALUE"), (u1, "UNIT"), (".", "O"),
    ], "TRANSITION_EVENT")
    edges.extend([
        (s0 + 0, s0 + 2, "HAS_VALUE"), (s0 + 2, s0 + 3, "HAS_UNIT"),
        (s1 + 0, s1 + 2, "HAS_VALUE"), (s1 + 2, s1 + 3, "HAS_UNIT"),
        (s2 + 0, s2 + 1, "ARG_OF"), (s2 + 2, s2 + 1, "ARG_OF"), (s2 + 2, s2 + 3, "HAS_UNIT"),
    ])
    # Both `She -> f1` and `She -> f2` are ambiguous -> MUST NOT invent either `COREF_OF`!
    cf_neg.extend([(s2 + 0, s0 + 0), (s2 + 0, s1 + 0)])
    return {
        "toks": toks, "roles": roles, "sids": sids, "s_roles": s_roles,
        "edges": edges, "cf_neg": cf_neg, "is_ambiguous": True,
    }


def apply_controlled_corruption(
    gold_mat: torch.Tensor,
    doc: dict[str, Any],
    rng: random.Random,
    num_corruptions: int,
    allowed_types: tuple[str, ...] = CORRUPTION_TYPES,
) -> tuple[torch.Tensor, list[str]]:
    """Corrupt a gold `[T, T]` relation matrix in-place copy with `num_corruptions` typed semantic corruptions."""
    corrupted = gold_mat.clone()
    T = corrupted.size(0)
    applied: list[str] = []
    if num_corruptions <= 0 or T < 3:
        return corrupted, applied

    toks = doc["toks"][:T]
    roles = doc["roles"][:T]
    sids = doc["sids"][:T]
    ent_idxs = [i for i in range(T) if roles[i] == "ENTITY" and toks[i] != "[SEP]"]
    val_idxs = [i for i in range(T) if roles[i] == "VALUE"]
    prop_idxs = [i for i in range(T) if roles[i] == "PROPERTY"]
    pred_idxs = [i for i in range(T) if roles[i].startswith("PRED_")]
    valid_idxs = [i for i in range(T) if toks[i] != "[SEP]"]

    gold_nonzero = [(int(i), int(j), int(corrupted[i, j].item())) for i in range(T) for j in range(T) if corrupted[i, j].item() > 0]

    for _ in range(num_corruptions):
        ctype = rng.choice(allowed_types)
        did = False

        if ctype == "ENTITY_IDENTITY" and len(ent_idxs) >= 2:
            cands = [(i, j, r) for (i, j, r) in gold_nonzero if i in ent_idxs and r in (REL2ID["HAS_VALUE"], REL2ID["HAS_PROPERTY"], REL2ID["COREF_OF"])]
            if cands:
                hi, di, r = rng.choice(cands)
                others = [e for e in ent_idxs if e != hi and e != di]
                if others:
                    corrupted[hi, di] = 0
                    corrupted[rng.choice(others), di] = r
                    did = True

        elif ctype == "ENTITY_PROPERTY" and prop_idxs and ent_idxs:
            cands = [(i, j, r) for (i, j, r) in gold_nonzero if r == REL2ID["HAS_PROPERTY"]]
            if cands:
                hi, di, _ = rng.choice(cands)
                corrupted[hi, di] = 0
                others = [e for e in ent_idxs if e != hi]
                if others:
                    corrupted[rng.choice(others), di] = REL2ID["HAS_PROPERTY"]
                did = True

        elif ctype == "ENTITY_VALUE" and len(val_idxs) >= 2 and ent_idxs:
            cands = [(i, j, r) for (i, j, r) in gold_nonzero if r == REL2ID["HAS_VALUE"]]
            if cands:
                hi, di, _ = rng.choice(cands)
                others = [v for v in val_idxs if v != di]
                if others:
                    corrupted[hi, di] = 0
                    corrupted[hi, rng.choice(others)] = REL2ID["HAS_VALUE"]
                    did = True

        elif ctype == "PREDICATE_ARGUMENT" and pred_idxs:
            cands = [(i, j, r) for (i, j, r) in gold_nonzero if r == REL2ID["ARG_OF"]]
            if cands:
                hi, di, _ = rng.choice(cands)
                others = [x for x in valid_idxs if x != hi and x != di]
                if others:
                    corrupted[hi, di] = 0
                    corrupted[rng.choice(others), di] = REL2ID["ARG_OF"]
                    did = True

        elif ctype == "CROSS_SENTENCE_IDENTITY" and len(ent_idxs) >= 2:
            cands = [(i, j, r) for (i, j, r) in gold_nonzero if r == REL2ID["COREF_OF"] and sids[i] != sids[j]]
            if cands:
                hi, di, _ = rng.choice(cands)
                others = [e for e in ent_idxs if e != di and e != hi]
                if others:
                    corrupted[hi, di] = 0
                    corrupted[hi, rng.choice(others)] = REL2ID["COREF_OF"]
                    did = True

        elif ctype == "MISSING_RELATION" and gold_nonzero:
            hi, di, _ = rng.choice(gold_nonzero)
            corrupted[hi, di] = 0
            did = True

        elif ctype == "SPURIOUS_RELATION" and len(valid_idxs) >= 2:
            for _try in range(8):
                hi, di = rng.sample(valid_idxs, 2)
                if corrupted[hi, di].item() == 0:
                    corrupted[hi, di] = rng.randint(1, len(REL_TYPES) - 1)
                    did = True
                    break

        elif ctype == "CONFLICTING_RELATION" and len(ent_idxs) >= 2:
            cands = [(i, j, r) for (i, j, r) in gold_nonzero if r in (REL2ID["COREF_OF"], REL2ID["HAS_VALUE"])]
            if cands:
                hi, di, r = rng.choice(cands)
                pool = ent_idxs if r == REL2ID["COREF_OF"] else (val_idxs or valid_idxs)
                others = [x for x in pool if x != di and x != hi]
                if others:
                    corrupted[hi, rng.choice(others)] = r
                    did = True

        if not did and gold_nonzero:
            # Fallback to MISSING_RELATION if specific subtype wasn't present in this short doc
            hi, di, _ = rng.choice(gold_nonzero)
            corrupted[hi, di] = 0
            ctype = "MISSING_RELATION"
        applied.append(ctype)

    return corrupted, applied


def build_recovery_dataset(
    seed: int = 74001,
    n_train: int = 640,
    n_dev: int = 80,
    n_exam: int = 80,
    n_transfer: int = 80,
) -> dict[str, dict[str, list[dict[str, Any]]]]:
    """Build strictly disjoint train/dev/exam/transfer datasets for recovery stages R1..R4."""
    rng = random.Random(seed)
    counts = {"train": n_train, "dev": n_dev, "exam": n_exam, "transfer": n_transfer}
    data: dict[str, dict[str, list[dict[str, Any]]]] = {st: {} for st in RECOVERY_STAGES}

    for st_idx, st_name in enumerate(RECOVERY_STAGES, 1):
        for sp, cnt in counts.items():
            vocab = tr73b.VOCABS_073B[sp]
            rows: list[dict[str, Any]] = []
            for k in range(cnt):
                if st_idx >= 3 and k % 8 == 0:
                    doc = sample_ambiguous_doc(rng, vocab)
                    doc["corruption_level"] = 1 if (k % 16 == 0) else 0
                else:
                    # Sample across S2..S5 complete semantic graphs
                    base_stage = rng.choice([2, 3, 4, 5]) if st_idx >= 2 else rng.choice([2, 3, 4])
                    doc = tr73b.sample_stage_doc(rng, vocab, base_stage)
                    doc["is_ambiguous"] = False
                    # Include ~25% clean graphs that MUST remain unchanged!
                    if k % 4 == 0:
                        doc["corruption_level"] = 0
                    elif st_idx == 1:
                        doc["corruption_level"] = 1
                    elif st_idx == 2:
                        doc["corruption_level"] = 2
                    else:
                        doc["corruption_level"] = rng.choice([2, 3])
                rows.append(doc)
            data[st_name][sp] = rows
    return data
