"""NEXUS-071R4R2B: Intensive English Academy Training with Native 1-Bit Growth Consolidation & Promotion.

Trains `NativeGrowthRelationalGrounder` (`nexus/growth/model.py` `GrowingLinear` 1-bit STE Plastic +
Packed `uint8` Consolidated) through 6 progressive Intensive English Lessons:
  L1_basic_svo_possessive        : Active SVO, possessive `'s`, prepositional `of/inside`, entity-prop-val-unit.
  L2_passive_multi_entity        : Passive voice (`15 liters are drained from...`), dual/multi-entity clauses.
  L3_quantifiers_fractions_temp  : Cardinality (`each`), fractions/percentages (`half/quarter/25%`), temporal scope.
  L4_negation_and_conditionals   : Negation scope (`does not/never/fails to/none`), `if/whenever/unless/only if`.
  L5_cross_sentence_coreference  : Multi-sentence entity chains (`It/its/that unit/the same X`) over 3-5 sentences.
  L6_epistemic_contradictions    : Actual vs reported state (`REPORTS_STATE`), contradictory observations & objectives.

Authentic TRIL Academy + Growth Consolidation Protocol:
  - Strictly disjoint vocabularies across `train / dev / exam / transfer` (ZERO Elvar/Factory/Aquatic leakage!).
  - Error-driven batch ordering, retention floors across ALL prior lessons, automatic rollback + `lr *= 0.5`.
  - After each mastered/safe lesson: `model.consolidate()` packs the learned `Plastic` branch into frozen
    1-bit `Consolidated` buffers, saves `<lesson>_consolidated.pt` atomically with SHA-256, and calls
    `model.grow()` to attach a fresh `Plastic(initial_gate=0)` branch for the next lesson!
  - Independent `Exam + Unseen-Transfer` gate promotes `selected.pt` ONLY when all gates pass.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import random
import time
from typing import Any

import torch
import torch.nn.functional as F

import nexus071r4_relational_grounder as r4
import nexus071r4r1_academy_trainer as ac1
import nexus071r4r2_growth_grounder as g2

ROOT = Path(__file__).resolve().parent
DEFAULT_RUN_DIR = g2.DEFAULT_RUN_DIR

INTENSIVE_LESSONS: tuple[str, ...] = (
    "L1_basic_svo_possessive",
    "L2_passive_multi_entity",
    "L3_quantifiers_fractions_temp",
    "L4_negation_and_conditionals",
    "L5_cross_sentence_coreference",
    "L6_epistemic_contradictions",
)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _snapshot(model: torch.nn.Module) -> dict[str, torch.Tensor]:
    return {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}


def _save_atomic_growth_ckpt(
    path: Path,
    model: g2.NativeGrowthRelationalGrounder,
    lesson: str,
    mastered: bool,
    metrics: dict[str, float],
    updates: int,
) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    torch.save({
        "stage": "NEXUS-071R4R2-GROWTH-ACADEMY",
        "lesson": lesson,
        "mastered": mastered,
        "updates": updates,
        "metrics": metrics,
        "topology": model.topology(),
        "model_cfg": {
            "width": model.width,
            "heads": model.heads,
            "layers1": model.layers1,
            "layers2": model.layers2,
            "ff_mult": model.ff_mult,
            "rank": model.rank,
        },
        "token_roles": g2.TOKEN_ROLES,
        "sent_roles": g2.SENT_ROLES,
        "rel_types": g2.REL_TYPES,
        "state_dict": _snapshot(model),
    }, tmp)
    os.replace(tmp, path)
    return _sha256_file(path)


def _sample_intensive_english_doc(rng: random.Random, vocab: dict[str, Any], lesson: str) -> dict[str, Any]:
    """Generate diverse, natural English relational documents across 6 progressive grammatical lessons."""
    toks: list[str] = []
    roles: list[str] = []
    sids: list[int] = []
    s_roles: list[str] = []
    edges: list[tuple[int, int, str]] = []

    e1, e2 = rng.sample(vocab["entities"], 2)
    n1, n2 = rng.sample(vocab["names"], 2)
    p1, p2 = rng.sample(vocab["props"], 2)
    u1, u2 = rng.sample(vocab["units"], 2)
    v1 = str(rng.choice([24, 36, 48, 60, 80, 100, 120, 150, 180, 240, 320]))
    v2 = str(rng.choice([15, 30, 45, 70, 90, 110, 140]))
    vd = str(rng.choice([4, 6, 8, 10, 12, 15, 20, 25]))
    vthr = str(rng.choice([25, 40, 55, 75, 95, 130]))
    vhor = str(rng.choice([2, 3, 4, 5, 6, 7]))
    per = rng.choice(vocab["periods"])
    add_v = rng.choice(vocab["add_verbs"])
    sub_v = rng.choice(vocab["sub_verbs"])
    obs_a = rng.choice(vocab["obs_agents"])
    obs_v = rng.choice(vocab["obs_verbs"])

    # --- L1: Active SVO, Possessive `'s`, Prepositional `Inside / Of` ---
    pat1 = rng.randrange(4)
    if pat1 == 0:
        s0 = r4._add_sent(toks, roles, sids, s_roles, [
            (e1, "ENTITY"), (n1, "ENTITY"), ("begins", "PRED_SET"), ("with", "O"),
            (v1, "VALUE"), (u1, "UNIT"), ("of", "O"), (p1, "PROPERTY"), (".", "O"),
        ], "FACT_INITIAL")
        e1_idx = s0 + 1
        edges.extend([
            (e1_idx, s0 + 4, "HAS_VALUE"), (s0 + 4, s0 + 5, "HAS_UNIT"),
            (e1_idx, s0 + 7, "HAS_PROPERTY"), (e1_idx, s0 + 2, "ARG_OF"), (s0 + 4, s0 + 2, "ARG_OF"),
        ])
    elif pat1 == 1:
        s0 = r4._add_sent(toks, roles, sids, s_roles, [
            (n1 + "'s", "ENTITY"), (p1, "PROPERTY"), ("is", "PRED_SET"), ("initially", "TEMP_MARKER"),
            (v1, "VALUE"), (u1, "UNIT"), (".", "O"),
        ], "FACT_INITIAL")
        e1_idx = s0 + 0
        edges.extend([
            (e1_idx, s0 + 1, "HAS_PROPERTY"), (s0 + 1, s0 + 4, "HAS_VALUE"),
            (e1_idx, s0 + 4, "HAS_VALUE"), (s0 + 4, s0 + 5, "HAS_UNIT"),
            (s0 + 3, s0 + 2, "MODIFIES_TEMP"), (e1_idx, s0 + 2, "ARG_OF"),
        ])
    elif pat1 == 2:
        s0 = r4._add_sent(toks, roles, sids, s_roles, [
            ("Inside", "O"), (e1, "ENTITY"), (n1, "ENTITY"), (",", "O"), ("there", "O"), ("are", "PRED_SET"),
            (v1, "VALUE"), (u1, "UNIT"), ("of", "O"), (p1, "PROPERTY"), (".", "O"),
        ], "FACT_INITIAL")
        e1_idx = s0 + 2
        edges.extend([
            (e1_idx, s0 + 6, "HAS_VALUE"), (s0 + 6, s0 + 7, "HAS_UNIT"),
            (e1_idx, s0 + 9, "HAS_PROPERTY"), (e1_idx, s0 + 5, "ARG_OF"), (s0 + 6, s0 + 5, "ARG_OF"),
        ])
    else:
        s0 = r4._add_sent(toks, roles, sids, s_roles, [
            ("The", "O"), (p1, "PROPERTY"), ("stored", "PRED_SET"), ("in", "O"),
            (e1, "ENTITY"), (n1, "ENTITY"), ("equals", "PRED_SET"), (v1, "VALUE"), (u1, "UNIT"), (".", "O"),
        ], "FACT_INITIAL")
        e1_idx = s0 + 5
        edges.extend([
            (e1_idx, s0 + 1, "HAS_PROPERTY"), (e1_idx, s0 + 7, "HAS_VALUE"),
            (s0 + 1, s0 + 7, "HAS_VALUE"), (s0 + 7, s0 + 8, "HAS_UNIT"), (e1_idx, s0 + 6, "ARG_OF"),
        ])

    if lesson == "L1_basic_svo_possessive":
        if rng.random() < 0.5:
            is_add = rng.random() < 0.5
            vb, pr = (add_v, "PRED_ADD") if is_add else (sub_v, "PRED_SUB")
            s1 = r4._add_sent(toks, roles, sids, s_roles, [
                (n1, "ENTITY"), (vb, pr), (vd, "VALUE"), (u1, "UNIT"), ("of", "O"), (p1, "PROPERTY"), (".", "O"),
            ], "TRANSITION_EVENT")
            edges.extend([
                (s1 + 0, e1_idx, "COREF_OF"), (s1 + 0, s1 + 1, "ARG_OF"),
                (s1 + 2, s1 + 1, "ARG_OF"), (s1 + 2, s1 + 3, "HAS_UNIT"), (s1 + 0, s1 + 5, "HAS_PROPERTY"),
            ])
        return {"toks": toks, "roles": roles, "sids": sids, "s_roles": s_roles, "edges": edges}

    # --- L2: Passive voice + Dual/Multi-entity contrastive clauses ---
    e2_idx = e1_idx
    if lesson == "L2_passive_multi_entity" or rng.random() < 0.5:
        s_m = r4._add_sent(toks, roles, sids, s_roles, [
            ("Meanwhile", "O"), (",", "O"), (e2, "ENTITY"), (n2, "ENTITY"),
            ("contains", "PRED_SET"), (v2, "VALUE"), (u2, "UNIT"), ("of", "O"), (p2, "PROPERTY"), (".", "O"),
        ], "FACT_INITIAL")
        e2_idx = s_m + 3
        edges.extend([
            (e2_idx, s_m + 5, "HAS_VALUE"), (s_m + 5, s_m + 6, "HAS_UNIT"),
            (e2_idx, s_m + 8, "HAS_PROPERTY"), (e2_idx, s_m + 4, "ARG_OF"), (s_m + 5, s_m + 4, "ARG_OF"),
        ])
        # Passive transition ("12 liters are drained from Alpha")
        is_add = rng.random() < 0.45
        p_verb, p_role = ("added", "PRED_ADD") if is_add else ("drained", "PRED_SUB")
        prep = "to" if is_add else "from"
        s_p = r4._add_sent(toks, roles, sids, s_roles, [
            (vd, "VALUE"), (u1, "UNIT"), ("are", "O"), (p_verb, p_role), (prep, "O"), (n1, "ENTITY"), (".", "O"),
        ], "TRANSITION_EVENT")
        edges.extend([
            (s_p + 0, s_p + 1, "HAS_UNIT"), (s_p + 0, s_p + 3, "ARG_OF"),
            (s_p + 5, s_p + 3, "ARG_OF"), (s_p + 5, e1_idx, "COREF_OF"),
        ])
        if lesson == "L2_passive_multi_entity":
            return {"toks": toks, "roles": roles, "sids": sids, "s_roles": s_roles, "edges": edges}

    # --- L3: Quantifiers, Cardinality (`each`), Fractions/Percentages, Temporal Scope ---
    q_mode = rng.randrange(3)
    if q_mode == 0:
        card = str(rng.choice([2, 3, 4, 5]))
        per_v = str(rng.choice([12, 20, 25, 30, 40]))
        sq = r4._add_sent(toks, roles, sids, s_roles, [
            ("There", "O"), ("are", "PRED_SET"), (card, "VALUE"), (e2 + "s", "ENTITY"),
            (",", "O"), ("each", "QUANTIFIER"), ("holding", "PRED_SET"), (per_v, "VALUE"), (u2, "UNIT"), (".", "O"),
        ], "FACT_INITIAL")
        e2_idx = sq + 3
        edges.extend([
            (e2_idx, sq + 2, "HAS_VALUE"), (sq + 5, e2_idx, "QUANTIFIES"),
            (sq + 5, sq + 7, "QUANTIFIES"), (e2_idx, sq + 7, "HAS_VALUE"),
            (sq + 7, sq + 8, "HAS_UNIT"), (e2_idx, sq + 6, "ARG_OF"),
        ])
    elif q_mode == 1:
        frac = rng.choice(["half", "quarter", "25%", "50%"])
        f_role = "VALUE" if frac.endswith("%") else "QUANTIFIER"
        sq = r4._add_sent(toks, roles, sids, s_roles, [
            (n1, "ENTITY"), (sub_v, "PRED_SUB"), (frac, f_role), ("of", "O"), ("its", "ENTITY"), (p1, "PROPERTY"), (".", "O"),
        ], "TRANSITION_EVENT")
        edges.extend([
            (sq + 0, e1_idx, "COREF_OF"), (sq + 4, e1_idx, "COREF_OF"),
            (sq + 0, sq + 1, "ARG_OF"), (sq + 2, sq + 1, "ARG_OF"),
            (sq + 4, sq + 5, "HAS_PROPERTY"),
        ])
        if f_role == "QUANTIFIER":
            edges.append((sq + 2, sq + 5, "QUANTIFIES"))
    else:
        t_cue = rng.choice(["Every", "Each", "Per"])
        sq = r4._add_sent(toks, roles, sids, s_roles, [
            (t_cue, "TEMP_MARKER"), (per, "TEMP_MARKER"), (",", "O"), ("It", "ENTITY"),
            (sub_v, "PRED_SUB"), (vd, "VALUE"), (u1, "UNIT"), (".", "O"),
        ], "TRANSITION_EVENT")
        edges.extend([
            (sq + 3, e1_idx, "COREF_OF"), (sq + 1, sq + 4, "MODIFIES_TEMP"),
            (sq + 3, sq + 4, "ARG_OF"), (sq + 5, sq + 4, "ARG_OF"), (sq + 5, sq + 6, "HAS_UNIT"),
        ])

    if lesson == "L3_quantifiers_fractions_temp":
        return {"toks": toks, "roles": roles, "sids": sids, "s_roles": s_roles, "edges": edges}

    # --- L4: Negation Scope (`does not/never/fails to/none`) + Diverse Conditionals (`if/whenever/unless/only if`) ---
    neg_mode = rng.randrange(2)
    if neg_mode == 0:
        sn = r4._add_sent(toks, roles, sids, s_roles, [
            (n2, "ENTITY"), ("never", "NEGATION"), (sub_v, "PRED_SUB"), ("any", "QUANTIFIER"), (u2, "UNIT"), (".", "O"),
        ], "TRANSITION_EVENT")
        edges.extend([
            (sn + 0, e2_idx, "COREF_OF"), (sn + 1, sn + 2, "NEGATES"),
            (sn + 0, sn + 2, "ARG_OF"), (sn + 3, sn + 4, "QUANTIFIES"),
        ])
    else:
        c_kw = rng.choice(["If", "Whenever", "Unless"])
        cmp_w = rng.choice(["below", "above", "under", "exceeds"])
        c_seq = vocab["consequents"] if rng.random() < 0.5 else vocab["alt_consequents"]
        sc = r4._add_sent(toks, roles, sids, s_roles, [
            (c_kw, "COND_MARKER"), (p1, "PROPERTY"), ("falls" if cmp_w in ("below", "under") else "rises", "PRED_OBS"),
            (cmp_w, "O"), (vthr, "VALUE"), (u1, "UNIT"), (",", "O"),
            c_seq[0], c_seq[1], c_seq[2], (".", "O"),
        ], "CONDITIONAL_RULE")
        edges.extend([
            (sc + 1, sc + 4, "HAS_VALUE"), (sc + 4, sc + 5, "HAS_UNIT"),
            (sc + 0, sc + 9, "COND_TO"), (sc + 2, sc + 9, "COND_TO"), (sc + 8, sc + 9, "ARG_OF"),
        ])

    if lesson == "L4_negation_and_conditionals":
        return {"toks": toks, "roles": roles, "sids": sids, "s_roles": s_roles, "edges": edges}

    # --- L5: Cross-Sentence Coreference Chains (`It`, `its`, `that <entity>`, `the same <entity>`) ---
    s_c1 = r4._add_sent(toks, roles, sids, s_roles, [
        ("Later", "TEMP_MARKER"), (",", "O"), ("the", "O"), ("same", "O"), (e1.lower(), "ENTITY"),
        (add_v, "PRED_ADD"), (vd, "VALUE"), (u1, "UNIT"), (".", "O"),
    ], "TRANSITION_EVENT")
    edges.extend([
        (s_c1 + 4, e1_idx, "COREF_OF"), (s_c1 + 0, s_c1 + 5, "MODIFIES_TEMP"),
        (s_c1 + 4, s_c1 + 5, "ARG_OF"), (s_c1 + 6, s_c1 + 5, "ARG_OF"), (s_c1 + 6, s_c1 + 7, "HAS_UNIT"),
    ])
    c_seq = vocab["consequents"]
    s_c2 = r4._add_sent(toks, roles, sids, s_roles, [
        ("Whenever", "COND_MARKER"), ("it", "ENTITY"), ("is", "PRED_SET"), ("sealed", "PROPERTY"),
        (",", "O"), c_seq[0], c_seq[1], c_seq[2], (".", "O"),
    ], "CONDITIONAL_RULE")
    edges.extend([
        (s_c2 + 1, e1_idx, "COREF_OF"), (s_c2 + 1, s_c2 + 3, "HAS_PROPERTY"),
        (s_c2 + 0, s_c2 + 7, "COND_TO"), (s_c2 + 2, s_c2 + 7, "COND_TO"), (s_c2 + 6, s_c2 + 7, "ARG_OF"),
    ])

    if lesson == "L5_cross_sentence_coreference":
        return {"toks": toks, "roles": roles, "sids": sids, "s_roles": s_roles, "edges": edges}

    # --- L6: Epistemic Actual vs Reported State + Contradictory Observations + Diverse Objectives ---
    if rng.random() < 0.5:
        v_obs = str(rng.choice([18, 42, 77, 135, 195]))
        so = r4._add_sent(toks, roles, sids, s_roles, [
            ("However", "O"), (",", "O"), ("an", "O"), ("independent", "O"), (obs_a, "ENTITY"),
            (obs_v, "PRED_OBS"), (v_obs, "VALUE"), (u1, "UNIT"), ("in", "O"), (n1, "ENTITY"), (".", "O"),
        ], "OBSERVATION_REPORT")
        edges.extend([
            (so + 4, so + 5, "ARG_OF"), (so + 5, so + 6, "REPORTS_STATE"),
            (so + 6, so + 7, "HAS_UNIT"), (so + 9, e1_idx, "COREF_OF"), (so + 9, so + 6, "HAS_VALUE"),
        ])
    else:
        so = r4._add_sent(toks, roles, sids, s_roles, [
            ("According", "O"), ("to", "O"), ("the", "O"), (obs_a, "ENTITY"), (",", "O"),
            c_seq[0], c_seq[1], ("does", "O"), ("not", "NEGATION"),
            (c_seq[2][0][:-1] if c_seq[2][0].endswith("s") else c_seq[2][0], "PRED_OBS"), (".", "O"),
        ], "OBSERVATION_REPORT")
        edges.extend([
            (so + 8, so + 9, "NEGATES"), (so + 6, so + 9, "ARG_OF"), (so + 3, so + 9, "REPORTS_STATE"),
        ])

    s_obj = r4._add_sent(toks, roles, sids, s_roles, [
        ("Determine", "OBJ_VERB"), ("how", "OBJ_VERB"), ("many", "QUANTIFIER"), (u1, "UNIT"),
        ("remain", "OBJ_VERB"), ("after", "TEMP_MARKER"), (vhor, "VALUE"), (per + "s", "TEMP_MARKER"), ("?", "O"),
    ], "OBJECTIVE_REQUEST")
    edges.extend([
        (s_obj + 2, s_obj + 3, "QUANTIFIES"),
        (s_obj + 5, s_obj + 6, "MODIFIES_TEMP"),
        (s_obj + 7, s_obj + 6, "MODIFIES_TEMP"),
    ])

    return {"toks": toks, "roles": roles, "sids": sids, "s_roles": s_roles, "edges": edges}


def build_intensive_curriculum(
    seed: int,
    n_train: int = 360,
    n_dev: int = 80,
    n_exam: int = 80,
    n_transfer: int = 80,
) -> dict[str, dict[str, list[dict[str, Any]]]]:
    rng = random.Random(seed)
    counts = {"train": n_train, "dev": n_dev, "exam": n_exam, "transfer": n_transfer}
    data: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for lesson in INTENSIVE_LESSONS:
        data[lesson] = {}
        for sp, cnt in counts.items():
            data[lesson][sp] = [_sample_intensive_english_doc(rng, ac1.SPLIT_VOCABS[sp], lesson) for _ in range(cnt)]
    return data


def run_growth_academy_training(
    run_dir: Path = DEFAULT_RUN_DIR,
    device_str: str = "cuda",
    mastery: float = 0.88,
    rounds_per_lesson: int = 12,
    patience: int = 4,
    batch_size: int = 16,
    lr: float = 2.5e-3,
    rank: int = 32,
    seed: int = 714201,
) -> dict[str, Any]:
    """Run authentic TRIL 1-Bit Growth Consolidation (`consolidate()` -> `grow()`) across 6 Intensive English Lessons."""
    t0 = time.perf_counter()
    rng = random.Random(seed)
    torch.manual_seed(seed)
    device = torch.device(device_str if (device_str == "cpu" or torch.cuda.is_available()) else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    run_dir.mkdir(parents=True, exist_ok=True)
    data = build_intensive_curriculum(seed=seed)

    model = g2.NativeGrowthRelationalGrounder(rank=rank, frozen=0, active=True).to(device)
    rel_weights = torch.ones(len(g2.REL_TYPES), device=device)
    rel_weights[0] = 0.08
    rel_weights[1:] = 3.5

    completed: list[str] = []
    attempted: list[str] = []
    best_prior: dict[str, float] = {}
    lesson_reports: list[dict[str, Any]] = []
    latest_safe_ckpt: Path | None = None
    updates = 0

    for li, lesson in enumerate(INTENSIVE_LESSONS):
        # Grow a fresh 1-bit Plastic branch after consolidating prior lesson!
        if li > 0 and not model.active:
            model.grow(freeze_embeddings=False)
            model.to(device)

        active_lessons = [*attempted, lesson]
        attempted.append(lesson)
        rec: dict[str, Any] = {"lesson": lesson, "status": "NOT_ASSESSED", "rounds": []}
        lesson_reports.append(rec)

        # Freeze teacher snapshot for KL consolidation distillation on prior lessons
        teacher = copy.deepcopy(model).eval()
        for p in teacher.parameters():
            p.requires_grad_(False)
        start_state = _snapshot(model)

        floors = {
            l: max(best_prior.get(l, 0.0) - 0.025, mastery if l in completed else 0.0)
            for l in active_lessons if l != lesson
        }
        cur_lr = lr
        trainable_params = [p for p in model.parameters() if p.requires_grad]
        opt = torch.optim.AdamW(trainable_params, lr=cur_lr, weight_decay=1e-2)

        best_state = start_state
        best_f1 = -1.0
        best_metrics: dict[str, float] = {}
        best_safe = False
        selected_round = 0
        last_gain = 0
        streak = 0
        mastered = False

        for epoch in range(rounds_per_lesson + 1):
            vals = {l: r4.evaluate_relational_split(model, data[l]["dev"], device, batch_size) for l in active_lessons}
            safe = all(vals[l]["unseen_rel_f1"] + 1e-9 >= floor for l, floor in floors.items())
            cur_f1 = vals[lesson]["unseen_rel_f1"]
            qualified = safe and cur_f1 >= mastery
            streak = streak + 1 if qualified else 0

            if safe and (not best_safe or cur_f1 > best_f1 + 1e-9):
                best_state = _snapshot(model)
                best_f1 = cur_f1
                best_metrics = dict(vals[lesson])
                selected_round = epoch
                last_gain = epoch
                best_safe = True

            rec["rounds"].append({
                "round": epoch, "updates": updates, "safe": safe, "streak": streak, "dev": vals,
            })
            print(
                f"[GROWTH-ACADEMY {lesson} | frozen={model.frozen_count} | R{epoch}/{rounds_per_lesson}] "
                f"rel_F1={cur_f1:.4f} coref_F1={vals[lesson]['unseen_coref_f1']:.4f} "
                f"tok={vals[lesson]['unseen_tok_acc']:.4f} safe={safe} streak={streak}",
                flush=True,
            )

            if streak >= 2:
                mastered = True
                break
            if epoch == rounds_per_lesson or (epoch >= patience and epoch - last_gain >= patience):
                break

            if not safe:
                model.load_state_dict(best_state)
                cur_lr = max(2e-4, cur_lr * 0.5)
                trainable_params = [p for p in model.parameters() if p.requires_grad]
                opt = torch.optim.AdamW(trainable_params, lr=cur_lr, weight_decay=1e-2)
                print(f"  -> Retention rollback to R{selected_round}; lr -> {cur_lr:.5f}", flush=True)

            # Error-driven curriculum ordering
            train_docs = list(data[lesson]["train"])
            rng.shuffle(train_docs)
            groups = [train_docs[i:i + batch_size] for i in range(0, len(train_docs), batch_size)]
            groups.sort(key=lambda grp: -ac1._batch_error_rate(model, grp, device))
            prior_pool = [d for l in active_lessons[:-1] for d in data[l]["train"]]

            for grp in groups:
                model.train()
                opt.zero_grad(set_to_none=True)
                b = r4._collate_docs(grp, model.max_len, device)
                out = model(b["w"], b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"], corrupt_prob=0.25)
                loss = ac1._doc_rel_loss(out, b, rel_weights)

                if prior_pool:
                    rep_docs = rng.sample(prior_pool, min(max(4, len(grp) // 2), len(prior_pool)))
                    rb = r4._collate_docs(rep_docs, model.max_len, device)
                    with torch.no_grad():
                        t_out = teacher(rb["w"], rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"], corrupt_prob=0.0)
                    s_out = model(rb["w"], rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"], corrupt_prob=0.20)
                    loss = loss + 0.5 * ac1._doc_rel_loss(s_out, rb, rel_weights) + 0.4 * ac1._distill_loss(s_out, t_out, rb)

                loss.backward()
                torch.nn.utils.clip_grad_norm_(trainable_params, 1.0)
                opt.step()
                updates += 1

        # Restore best safe branch -> STRUCTURAL 1-BIT CONSOLIDATION (`model.consolidate()`)!
        model.load_state_dict(best_state if best_safe else start_state)
        rec["selected_round"] = selected_round
        rec["selected_rel_f1"] = best_f1
        rec["status"] = (
            "MASTERED_CONSOLIDATED" if mastered else
            ("SAFE_CONSOLIDATED_BELOW_MASTERY" if selected_round > 0 else "NOT_MASTERED_NO_SAFE_GAIN")
        )
        if mastered:
            completed.append(lesson)

        if best_safe:
            model.consolidate()
            latest_safe_ckpt = run_dir / f"{lesson}_consolidated.pt"
            rec["topology"] = model.topology()
            rec["checkpoint"] = str(latest_safe_ckpt)
            rec["checkpoint_sha256"] = _save_atomic_growth_ckpt(
                latest_safe_ckpt, model, lesson, mastered, best_metrics, updates
            )
            for l in active_lessons:
                best_prior[l] = r4.evaluate_relational_split(model, data[l]["dev"], device, batch_size)["unseen_rel_f1"]

        (run_dir / "progress.json").write_text(json.dumps(lesson_reports, indent=2), encoding="utf-8")
        print(
            f"[GROWTH-ACADEMY LESSON END] {lesson} -> {rec['status']} | "
            f"topology={model.topology()} | best_rel_f1={best_f1:.4f}",
            flush=True,
        )

    # Independent Held-Out Exam & Unseen-Transfer Gate
    exam_results = {
        l: {
            "exam": r4.evaluate_relational_split(model, data[l]["exam"], device, batch_size),
            "transfer": r4.evaluate_relational_split(model, data[l]["transfer"], device, batch_size),
        }
        for l in INTENSIVE_LESSONS
    }
    exam_pass = all(exam_results[l]["exam"]["unseen_rel_f1"] >= mastery for l in INTENSIVE_LESSONS)
    transfer_pass = all(exam_results[l]["transfer"]["unseen_rel_f1"] >= mastery for l in INTENSIVE_LESSONS)
    retention_ok = all(
        r4.evaluate_relational_split(model, data[l]["dev"], device, batch_size)["unseen_rel_f1"] + 1e-9 >= best_prior.get(l, 0.0) - 0.025
        for l in INTENSIVE_LESSONS
    )
    gates = {
        "all_6_lessons_mastered": set(completed) == set(INTENSIVE_LESSONS),
        "retention_ok": retention_ok,
        "exam_mastery": exam_pass,
        "transfer_mastery": transfer_pass,
    }
    promoted = all(gates.values())
    selected_sha = None
    if promoted:
        avg_metrics = {
            "exam_rel_f1": round(sum(exam_results[l]["exam"]["unseen_rel_f1"] for l in INTENSIVE_LESSONS) / len(INTENSIVE_LESSONS), 4),
            "transfer_rel_f1": round(sum(exam_results[l]["transfer"]["unseen_rel_f1"] for l in INTENSIVE_LESSONS) / len(INTENSIVE_LESSONS), 4),
            "transfer_coref_f1": round(sum(exam_results[l]["transfer"]["unseen_coref_f1"] for l in INTENSIVE_LESSONS) / len(INTENSIVE_LESSONS), 4),
        }
        selected_sha = _save_atomic_growth_ckpt(run_dir / "selected.pt", model, "ALL_6_CONSOLIDATED", True, avg_metrics, updates)

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
    summary = {
        "version": "NEXUS-071R4R2-GROWTH-ACADEMY",
        "device": str(device),
        "updates": updates,
        "topology": model.topology(),
        "completed": completed,
        "gates": gates,
        "promoted": promoted,
        "status": "GROWTH_ACADEMY_PROMOTED_PASS" if promoted else "GROWTH_ACADEMY_PARTIAL_CONSOLIDATED",
        "selected_ckpt": str(run_dir / "selected.pt") if promoted else None,
        "selected_sha256": selected_sha,
        "latest_safe_validation_checkpoint": str(latest_safe_ckpt) if latest_safe_ckpt else None,
        "exam_and_transfer": exam_results,
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-071R4R2 Native 1-Bit Growth Intensive English Academy Trainer")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--mastery", type=float, default=0.88)
    ap.add_argument("--rounds", type=int, default=12)
    ap.add_argument("--patience", type=int, default=4)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--lr", type=float, default=2.5e-3)
    ap.add_argument("--rank", type=int, default=32)
    ap.add_argument("--seed", type=int, default=714201)
    args = ap.parse_args()
    run_growth_academy_training(
        device_str=args.device,
        mastery=args.mastery,
        rounds_per_lesson=args.rounds,
        patience=args.patience,
        batch_size=args.batch_size,
        lr=args.lr,
        rank=args.rank,
        seed=args.seed,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
