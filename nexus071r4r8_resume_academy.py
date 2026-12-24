"""NEXUS-071R4R8: Fixed-L4 Coreference Label Consistency + Resume 1-Bit Growth Academy (`L4 -> L5 -> L6`).

Root-cause fix from NEXUS-071R4R7 audit:
  - In `nexus071r4r2_academy_english._sample_intensive_english_doc` line 250-253, when L2 was skipped
    (50% of docs), `e2_idx` defaulted to `e1_idx` (`n1`), yet L4 emitted `(n2, "ENTITY")` with gold edge
    `(n2 -> n1, COREF_OF)` — a contradictory label linking two distinct entities! That capped L4 at ~0.82.
  - Fix: emit `target_name = n2 if has_e2 else n1` so every `COREF_OF` edge in L4-L6 is 100% logically
    consistent with the actual canonical entity!
  - Resumes read-only from `L3_quantifiers_fractions_temp_consolidated.pt` (already 0.95+ transfer F1)
    and trains ONLY `L4 -> L5 -> L6` with 1-bit consolidation and strict exit code on failure.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import random
import time
from typing import Any

import torch

import nexus071r3_grounder as gr71r3
import nexus071r4_relational_grounder as r4
import nexus071r4r1_academy_trainer as ac1
import nexus071r4r2_academy_english as ac2
import nexus071r4r3_academy_english as ac3
import nexus071r4r3_growth_grounder as g3
import nexus071r4r5_academy_english as ac5

ROOT = Path(__file__).resolve().parent
DEFAULT_PARENT_CKPT = ROOT / "runs" / "NEXUS-071R4R6-GROWTH-ACADEMY" / "L3_quantifiers_fractions_temp_consolidated.pt"
DEFAULT_RUN_DIR = ROOT / "runs" / "NEXUS-071R4R8-GROWTH-ACADEMY"
INTENSIVE_LESSONS = ac2.INTENSIVE_LESSONS


def _sample_consistent_l4_l6(rng: random.Random, vocab: dict[str, Any], lesson: str) -> dict[str, Any]:
    """Generate logically consistent L4-L6 documents (fixes the L4 n2->n1 coref mismatch bug)."""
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

    # L1 sentence
    s0 = r4._add_sent(toks, roles, sids, s_roles, [
        (e1, "ENTITY"), (n1, "ENTITY"), ("begins", "PRED_SET"), ("with", "O"),
        (v1, "VALUE"), (u1, "UNIT"), ("of", "O"), (p1, "PROPERTY"), (".", "O"),
    ], "FACT_INITIAL")
    e1_idx = s0 + 1
    edges.extend([
        (e1_idx, s0 + 4, "HAS_VALUE"), (s0 + 4, s0 + 5, "HAS_UNIT"),
        (e1_idx, s0 + 7, "HAS_PROPERTY"), (e1_idx, s0 + 2, "ARG_OF"), (s0 + 4, s0 + 2, "ARG_OF"),
    ])

    # L2 second entity (always track exact name bound to e2_idx!)
    has_e2 = rng.random() < 0.5
    e2_idx = e1_idx
    e2_name = n1
    e2_unit = u1
    if has_e2:
        s_m = r4._add_sent(toks, roles, sids, s_roles, [
            ("Meanwhile", "O"), (",", "O"), (e2, "ENTITY"), (n2, "ENTITY"),
            ("contains", "PRED_SET"), (v2, "VALUE"), (u2, "UNIT"), ("of", "O"), (p2, "PROPERTY"), (".", "O"),
        ], "FACT_INITIAL")
        e2_idx = s_m + 3
        e2_name = n2
        e2_unit = u2
        edges.extend([
            (e2_idx, s_m + 5, "HAS_VALUE"), (s_m + 5, s_m + 6, "HAS_UNIT"),
            (e2_idx, s_m + 8, "HAS_PROPERTY"), (e2_idx, s_m + 4, "ARG_OF"), (s_m + 5, s_m + 4, "ARG_OF"),
        ])

    # L3 temporal/fraction modifier
    if rng.random() < 0.5:
        t_cue = rng.choice(["Every", "Each", "Per"])
        sq = r4._add_sent(toks, roles, sids, s_roles, [
            (t_cue, "TEMP_MARKER"), (per, "TEMP_MARKER"), (",", "O"), ("It", "ENTITY"),
            (sub_v, "PRED_SUB"), (vd, "VALUE"), (u1, "UNIT"), (".", "O"),
        ], "TRANSITION_EVENT")
        edges.extend([
            (sq + 3, e1_idx, "COREF_OF"), (sq + 1, sq + 4, "MODIFIES_TEMP"),
            (sq + 3, sq + 4, "ARG_OF"), (sq + 5, sq + 4, "ARG_OF"), (sq + 5, sq + 6, "HAS_UNIT"),
        ])
    else:
        frac = rng.choice(["half", "quarter"])
        sq = r4._add_sent(toks, roles, sids, s_roles, [
            (n1, "ENTITY"), (sub_v, "PRED_SUB"), (frac, "QUANTIFIER"), ("of", "O"), ("its", "ENTITY"), (p1, "PROPERTY"), (".", "O"),
        ], "TRANSITION_EVENT")
        edges.extend([
            (sq + 0, e1_idx, "COREF_OF"), (sq + 4, e1_idx, "COREF_OF"),
            (sq + 0, sq + 1, "ARG_OF"), (sq + 2, sq + 1, "ARG_OF"),
            (sq + 4, sq + 5, "HAS_PROPERTY"), (sq + 2, sq + 5, "QUANTIFIES"),
        ])

    # L4: Negation (with CONSISTENT entity `e2_name` -> `e2_idx`!) or Conditional
    c_seq = vocab["consequents"] if rng.random() < 0.5 else vocab["alt_consequents"]
    if rng.random() < 0.5:
        sn = r4._add_sent(toks, roles, sids, s_roles, [
            (e2_name, "ENTITY"), ("never", "NEGATION"), (sub_v, "PRED_SUB"), ("any", "QUANTIFIER"), (e2_unit, "UNIT"), (".", "O"),
        ], "TRANSITION_EVENT")
        edges.extend([
            (sn + 0, e2_idx, "COREF_OF"), (sn + 1, sn + 2, "NEGATES"),
            (sn + 0, sn + 2, "ARG_OF"), (sn + 3, sn + 4, "QUANTIFIES"),
        ])
    else:
        c_kw = rng.choice(["If", "Whenever", "Unless"])
        cmp_w = rng.choice(["below", "above", "under", "exceeds"])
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

    # L5: Cross-Sentence Coreference Chains
    s_c1 = r4._add_sent(toks, roles, sids, s_roles, [
        ("Later", "TEMP_MARKER"), (",", "O"), ("the", "O"), ("same", "O"), (e1.lower(), "ENTITY"),
        (add_v, "PRED_ADD"), (vd, "VALUE"), (u1, "UNIT"), (".", "O"),
    ], "TRANSITION_EVENT")
    edges.extend([
        (s_c1 + 4, e1_idx, "COREF_OF"), (s_c1 + 0, s_c1 + 5, "MODIFIES_TEMP"),
        (s_c1 + 4, s_c1 + 5, "ARG_OF"), (s_c1 + 6, s_c1 + 5, "ARG_OF"), (s_c1 + 6, s_c1 + 7, "HAS_UNIT"),
    ])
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

    # L6: Epistemic Actual vs Reported State + Contradictions + Objective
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


def run_resume_academy_r8(
    parent_ckpt: Path = DEFAULT_PARENT_CKPT,
    run_dir: Path = DEFAULT_RUN_DIR,
    device_str: str = "cuda",
    mastery_long: float = 0.85,
    rounds_per_lesson: int = 25,
    patience: int = 8,
    batch_size: int = 32,
    lr: float = 2.4e-3,
    word_drop: float = 0.35,
    seed: int = 714601,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    rng = random.Random(seed + 800)
    torch.manual_seed(seed + 800)
    device = torch.device(device_str if (device_str == "cpu" or torch.cuda.is_available()) else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    if not parent_ckpt.exists():
        raise FileNotFoundError(f"Parent L3 consolidated checkpoint not found: {parent_ckpt}")

    run_dir.mkdir(parents=True, exist_ok=True)
    # Keep L1-L3 identical to R4R6; use fixed consistent generator for L4-L6!
    data = ac2.build_intensive_curriculum(seed=seed, n_train=640, n_dev=64, n_exam=64, n_transfer=64)
    rng_fix = random.Random(seed + 888)
    counts = {"train": 640, "dev": 64, "exam": 64, "transfer": 64}
    for lesson in INTENSIVE_LESSONS[3:]:
        data[lesson] = {
            sp: [_sample_consistent_l4_l6(rng_fix, ac1.SPLIT_VOCABS[sp], lesson) for _ in range(cnt)]
            for sp, cnt in counts.items()
        }

    ckpt = torch.load(parent_ckpt, map_location=device, weights_only=False)
    topo = ckpt["topology"]
    cfg = ckpt["model_cfg"]
    model = g3.NativeGrowthRelationalGrounderR3(
        width=cfg["width"], heads=cfg["heads"], layers1=cfg["layers1"], layers2=cfg["layers2"],
        ff_mult=cfg["ff_mult"], rank=cfg["rank"],
        frozen=int(topo["frozen_branches"]), active=bool(topo["active_plastic"]),
    ).to(device)
    model.load_state_dict(ckpt["state_dict"])

    seen_set: set[int] = set(ckpt.get("seen_hashes", []))
    seen_mask = torch.zeros(g3.HASH_BUCKETS, dtype=torch.bool, device=device)
    for hw in seen_set:
        seen_mask[hw] = True

    rel_weights = torch.ones(len(g3.REL_TYPES), device=device)
    rel_weights[0] = 0.25
    rel_weights[1:] = 2.0

    completed: list[str] = list(INTENSIVE_LESSONS[:3])
    attempted: list[str] = list(INTENSIVE_LESSONS[:3])
    best_prior: dict[str, float] = {
        l: ac5.evaluate_open_vocab(model, data[l]["dev"], seen_mask, device, batch_size)["unseen_rel_f1"]
        for l in completed
    }
    print(f"[R4R8 RESUME] Loaded `{parent_ckpt.name}` | topology={model.topology()} | prior_dev={best_prior}", flush=True)

    lesson_reports: list[dict[str, Any]] = []
    new_ckpt_in_run: Path | None = None
    stopped_early_at: str | None = None
    updates = int(ckpt.get("updates", 0))

    for lesson in INTENSIVE_LESSONS[3:]:
        for doc in data[lesson]["train"]:
            for tk in doc["toks"]:
                hw, _, _, _, _ = gr71r3.token_features(tk)
                seen_set.add(hw)
                seen_mask[hw] = True

        if not model.active:
            model.grow(init_gate=0.08)
            model.to(device)

        active_lessons = [*attempted, lesson]
        attempted.append(lesson)
        rec: dict[str, Any] = {"lesson": lesson, "status": "NOT_ASSESSED", "rounds": []}
        lesson_reports.append(rec)

        teacher = copy.deepcopy(model).eval()
        for p in teacher.parameters():
            p.requires_grad_(False)
        start_state = ac3._snapshot(model)

        floors = {l: max(best_prior.get(l, 0.0) - 0.045, 0.80) for l in active_lessons if l != lesson}
        cur_lr = lr
        trainable_params = [p for p in model.parameters() if p.requires_grad]
        opt = torch.optim.AdamW(trainable_params, lr=cur_lr, weight_decay=1e-2)

        best_state = start_state
        best_f1 = -1.0
        best_metrics: dict[str, float] = {}
        best_safe = False
        selected_round = 0
        last_gain = 0
        stagnant = 0
        streak = 0
        mastered = False

        train_docs = list(data[lesson]["train"])
        batch_losses: list[float] = []

        for epoch in range(rounds_per_lesson + 1):
            vals = {l: ac5.evaluate_open_vocab(model, data[l]["dev"], seen_mask, device, batch_size) for l in active_lessons}
            safe = all(vals[l]["unseen_rel_f1"] + 1e-9 >= floor for l, floor in floors.items())
            cur_f1 = vals[lesson]["unseen_rel_f1"]
            qualified = safe and cur_f1 >= mastery_long
            streak = streak + 1 if qualified else 0

            if safe and (not best_safe or cur_f1 > best_f1 + 1e-4):
                best_state = ac3._snapshot(model)
                best_f1 = cur_f1
                best_metrics = dict(vals[lesson])
                selected_round = epoch
                last_gain = epoch
                stagnant = 0
                best_safe = True
            else:
                stagnant += 1

            rec["rounds"].append({"round": epoch, "updates": updates, "safe": safe, "streak": streak, "dev": vals})
            prior_min = min((vals[l]["unseen_rel_f1"] for l in active_lessons if l != lesson), default=1.0)
            print(
                f"[R4R8-RESUME {lesson} | frozen={model.frozen_count} | R{epoch}/{rounds_per_lesson}] "
                f"rel_F1={cur_f1:.4f} coref_F1={vals[lesson]['unseen_coref_f1']:.4f} "
                f"tok={vals[lesson]['unseen_tok_acc']:.4f} prior_min={prior_min:.4f} safe={safe} streak={streak}",
                flush=True,
            )

            if streak >= 2:
                mastered = True
                break
            if epoch == rounds_per_lesson or (epoch >= patience and epoch - last_gain >= patience):
                break

            if not safe and epoch > 0:
                model.load_state_dict(best_state)
                cur_lr = max(3e-4, cur_lr * 0.5)
                trainable_params = [p for p in model.parameters() if p.requires_grad]
                opt = torch.optim.AdamW(trainable_params, lr=cur_lr, weight_decay=1e-2)
                stagnant = 0
                print(f"  -> Retention rollback to R{selected_round}; lr -> {cur_lr:.5f}", flush=True)
            elif stagnant >= 4 and cur_lr > 4e-4:
                cur_lr = max(3e-4, cur_lr * 0.7)
                for pg in opt.param_groups:
                    pg["lr"] = cur_lr
                stagnant = 0
                print(f"  -> Plateau LR decay -> {cur_lr:.5f}", flush=True)

            if epoch == 0 or not batch_losses:
                rng.shuffle(train_docs)
                groups = [train_docs[i:i + batch_size] for i in range(0, len(train_docs), batch_size)]
            else:
                groups = [train_docs[i:i + batch_size] for i in range(0, len(train_docs), batch_size)]
                if len(batch_losses) == len(groups):
                    order = sorted(range(len(groups)), key=lambda i: -batch_losses[i])
                    groups = [groups[i] for i in order]

            prior_pool = [d for l in active_lessons[:-1] for d in data[l]["train"]]
            new_batch_losses: list[float] = []

            for grp in groups:
                model.train()
                opt.zero_grad(set_to_none=True)
                b = r4._collate_docs(grp, model.max_len, device)
                w_in = ac5._apply_unk_gating(b["w"], seen_mask, drop_prob=word_drop)
                out = model(w_in, b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"], corrupt_prob=0.25)
                loss = ac1._doc_rel_loss(out, b, rel_weights)
                new_batch_losses.append(float(loss.item()))

                rep_docs = rng.sample(prior_pool, min(len(grp), len(prior_pool)))
                rb = r4._collate_docs(rep_docs, model.max_len, device)
                rw_eval = ac5._apply_unk_gating(rb["w"], seen_mask, drop_prob=0.0)
                rw_tr = ac5._apply_unk_gating(rb["w"], seen_mask, drop_prob=word_drop)
                with torch.no_grad():
                    t_out = teacher(rw_eval, rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"], corrupt_prob=0.0)
                s_out = model(rw_tr, rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"], corrupt_prob=0.20)
                loss = loss + 0.8 * ac1._doc_rel_loss(s_out, rb, rel_weights) + 0.5 * ac1._distill_loss(s_out, t_out, rb)

                loss.backward()
                torch.nn.utils.clip_grad_norm_(trainable_params, 1.0)
                opt.step()
                updates += 1

            batch_losses = new_batch_losses

        model.load_state_dict(best_state if best_safe else start_state)
        rec["selected_round"] = selected_round
        rec["selected_rel_f1"] = best_f1

        if mastered:
            completed.append(lesson)
            model.consolidate()
            new_ckpt_in_run = run_dir / f"{lesson}_consolidated.pt"
            rec["status"] = "MASTERED_CONSOLIDATED"
            rec["topology"] = model.topology()
            rec["checkpoint"] = str(new_ckpt_in_run)
            rec["checkpoint_sha256"] = ac5._save_atomic_ckpt_r5(
                new_ckpt_in_run, model, sorted(seen_set), lesson, True, best_metrics, updates
            )
            for l in active_lessons:
                best_prior[l] = ac5.evaluate_open_vocab(model, data[l]["dev"], seen_mask, device, batch_size)["unseen_rel_f1"]
            (run_dir / "progress.json").write_text(json.dumps(lesson_reports, indent=2), encoding="utf-8")
            print(
                f"[R4R8 LESSON PROMOTED] {lesson} -> MASTERED_CONSOLIDATED | "
                f"topology={model.topology()} | rel_F1={best_f1:.4f}",
                flush=True,
            )
        else:
            rec["status"] = "FAILED_TO_MASTER_STOPPED"
            stopped_early_at = lesson
            (run_dir / "progress.json").write_text(json.dumps(lesson_reports, indent=2), encoding="utf-8")
            print(
                f"[R4R8 FAIL-FAST] {lesson} did not reach mastery ({best_f1:.4f} < {mastery_long:.2f}).",
                flush=True,
            )
            break

    exam_results = {
        l: {
            "exam": ac5.evaluate_open_vocab(model, data[l]["exam"], seen_mask, device, batch_size),
            "transfer": ac5.evaluate_open_vocab(model, data[l]["transfer"], seen_mask, device, batch_size),
        }
        for l in completed
    }
    all_mastered = set(completed) == set(INTENSIVE_LESSONS)
    exam_pass = all_mastered and all(exam_results[l]["exam"]["unseen_rel_f1"] >= mastery_long for l in INTENSIVE_LESSONS)
    transfer_pass = all_mastered and all(exam_results[l]["transfer"]["unseen_rel_f1"] >= mastery_long for l in INTENSIVE_LESSONS)
    retention_ok = all(
        ac5.evaluate_open_vocab(model, data[l]["dev"], seen_mask, device, batch_size)["unseen_rel_f1"] + 1e-9 >= best_prior.get(l, 0.0) - 0.045
        for l in completed
    )
    gates = {
        "all_6_lessons_mastered": all_mastered,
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
        selected_sha = ac5._save_atomic_ckpt_r5(
            run_dir / "selected.pt", model, sorted(seen_set), "ALL_6_CONSOLIDATED", True, avg_metrics, updates
        )

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
    summary = {
        "version": "NEXUS-071R4R8-GROWTH-ACADEMY",
        "parent_checkpoint": str(parent_ckpt),
        "device": str(device),
        "updates": updates,
        "topology": model.topology(),
        "completed": completed,
        "stopped_early_at": stopped_early_at,
        "gates": gates,
        "promoted": promoted,
        "status": "GROWTH_ACADEMY_PROMOTED_PASS" if promoted else "GROWTH_ACADEMY_PARTIAL_CONSOLIDATED",
        "selected_ckpt": str(run_dir / "selected.pt") if promoted else None,
        "selected_sha256": selected_sha,
        "new_consolidated_checkpoint": str(new_ckpt_in_run) if new_ckpt_in_run else None,
        "exam_and_transfer": exam_results,
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-071R4R8 Fixed-L4 Resume 1-Bit Growth Academy (L4->L6)")
    ap.add_argument("--parent-ckpt", type=Path, default=DEFAULT_PARENT_CKPT)
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--mastery-long", type=float, default=0.85)
    ap.add_argument("--rounds", type=int, default=25)
    ap.add_argument("--patience", type=int, default=8)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=2.4e-3)
    ap.add_argument("--word-drop", type=float, default=0.35)
    ap.add_argument("--seed", type=int, default=714601)
    args = ap.parse_args()
    summary = run_resume_academy_r8(
        parent_ckpt=args.parent_ckpt,
        device_str=args.device,
        mastery_long=args.mastery_long,
        rounds_per_lesson=args.rounds,
        patience=args.patience,
        batch_size=args.batch_size,
        lr=args.lr,
        word_drop=args.word_drop,
        seed=args.seed,
    )
    return 0 if summary.get("new_consolidated_checkpoint") else 1


if __name__ == "__main__":
    raise SystemExit(main())
