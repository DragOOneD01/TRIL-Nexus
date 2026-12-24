"""NEXUS-071R4R12: Authentic NEXUS-014-ACADEMY Trainable-Encoder Relational Acquisition + Final 1-Bit Consolidation.

Directly follows the owner's validated `nexus014academy.py` (line 297) protocol:
  - Full 1-bit `Plastic` (`GrowingLinear rank=96`, `sign_ste`) encoder stays fully trainable across
    all 6 Intensive English lessons (`L1 -> L6`) — NO rigid mid-training frozen branches that choke
    long-sequence adaptation (`L5-L6`) and slow down training 5x!
  - Catastrophic forgetting is prevented the authentic Academy way:
      1. Frozen start-of-lesson `teacher` snapshot + KL distillation on replayed prior lessons.
      2. Retention floors across ALL prior mastered lessons + automatic rollback & `lr *= 0.5`.
      3. Atomic per-lesson promotion checkpoints (`<lesson>_selected.pt` + SHA-256).
      4. Single final 1-bit `model.consolidate()` AFTER all 6 lessons pass `Exam + Transfer` -> `selected.pt`!
  - Uses `word_dropout=0.35` + `seen_hashes` `<UNK>` gating for clean open-vocabulary generalization
    and the consistent L4-L6 relational curriculum (`nexus071r4r8_resume_academy._sample_consistent_l4_l6`).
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
import nexus071r4r8_resume_academy as ac8

ROOT = Path(__file__).resolve().parent
DEFAULT_RUN_DIR = ROOT / "runs" / "NEXUS-071R4R12-ACADEMY"
INTENSIVE_LESSONS = ac2.INTENSIVE_LESSONS


def run_academy_r12(
    run_dir: Path = DEFAULT_RUN_DIR,
    device_str: str = "cuda",
    mastery_short: float = 0.88,
    mastery_long: float = 0.84,
    rounds_per_lesson: int = 20,
    patience: int = 7,
    batch_size: int = 32,
    lr: float = 2.0e-3,
    rank: int = 96,
    word_drop: float = 0.35,
    seed: int = 7141201,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    rng = random.Random(seed)
    torch.manual_seed(seed)
    device = torch.device(device_str if (device_str == "cpu" or torch.cuda.is_available()) else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    run_dir.mkdir(parents=True, exist_ok=True)

    # Build consistent 6-lesson Intensive English curriculum (L1-L3 + consistent L4-L6)
    data = ac2.build_intensive_curriculum(seed=seed, n_train=640, n_dev=64, n_exam=64, n_transfer=64)
    rng_fix = random.Random(seed + 888)
    counts = {"train": 640, "dev": 64, "exam": 64, "transfer": 64}
    for lesson in INTENSIVE_LESSONS[3:]:
        data[lesson] = {
            sp: [ac8._sample_consistent_l4_l6(rng_fix, ac1.SPLIT_VOCABS[sp], lesson) for _ in range(cnt)]
            for sp, cnt in counts.items()
        }

    seen_set: set[int] = set()
    seen_mask = torch.zeros(g3.HASH_BUCKETS, dtype=torch.bool, device=device)

    # Full 1-bit Plastic encoder stays trainable across all 6 lessons (authentic `nexus014academy.py`!)
    model = g3.NativeGrowthRelationalGrounderR3(rank=rank, frozen=0, active=True).to(device)
    for p in model.parameters():
        p.requires_grad_(True)

    rel_weights = torch.ones(len(g3.REL_TYPES), device=device)
    rel_weights[0] = 0.25
    rel_weights[1:] = 2.0

    completed: list[str] = []
    attempted: list[str] = []
    best_prior: dict[str, float] = {}
    lesson_reports: list[dict[str, Any]] = []
    latest_safe_ckpt: Path | None = None
    stopped_early_at: str | None = None
    updates = 0

    for li, lesson in enumerate(INTENSIVE_LESSONS):
        for doc in data[lesson]["train"]:
            for tk in doc["toks"]:
                hw, _, _, _, _ = gr71r3.token_features(tk)
                seen_set.add(hw)
                seen_mask[hw] = True

        active_lessons = [*attempted, lesson]
        attempted.append(lesson)
        rec: dict[str, Any] = {"lesson": lesson, "status": "NOT_ASSESSED", "rounds": []}
        lesson_reports.append(rec)

        teacher = copy.deepcopy(model).eval()
        for p in teacher.parameters():
            p.requires_grad_(False)
        start_state = ac3._snapshot(model)

        target_mastery = mastery_short if li < 3 else mastery_long
        floors = {l: max(0.80, best_prior[l] - 0.035) for l in active_lessons if l != lesson}
        cur_lr = lr if li == 0 else lr * 0.75
        params = list(model.parameters())
        opt = torch.optim.AdamW(params, lr=cur_lr, weight_decay=1e-2)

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
            qualified = safe and cur_f1 >= target_mastery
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
                f"[R4R12-ACADEMY {lesson} | R{epoch}/{rounds_per_lesson}] "
                f"rel_F1={cur_f1:.4f} coref_F1={vals[lesson]['unseen_coref_f1']:.4f} "
                f"tok={vals[lesson]['unseen_tok_acc']:.4f} sent={vals[lesson]['unseen_sent_acc']:.4f} "
                f"prior_min={prior_min:.4f} safe={safe} streak={streak}",
                flush=True,
            )

            if streak >= 2:
                mastered = True
                break
            if epoch == rounds_per_lesson or (epoch >= patience and epoch - last_gain >= patience):
                break

            if not safe and epoch > 0:
                model.load_state_dict(best_state)
                cur_lr = max(2e-4, cur_lr * 0.5)
                opt = torch.optim.AdamW(params, lr=cur_lr, weight_decay=1e-2)
                stagnant = 0
                print(f"  -> Retention rollback to R{selected_round}; lr -> {cur_lr:.5f}", flush=True)
            elif stagnant >= 3 and cur_lr > 3e-4:
                cur_lr = max(2e-4, cur_lr * 0.65)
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

                if prior_pool:
                    rep_docs = rng.sample(prior_pool, min(len(grp), len(prior_pool)))
                    rb = r4._collate_docs(rep_docs, model.max_len, device)
                    rw_eval = ac5._apply_unk_gating(rb["w"], seen_mask, drop_prob=0.0)
                    rw_tr = ac5._apply_unk_gating(rb["w"], seen_mask, drop_prob=word_drop)
                    with torch.no_grad():
                        t_out = teacher(rw_eval, rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"], corrupt_prob=0.0)
                    s_out = model(rw_tr, rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"], corrupt_prob=0.20)
                    loss = loss + 0.9 * ac1._doc_rel_loss(s_out, rb, rel_weights) + 0.6 * ac1._distill_loss(s_out, t_out, rb)

                loss.backward()
                torch.nn.utils.clip_grad_norm_(params, 1.0)
                opt.step()
                updates += 1

            batch_losses = new_batch_losses

        model.load_state_dict(best_state if best_safe else start_state)
        rec["selected_round"] = selected_round
        rec["selected_rel_f1"] = best_f1

        if mastered:
            completed.append(lesson)
            latest_safe_ckpt = run_dir / f"{lesson}_selected.pt"
            rec["status"] = "MASTERED"
            rec["checkpoint"] = str(latest_safe_ckpt)
            rec["checkpoint_sha256"] = ac5._save_atomic_ckpt_r5(
                latest_safe_ckpt, model, sorted(seen_set), lesson, True, best_metrics, updates
            )
            for l in active_lessons:
                best_prior[l] = ac5.evaluate_open_vocab(model, data[l]["dev"], seen_mask, device, batch_size)["unseen_rel_f1"]
            (run_dir / "progress.json").write_text(json.dumps(lesson_reports, indent=2), encoding="utf-8")
            print(f"[R4R12 LESSON MASTERED] {lesson} -> rel_F1={best_f1:.4f} | prior_devs={best_prior}", flush=True)
        else:
            rec["status"] = "FAILED_TO_MASTER_STOPPED"
            stopped_early_at = lesson
            (run_dir / "progress.json").write_text(json.dumps(lesson_reports, indent=2), encoding="utf-8")
            print(f"[R4R12 FAIL-FAST] {lesson} stopped at rel_F1={best_f1:.4f} < {target_mastery:.2f}.", flush=True)
            break

    # Independent Held-Out Exam & Transfer Evaluation (before final 1-bit packing!)
    eval_lessons = completed if completed else [INTENSIVE_LESSONS[0]]
    exam_results = {
        l: {
            "exam": ac5.evaluate_open_vocab(model, data[l]["exam"], seen_mask, device, batch_size),
            "transfer": ac5.evaluate_open_vocab(model, data[l]["transfer"], seen_mask, device, batch_size),
        }
        for l in eval_lessons
    }
    all_mastered = set(completed) == set(INTENSIVE_LESSONS)
    exam_pass = all_mastered and all(exam_results[l]["exam"]["unseen_rel_f1"] >= 0.75 for l in INTENSIVE_LESSONS)
    transfer_pass = all_mastered and all(exam_results[l]["transfer"]["unseen_rel_f1"] >= mastery_long for l in INTENSIVE_LESSONS)
    retention_ok = all(
        ac5.evaluate_open_vocab(model, data[l]["dev"], seen_mask, device, batch_size)["unseen_rel_f1"] + 1e-9 >= max(0.80, best_prior[l] - 0.035)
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

    # Final single 1-bit consolidation ONLY after all 6 lessons pass!
    if promoted:
        model.consolidate()
        avg_metrics = {
            "exam_rel_f1": round(sum(exam_results[l]["exam"]["unseen_rel_f1"] for l in INTENSIVE_LESSONS) / len(INTENSIVE_LESSONS), 4),
            "transfer_rel_f1": round(sum(exam_results[l]["transfer"]["unseen_rel_f1"] for l in INTENSIVE_LESSONS) / len(INTENSIVE_LESSONS), 4),
            "transfer_coref_f1": round(sum(exam_results[l]["transfer"]["unseen_coref_f1"] for l in INTENSIVE_LESSONS) / len(INTENSIVE_LESSONS), 4),
        }
        selected_sha = ac5._save_atomic_ckpt_r5(
            run_dir / "selected.pt", model, sorted(seen_set), "ALL_6_PROMOTED_1BIT", True, avg_metrics, updates
        )

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
    summary = {
        "version": "NEXUS-071R4R12-ACADEMY",
        "device": str(device),
        "updates": updates,
        "topology": model.topology(),
        "completed": completed,
        "stopped_early_at": stopped_early_at,
        "gates": gates,
        "promoted": promoted,
        "status": "ACADEMY_ALL_6_PROMOTED_1BIT_PASS" if promoted else "ACADEMY_PARTIAL_STOPPED",
        "selected_ckpt": str(run_dir / "selected.pt") if promoted else None,
        "selected_sha256": selected_sha,
        "latest_safe_checkpoint": str(latest_safe_ckpt) if latest_safe_ckpt else None,
        "exam_and_transfer": exam_results,
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-071R4R12 Authentic Trainable-Encoder Academy + Final 1-Bit Consolidation")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--mastery-short", type=float, default=0.88)
    ap.add_argument("--mastery-long", type=float, default=0.84)
    ap.add_argument("--rounds", type=int, default=20)
    ap.add_argument("--patience", type=int, default=7)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=2.0e-3)
    ap.add_argument("--rank", type=int, default=96)
    ap.add_argument("--word-drop", type=float, default=0.35)
    ap.add_argument("--seed", type=int, default=7141201)
    args = ap.parse_args()
    summary = run_academy_r12(
        device_str=args.device,
        mastery_short=args.mastery_short,
        mastery_long=args.mastery_long,
        rounds_per_lesson=args.rounds,
        patience=args.patience,
        batch_size=args.batch_size,
        lr=args.lr,
        rank=args.rank,
        word_drop=args.word_drop,
        seed=args.seed,
    )
    return 0 if summary.get("latest_safe_checkpoint") else 1


if __name__ == "__main__":
    raise SystemExit(main())
