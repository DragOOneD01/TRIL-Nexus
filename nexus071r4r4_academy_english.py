"""NEXUS-071R4R4: Balanced-Weight + Adaptive-LR Native 1-Bit Growth Intensive English Academy Trainer.

Reuses `nexus071r4r3_growth_grounder.NativeGrowthRelationalGrounderR3` (which achieved 0.9307 transfer
rel_F1 and 0.9589 transfer coref_F1 in 50s and 203.8 MB VRAM on L1) and fixes the 2 remaining tuning issues:
  1. Balanced relation class weights (`NONE=0.35`, `REL=1.5`, ratio 4.3x instead of 43.75x) to eliminate
     false-positive over-prediction that capped dev rel_F1 at 0.859.
  2. Automatic plateau LR decay (`cur_lr *= 0.65` after 2 stagnant rounds) + non-zero exit code if
     no consolidated checkpoint was produced.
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

import nexus071r4_relational_grounder as r4
import nexus071r4r1_academy_trainer as ac1
import nexus071r4r2_academy_english as ac2
import nexus071r4r3_academy_english as ac3
import nexus071r4r3_growth_grounder as g3

ROOT = Path(__file__).resolve().parent
DEFAULT_RUN_DIR = ROOT / "runs" / "NEXUS-071R4R4-GROWTH-ACADEMY"
INTENSIVE_LESSONS = ac2.INTENSIVE_LESSONS


def run_growth_academy_r4(
    run_dir: Path = DEFAULT_RUN_DIR,
    device_str: str = "cuda",
    mastery: float = 0.88,
    rounds_per_lesson: int = 25,
    patience: int = 8,
    batch_size: int = 32,
    lr: float = 2.0e-3,
    rank: int = 64,
    seed: int = 714401,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    rng = random.Random(seed)
    torch.manual_seed(seed)
    device = torch.device(device_str if (device_str == "cpu" or torch.cuda.is_available()) else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    run_dir.mkdir(parents=True, exist_ok=True)
    data = ac2.build_intensive_curriculum(seed=seed, n_train=640, n_dev=64, n_exam=64, n_transfer=64)

    model = g3.NativeGrowthRelationalGrounderR3(rank=rank, frozen=0, active=True).to(device)
    # Balanced relation weights (ratio 4.3x instead of 43.75x -> high precision AND high recall!)
    rel_weights = torch.ones(len(g3.REL_TYPES), device=device)
    rel_weights[0] = 0.35
    rel_weights[1:] = 1.5

    completed: list[str] = []
    attempted: list[str] = []
    best_prior: dict[str, float] = {}
    lesson_reports: list[dict[str, Any]] = []
    latest_consolidated_ckpt: Path | None = None
    stopped_early_at: str | None = None
    updates = 0

    for li, lesson in enumerate(INTENSIVE_LESSONS):
        if li > 0 and not model.active:
            model.grow(init_gate=0.15)
            model.to(device)

        active_lessons = [*attempted, lesson]
        attempted.append(lesson)
        rec: dict[str, Any] = {"lesson": lesson, "status": "NOT_ASSESSED", "rounds": []}
        lesson_reports.append(rec)

        teacher = copy.deepcopy(model).eval()
        for p in teacher.parameters():
            p.requires_grad_(False)
        start_state = ac3._snapshot(model)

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
        stagnant = 0
        streak = 0
        mastered = False

        train_docs = list(data[lesson]["train"])
        batch_losses: list[float] = []

        for epoch in range(rounds_per_lesson + 1):
            vals = {l: r4.evaluate_relational_split(model, data[l]["dev"], device, batch_size) for l in active_lessons}
            safe = all(vals[l]["unseen_rel_f1"] + 1e-9 >= floor for l, floor in floors.items())
            cur_f1 = vals[lesson]["unseen_rel_f1"]
            qualified = safe and cur_f1 >= mastery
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

            rec["rounds"].append({
                "round": epoch, "updates": updates, "safe": safe, "streak": streak, "dev": vals,
            })
            print(
                f"[R4R4-ACADEMY {lesson} | frozen={model.frozen_count} | R{epoch}/{rounds_per_lesson}] "
                f"rel_F1={cur_f1:.4f} coref_F1={vals[lesson]['unseen_coref_f1']:.4f} "
                f"tok={vals[lesson]['unseen_tok_acc']:.4f} sent={vals[lesson]['unseen_sent_acc']:.4f} "
                f"safe={safe} streak={streak}",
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
                stagnant = 0
                print(f"  -> Retention rollback to R{selected_round}; lr -> {cur_lr:.5f}", flush=True)
            elif stagnant >= 2 and cur_lr > 3e-4:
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
                out = model(b["w"], b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"], corrupt_prob=0.25)
                loss = ac1._doc_rel_loss(out, b, rel_weights)
                new_batch_losses.append(float(loss.item()))

                if prior_pool:
                    rep_docs = rng.sample(prior_pool, min(max(8, len(grp) // 2), len(prior_pool)))
                    rb = r4._collate_docs(rep_docs, model.max_len, device)
                    with torch.no_grad():
                        t_out = teacher(rb["w"], rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"], corrupt_prob=0.0)
                    s_out = model(rb["w"], rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"], corrupt_prob=0.20)
                    loss = loss + 0.5 * ac1._doc_rel_loss(s_out, rb, rel_weights) + 0.35 * ac1._distill_loss(s_out, t_out, rb)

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
            latest_consolidated_ckpt = run_dir / f"{lesson}_consolidated.pt"
            rec["status"] = "MASTERED_CONSOLIDATED"
            rec["topology"] = model.topology()
            rec["checkpoint"] = str(latest_consolidated_ckpt)
            rec["checkpoint_sha256"] = ac3._save_atomic_ckpt_r3(
                latest_consolidated_ckpt, model, lesson, True, best_metrics, updates
            )
            for l in active_lessons:
                best_prior[l] = r4.evaluate_relational_split(model, data[l]["dev"], device, batch_size)["unseen_rel_f1"]
            (run_dir / "progress.json").write_text(json.dumps(lesson_reports, indent=2), encoding="utf-8")
            print(
                f"[R4R4 LESSON PROMOTED] {lesson} -> MASTERED_CONSOLIDATED | "
                f"topology={model.topology()} | rel_F1={best_f1:.4f}",
                flush=True,
            )
        else:
            rec["status"] = "FAILED_TO_MASTER_STOPPED"
            stopped_early_at = lesson
            (run_dir / "progress.json").write_text(json.dumps(lesson_reports, indent=2), encoding="utf-8")
            print(
                f"[R4R4 FAIL-FAST] {lesson} did not reach mastery ({best_f1:.4f} < {mastery:.2f}). "
                "Stopping cleanly without consolidating unmastered noise.",
                flush=True,
            )
            break

    eval_lessons = completed if completed else [INTENSIVE_LESSONS[0]]
    exam_results = {
        l: {
            "exam": r4.evaluate_relational_split(model, data[l]["exam"], device, batch_size),
            "transfer": r4.evaluate_relational_split(model, data[l]["transfer"], device, batch_size),
        }
        for l in eval_lessons
    }
    all_mastered = set(completed) == set(INTENSIVE_LESSONS)
    exam_pass = all_mastered and all(exam_results[l]["exam"]["unseen_rel_f1"] >= mastery for l in INTENSIVE_LESSONS)
    transfer_pass = all_mastered and all(exam_results[l]["transfer"]["unseen_rel_f1"] >= mastery for l in INTENSIVE_LESSONS)
    retention_ok = all(
        r4.evaluate_relational_split(model, data[l]["dev"], device, batch_size)["unseen_rel_f1"] + 1e-9 >= best_prior.get(l, 0.0) - 0.025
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
        selected_sha = ac3._save_atomic_ckpt_r3(run_dir / "selected.pt", model, "ALL_6_CONSOLIDATED", True, avg_metrics, updates)

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
    summary = {
        "version": "NEXUS-071R4R4-GROWTH-ACADEMY",
        "device": str(device),
        "updates": updates,
        "topology": model.topology(),
        "completed": completed,
        "stopped_early_at": stopped_early_at,
        "gates": gates,
        "promoted": promoted,
        "status": "GROWTH_ACADEMY_PROMOTED_PASS" if promoted else "GROWTH_ACADEMY_STOPPED_EARLY",
        "selected_ckpt": str(run_dir / "selected.pt") if promoted else None,
        "selected_sha256": selected_sha,
        "latest_consolidated_checkpoint": str(latest_consolidated_ckpt) if latest_consolidated_ckpt else None,
        "exam_and_transfer": exam_results,
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-071R4R4 Balanced Native 1-Bit Growth Intensive English Trainer")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--mastery", type=float, default=0.88)
    ap.add_argument("--rounds", type=int, default=25)
    ap.add_argument("--patience", type=int, default=8)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=2.0e-3)
    ap.add_argument("--rank", type=int, default=64)
    ap.add_argument("--seed", type=int, default=714401)
    args = ap.parse_args()
    summary = run_growth_academy_r4(
        device_str=args.device,
        mastery=args.mastery,
        rounds_per_lesson=args.rounds,
        patience=args.patience,
        batch_size=args.batch_size,
        lr=args.lr,
        rank=args.rank,
        seed=args.seed,
    )
    return 0 if summary.get("latest_consolidated_checkpoint") else 1


if __name__ == "__main__":
    raise SystemExit(main())
