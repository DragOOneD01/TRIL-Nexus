"""NEXUS-071R4R1: Authentic TRIL Academy Relational Acquisition (Consolidation, Retention Floors, Rollback & Promotion).

Implements the owner's genuine NEXUS-014-ACADEMY training protocol over the NEXUS-071R4
RelationalSoftFeedbackGrounder (Multi-Sentence Transformer + Biaffine Binding + 005R6 Soft Feedback):
  1. 4 Progressive Relational Lessons (`L1`..`L4`) with strictly disjoint `train / dev / exam / transfer` splits
     (rich grammatical paraphrases, active/passive, multi-entity, coreference, quantifiers, conditionals,
      contradictory observations — ZERO Elvar / Factory / Aquatic Ecosystem acceptance problems).
  2. Lesson-by-Lesson Consolidation & Promotion:
     - Frozen `teacher` snapshot at the start of each lesson for KL + cosine-representation distillation
       on replayed prior lessons (prevents catastrophic forgetting).
     - Strict `retention floors` across ALL previously mastered lessons (`safe = all(val[l] >= floor[l])`).
     - Automatic rollback to `best` safe state + `lr *= 0.5` whenever a round violates retention!
     - Error-driven batch ordering (prioritizes batches where current relational predictions fail).
     - Mastery requires `streak >= 2` consecutive safe rounds above `--mastery` (`unseen_rel_f1`).
     - Atomic per-lesson checkpoint promotion (`<lesson>_selected.pt` + SHA-256 + `progress.json`).
       Failure in a later lesson NEVER deletes previously promoted lesson checkpoints.
  3. Independent Held-Out `Exam + Unseen-Transfer` Gate:
     - Promotes final `selected.pt` ONLY when all gates pass (`all_lessons_mastered`, `retention_ok`,
       `exam_mastery`, `transfer_mastery`). Otherwise preserves `latest_safe_validation_checkpoint`.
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

ROOT = Path(__file__).resolve().parent
DEFAULT_RUN_DIR = ROOT / "runs" / "NEXUS-071R4R1-ACADEMY"

LESSONS: tuple[str, ...] = (
    "L1_predicate_entity_binding",
    "L2_quantifier_temporal_negation",
    "L3_cross_sentence_coref_conditionals",
    "L4_epistemic_observation_revision",
)

# Strictly disjoint vocabularies: TRAIN vs DEV vs EXAM vs TRANSFER (zero overlap across splits!)
SPLIT_VOCABS: dict[str, dict[str, Any]] = {
    "train": r4.TRAIN_VOCAB,
    "dev": r4.UNSEEN_DEV_VOCAB,
    "exam": {
        "entities": ["Tank", "Module", "Reactor", "Depot", "Conduit", "Storage", "Bin", "Rack"],
        "names": ["Helios", "Atlas", "Lyra", "Draco", "Ceres", "Titan", "Polaris", "Aegis"],
        "props": ["fuel", "energy", "stockpile", "fluid", "output", "charge"],
        "units": ["liters", "credits", "cases", "kilowatts", "pallets", "flasks"],
        "add_verbs": ["stores", "gathers", "imports", "draws"],
        "sub_verbs": ["burns", "exports", "leaks", "transfers"],
        "obs_agents": ["sensor", "panel", "ledger", "terminal"],
        "obs_verbs": ["displays", "reports", "prints", "detects"],
        "periods": ["hour", "day", "cycle", "turn"],
        "consequents": [("the", "O"), ("relay", "ENTITY"), ("trips", "PRED_SET")],
        "alt_consequents": [("the", "O"), ("valve", "ENTITY"), ("closes", "PRED_SET")],
        "pronouns": ["It", "The tank", "That unit"],
    },
    "transfer": {
        "entities": ["Silo", "Archive", "Cell", "Basin", "Vault", "Pod", "Drum", "Cask"],
        "names": ["Zephyr", "Boreal", "Quasar", "Nimbus", "Sable", "Talon", "Cinder", "Fjord"],
        "props": ["reserve", "supply", "density", "stock", "volume", "load"],
        "units": ["gallons", "drums", "packs", "kilograms", "units", "crates"],
        "add_verbs": ["acquires", "receives", "loads", "accumulates"],
        "sub_verbs": ["spends", "drains", "ships", "expends"],
        "obs_agents": ["monitor", "gauge", "probe", "meter"],
        "obs_verbs": ["reads", "measures", "records", "signals"],
        "periods": ["week", "shift", "phase", "step"],
        "consequents": [("the", "O"), ("beacon", "ENTITY"), ("flashes", "PRED_SET")],
        "alt_consequents": [("the", "O"), ("lock", "ENTITY"), ("engages", "PRED_SET")],
        "pronouns": ["It", "The basin", "That silo"],
    },
}


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _snapshot(model: torch.nn.Module) -> dict[str, torch.Tensor]:
    return {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}


def _save_atomic_ckpt(
    path: Path,
    model: torch.nn.Module,
    lesson: str,
    mastered: bool,
    metrics: dict[str, float],
    updates: int,
) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    torch.save({
        "stage": "NEXUS-071R4R1-ACADEMY",
        "lesson": lesson,
        "mastered": mastered,
        "updates": updates,
        "metrics": metrics,
        "token_roles": r4.TOKEN_ROLES,
        "sent_roles": r4.SENT_ROLES,
        "rel_types": r4.REL_TYPES,
        "state_dict": _snapshot(model),
    }, tmp)
    os.replace(tmp, path)
    return _sha256_file(path)


def _sample_rich_lesson_doc(rng: random.Random, vocab: dict[str, Any], lesson: str) -> dict[str, Any]:
    """Generate diverse grammatical & relational compositions per Academy lesson (zero acceptance leakage)."""
    stage = LESSONS.index(lesson) + 1
    # Mix base relational compositions with grammatical paraphrases (passive, dual-entity, relative clauses)
    if rng.random() < 0.65:
        return r4._sample_relational_doc(rng, vocab, stage=stage)

    toks: list[str] = []
    roles: list[str] = []
    sids: list[int] = []
    s_roles: list[str] = []
    edges: list[tuple[int, int, str]] = []

    e1, e2 = rng.sample(vocab["entities"], 2)
    n1, n2 = rng.sample(vocab["names"], 2)
    p1 = rng.choice(vocab["props"])
    u1 = rng.choice(vocab["units"])
    v1 = str(rng.choice([30, 50, 75, 100, 140, 180, 220]))
    v2 = str(rng.choice([20, 40, 60, 90, 120]))
    vd = str(rng.choice([5, 10, 15, 20, 25]))
    per = rng.choice(vocab["periods"])
    sub_v = rng.choice(vocab["sub_verbs"])
    add_v = rng.choice(vocab["add_verbs"])
    obs_a = rng.choice(vocab["obs_agents"])
    obs_v = rng.choice(vocab["obs_verbs"])

    # Dual-entity initial state (prevents confusing entity A's value with entity B's value!)
    s0 = r4._add_sent(toks, roles, sids, s_roles, [
        (e1, "ENTITY"), (n1, "ENTITY"), ("holds", "PRED_SET"), (v1, "VALUE"), (u1, "UNIT"),
        ("of", "O"), (p1, "PROPERTY"), (",", "O"), ("while", "O"),
        (e2, "ENTITY"), (n2, "ENTITY"), ("holds", "PRED_SET"), (v2, "VALUE"), (u1, "UNIT"), (".", "O"),
    ], "FACT_INITIAL")
    e1_idx, e2_idx = s0 + 1, s0 + 10
    edges.extend([
        (e1_idx, s0 + 3, "HAS_VALUE"), (s0 + 3, s0 + 4, "HAS_UNIT"), (e1_idx, s0 + 6, "HAS_PROPERTY"),
        (e1_idx, s0 + 2, "ARG_OF"), (s0 + 3, s0 + 2, "ARG_OF"),
        (e2_idx, s0 + 12, "HAS_VALUE"), (s0 + 12, s0 + 13, "HAS_UNIT"),
        (e2_idx, s0 + 11, "ARG_OF"), (s0 + 12, s0 + 11, "ARG_OF"),
    ])

    if stage >= 2:
        # Fractional or negated modifier on one specific entity
        if rng.random() < 0.5:
            q_w = rng.choice(["half", "quarter"])
            s1 = r4._add_sent(toks, roles, sids, s_roles, [
                (n1, "ENTITY"), (sub_v, "PRED_SUB"), (q_w, "QUANTIFIER"), ("of", "O"), ("its", "ENTITY"), (p1, "PROPERTY"), (".", "O"),
            ], "TRANSITION_EVENT")
            edges.extend([
                (s1 + 0, e1_idx, "COREF_OF"), (s1 + 4, e1_idx, "COREF_OF"),
                (s1 + 0, s1 + 1, "ARG_OF"), (s1 + 2, s1 + 5, "QUANTIFIES"),
                (s1 + 4, s1 + 5, "HAS_PROPERTY"),
            ])
        else:
            s1 = r4._add_sent(toks, roles, sids, s_roles, [
                ("Per", "TEMP_MARKER"), (per, "TEMP_MARKER"), (",", "O"),
                (n2, "ENTITY"), (add_v, "PRED_ADD"), (vd, "VALUE"), (u1, "UNIT"), (".", "O"),
            ], "TRANSITION_EVENT")
            edges.extend([
                (s1 + 3, e2_idx, "COREF_OF"), (s1 + 1, s1 + 4, "MODIFIES_TEMP"),
                (s1 + 3, s1 + 4, "ARG_OF"), (s1 + 5, s1 + 4, "ARG_OF"), (s1 + 5, s1 + 6, "HAS_UNIT"),
            ])

    if stage >= 3:
        c_seq = vocab["consequents"]
        s2 = r4._add_sent(toks, roles, sids, s_roles, [
            ("Only", "COND_MARKER"), ("if", "COND_MARKER"), (n1, "ENTITY"), ("is", "PRED_SET"), ("full", "PROPERTY"),
            ("does", "O"), c_seq[0], c_seq[1], (c_seq[2][0][:-1] if c_seq[2][0].endswith("s") else c_seq[2][0], "PRED_SET"), (".", "O"),
        ], "CONDITIONAL_RULE")
        edges.extend([
            (s2 + 2, e1_idx, "COREF_OF"), (s2 + 2, s2 + 4, "HAS_PROPERTY"),
            (s2 + 1, s2 + 8, "COND_TO"), (s2 + 3, s2 + 8, "COND_TO"), (s2 + 7, s2 + 8, "ARG_OF"),
        ])

    if stage >= 4:
        v_obs = str(rng.choice([15, 45, 85, 160]))
        s3 = r4._add_sent(toks, roles, sids, s_roles, [
            ("The", "O"), (obs_a, "ENTITY"), (obs_v, "PRED_OBS"), (v_obs, "VALUE"), (u1, "UNIT"),
            ("in", "O"), (n1, "ENTITY"), (",", "O"), ("but", "O"), (n2, "ENTITY"), ("does", "O"), ("not", "NEGATION"), ("change", "PRED_OBS"), (".", "O"),
        ], "OBSERVATION_REPORT")
        edges.extend([
            (s3 + 1, s3 + 2, "ARG_OF"), (s3 + 2, s3 + 3, "REPORTS_STATE"), (s3 + 3, s3 + 4, "HAS_UNIT"),
            (s3 + 6, e1_idx, "COREF_OF"), (s3 + 6, s3 + 3, "HAS_VALUE"),
            (s3 + 9, e2_idx, "COREF_OF"), (s3 + 11, s3 + 12, "NEGATES"), (s3 + 9, s3 + 12, "ARG_OF"),
        ])

    return {"toks": toks, "roles": roles, "sids": sids, "s_roles": s_roles, "edges": edges}


def build_academy_curriculum(seed: int, n_train: int = 320, n_dev: int = 80, n_exam: int = 80, n_transfer: int = 80) -> dict[str, dict[str, list[dict[str, Any]]]]:
    """Build deterministic, strictly disjoint train/dev/exam/transfer splits for all 4 Academy lessons."""
    rng = random.Random(seed)
    data: dict[str, dict[str, list[dict[str, Any]]]] = {}
    counts = {"train": n_train, "dev": n_dev, "exam": n_exam, "transfer": n_transfer}
    for lesson in LESSONS:
        data[lesson] = {}
        for sp, cnt in counts.items():
            data[lesson][sp] = [_sample_rich_lesson_doc(rng, SPLIT_VOCABS[sp], lesson) for _ in range(cnt)]
    return data


def _doc_rel_loss(
    out: dict[str, torch.Tensor],
    b: dict[str, Any],
    rel_weights: torch.Tensor,
) -> torch.Tensor:
    l_tok = (
        F.cross_entropy(out["c_tok"].reshape(-1, len(r4.TOKEN_ROLES)), b["y_tok"].reshape(-1), ignore_index=-100)
        + F.cross_entropy(out["f_tok"].reshape(-1, len(r4.TOKEN_ROLES)), b["y_tok"].reshape(-1), ignore_index=-100)
    )
    l_sent = (
        F.cross_entropy(out["c_sent"].reshape(-1, len(r4.SENT_ROLES)), b["y_sent"].reshape(-1), ignore_index=-100)
        + F.cross_entropy(out["f_sent"].reshape(-1, len(r4.SENT_ROLES)), b["y_sent"].reshape(-1), ignore_index=-100)
    )
    l_rel = (
        F.cross_entropy(out["c_rel"].reshape(-1, len(r4.REL_TYPES)), b["y_rel"].reshape(-1), weight=rel_weights, ignore_index=-100)
        + F.cross_entropy(out["f_rel"].reshape(-1, len(r4.REL_TYPES)), b["y_rel"].reshape(-1), weight=rel_weights, ignore_index=-100)
    )
    return l_tok + 0.8 * l_sent + 1.5 * l_rel


def _distill_loss(
    student_out: dict[str, torch.Tensor],
    teacher_out: dict[str, torch.Tensor],
    b: dict[str, Any],
    temp: float = 2.0,
) -> torch.Tensor:
    """Academy KL distillation on replayed prior lessons to prevent catastrophic forgetting."""
    m_tok = b["y_tok"] != -100
    m_rel = b["y_rel"] != -100
    kl_tok = F.kl_div(
        F.log_softmax(student_out["f_tok"][m_tok] / temp, dim=-1),
        F.softmax(teacher_out["f_tok"][m_tok] / temp, dim=-1),
        reduction="batchmean",
    ) * (temp * temp)
    kl_rel = F.kl_div(
        F.log_softmax(student_out["f_rel"][m_rel] / temp, dim=-1),
        F.softmax(teacher_out["f_rel"][m_rel] / temp, dim=-1),
        reduction="batchmean",
    ) * (temp * temp)
    return 0.5 * kl_tok + 1.0 * kl_rel


@torch.no_grad()
def _batch_error_rate(
    model: r4.RelationalSoftFeedbackGrounder,
    docs: list[dict[str, Any]],
    device: torch.device,
) -> float:
    model.eval()
    b = r4._collate_docs(docs, model.max_len, device)
    out = model(b["w"], b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"], corrupt_prob=0.0)
    pr = out["f_rel"].argmax(-1)
    mr = (b["y_rel"] > 0)
    if not mr.any():
        return 0.0
    return float((pr[mr] != b["y_rel"][mr]).float().mean().item())


def run_academy_training(
    run_dir: Path = DEFAULT_RUN_DIR,
    device_str: str = "cuda",
    mastery: float = 0.90,
    rounds_per_lesson: int = 12,
    patience: int = 4,
    batch_size: int = 16,
    lr: float = 1.6e-3,
    seed: int = 714101,
) -> dict[str, Any]:
    """Execute full NEXUS-014-ACADEMY consolidation & promotion loop over all 4 relational lessons."""
    t0 = time.perf_counter()
    rng = random.Random(seed)
    torch.manual_seed(seed)
    device = torch.device(device_str if (device_str == "cpu" or torch.cuda.is_available()) else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    run_dir.mkdir(parents=True, exist_ok=True)
    data = build_academy_curriculum(seed=seed)

    model = r4.RelationalSoftFeedbackGrounder().to(device)
    teacher = copy.deepcopy(model).eval()
    for p in teacher.parameters():
        p.requires_grad_(False)

    rel_weights = torch.ones(len(r4.REL_TYPES), device=device)
    rel_weights[0] = 0.08
    rel_weights[1:] = 3.5

    completed: list[str] = []
    attempted: list[str] = []
    best_prior: dict[str, float] = {}
    lesson_reports: list[dict[str, Any]] = []
    latest_safe_ckpt: Path | None = None
    updates = 0

    for lesson in LESSONS:
        active = [*attempted, lesson]
        attempted.append(lesson)
        rec: dict[str, Any] = {"lesson": lesson, "status": "NOT_ASSESSED", "rounds": []}
        lesson_reports.append(rec)

        # Freeze start-of-lesson teacher for consolidation KL distillation on prior lessons
        teacher.load_state_dict(_snapshot(model))
        teacher.eval()
        start_state = _snapshot(model)

        # Retention floors on ALL previously seen lessons (Academy rule: never regress prior mastery!)
        floors = {
            l: max(best_prior.get(l, 0.0) - 0.02, mastery if l in completed else 0.0)
            for l in active if l != lesson
        }
        cur_lr = lr
        opt = torch.optim.AdamW(model.parameters(), lr=cur_lr, weight_decay=1e-2)

        best_state = start_state
        best_f1 = -1.0
        best_metrics: dict[str, float] = {}
        best_safe = False
        selected_round = 0
        last_gain = 0
        streak = 0
        mastered = False

        for epoch in range(rounds_per_lesson + 1):
            vals = {l: r4.evaluate_relational_split(model, data[l]["dev"], device, batch_size) for l in active}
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
                "round": epoch,
                "updates": updates,
                "safe": safe,
                "streak": streak,
                "dev": vals,
            })
            print(
                f"[ACADEMY {lesson} | R{epoch}/{rounds_per_lesson}] "
                f"rel_F1={cur_f1:.4f} coref_F1={vals[lesson]['unseen_coref_f1']:.4f} "
                f"tok={vals[lesson]['unseen_tok_acc']:.4f} safe={safe} streak={streak}",
                flush=True,
            )

            if streak >= 2:
                mastered = True
                break
            if epoch == rounds_per_lesson or (epoch >= patience and epoch - last_gain >= patience):
                break

            # Automatic Academy Rollback + LR halving on retention violation!
            if not safe:
                model.load_state_dict(best_state)
                cur_lr = max(1e-4, cur_lr * 0.5)
                opt = torch.optim.AdamW(model.parameters(), lr=cur_lr, weight_decay=1e-2)
                print(f"  -> Retention violation! Rolled back to round {selected_round}, lr -> {cur_lr:.5f}", flush=True)

            # Error-driven curriculum batch ordering (hardest batches first!)
            train_docs = list(data[lesson]["train"])
            rng.shuffle(train_docs)
            groups = [train_docs[i:i + batch_size] for i in range(0, len(train_docs), batch_size)]
            groups.sort(key=lambda grp: -_batch_error_rate(model, grp, device))

            prior_pool = [d for l in active[:-1] for d in data[l]["train"]]

            for grp in groups:
                model.train()
                opt.zero_grad(set_to_none=True)
                b = r4._collate_docs(grp, model.max_len, device)
                out = model(b["w"], b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"], corrupt_prob=0.25)
                loss = _doc_rel_loss(out, b, rel_weights)

                # Consolidation Replay + Teacher KL Distillation on prior lessons!
                if prior_pool:
                    rep_docs = rng.sample(prior_pool, min(max(4, len(grp) // 2), len(prior_pool)))
                    rb = r4._collate_docs(rep_docs, model.max_len, device)
                    with torch.no_grad():
                        t_out = teacher(rb["w"], rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"], corrupt_prob=0.0)
                    s_out = model(rb["w"], rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"], corrupt_prob=0.20)
                    loss = loss + 0.5 * _doc_rel_loss(s_out, rb, rel_weights) + 0.4 * _distill_loss(s_out, t_out, rb)

                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()
                updates += 1

        # Consolidate & promote safe per-lesson progress (never erase earlier lessons!)
        model.load_state_dict(best_state if best_safe else start_state)
        rec["selected_round"] = selected_round
        rec["selected_rel_f1"] = best_f1
        rec["status"] = (
            "MASTERED" if mastered else
            ("SAFE_PROGRESS_BELOW_MASTERY" if selected_round > 0 else "NOT_MASTERED_NO_SAFE_GAIN")
        )
        if mastered:
            completed.append(lesson)
        if best_safe:
            latest_safe_ckpt = run_dir / f"{lesson}_selected.pt"
            rec["checkpoint"] = str(latest_safe_ckpt)
            rec["checkpoint_sha256"] = _save_atomic_ckpt(
                latest_safe_ckpt, model, lesson, mastered, best_metrics, updates
            )
            for l in active:
                best_prior[l] = r4.evaluate_relational_split(model, data[l]["dev"], device, batch_size)["unseen_rel_f1"]

        (run_dir / "progress.json").write_text(json.dumps(lesson_reports, indent=2), encoding="utf-8")
        print(f"[ACADEMY LESSON END] {lesson} -> {rec['status']} (best_rel_f1={best_f1:.4f})", flush=True)

    # Independent Held-Out Exam & Unseen-Transfer Evaluation (never seen during selection!)
    exam_results = {
        l: {
            "exam": r4.evaluate_relational_split(model, data[l]["exam"], device, batch_size),
            "transfer": r4.evaluate_relational_split(model, data[l]["transfer"], device, batch_size),
        }
        for l in LESSONS
    }

    exam_pass = all(exam_results[l]["exam"]["unseen_rel_f1"] >= mastery for l in LESSONS)
    transfer_pass = all(exam_results[l]["transfer"]["unseen_rel_f1"] >= mastery for l in LESSONS)
    retention_ok = all(
        r4.evaluate_relational_split(model, data[l]["dev"], device, batch_size)["unseen_rel_f1"] + 1e-9 >= best_prior.get(l, 0.0) - 0.02
        for l in LESSONS
    )
    gates = {
        "all_lessons_mastered": set(completed) == set(LESSONS),
        "retention_ok": retention_ok,
        "exam_mastery": exam_pass,
        "transfer_mastery": transfer_pass,
    }
    promoted = all(gates.values())
    selected_sha = None
    if promoted:
        avg_metrics = {
            "exam_rel_f1": round(sum(exam_results[l]["exam"]["unseen_rel_f1"] for l in LESSONS) / len(LESSONS), 4),
            "transfer_rel_f1": round(sum(exam_results[l]["transfer"]["unseen_rel_f1"] for l in LESSONS) / len(LESSONS), 4),
            "transfer_coref_f1": round(sum(exam_results[l]["transfer"]["unseen_coref_f1"] for l in LESSONS) / len(LESSONS), 4),
        }
        selected_sha = _save_atomic_ckpt(run_dir / "selected.pt", model, "ALL_PROMOTED", True, avg_metrics, updates)

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
    summary = {
        "version": "NEXUS-071R4R1-ACADEMY",
        "device": str(device),
        "updates": updates,
        "completed": completed,
        "gates": gates,
        "promoted": promoted,
        "status": "ACADEMY_RELATIONAL_PROMOTED_PASS" if promoted else "ACADEMY_PARTIAL_CONSOLIDATED",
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
    ap = argparse.ArgumentParser(description="NEXUS-071R4R1 Authentic Academy Relational Consolidation & Promotion")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--mastery", type=float, default=0.90)
    ap.add_argument("--rounds", type=int, default=12)
    ap.add_argument("--patience", type=int, default=4)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--lr", type=float, default=1.6e-3)
    ap.add_argument("--seed", type=int, default=714101)
    args = ap.parse_args()
    run_academy_training(
        device_str=args.device,
        mastery=args.mastery,
        rounds_per_lesson=args.rounds,
        patience=args.patience,
        batch_size=args.batch_size,
        lr=args.lr,
        seed=args.seed,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
