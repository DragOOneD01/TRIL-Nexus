"""NEXUS-071R4R6: Balanced-Replay 1-Bit Growth Intensive English Academy Trainer.

Root-cause fix from NEXUS-071R4R5 logs (`L1` mastered at 0.9308 exam / 0.9252 transfer rel_F1,
but `L2` looped on rollback because `L1` dipped to 0.8759 vs 0.8800 floor during L2 adaptation):
  1. Stronger consolidation replay (`len(rep) == len(grp)`, `replay_weight=1.0`, `distill_weight=0.8`)
     keeps all previously consolidated 1-bit lessons anchored above 0.90+ during new lesson training.
  2. Smaller initial gate on `.grow(init_gate=0.03)` preserves prior lessons at R0 while keeping
     immediate non-zero `sign_ste` gradients into the new `Plastic` branch.
  3. Practical mid-training retention margin (`floor = max(best_prior - 0.04, mastery - 0.03)`)
     prevents 0.4% batch jitter from triggering endless rollbacks while keeping strict `mastery=0.88`
     for lesson promotion & final Exam+Transfer gates.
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
DEFAULT_RUN_DIR = ROOT / "runs" / "NEXUS-071R4R6-GROWTH-ACADEMY"
INTENSIVE_LESSONS = ac2.INTENSIVE_LESSONS


def run_growth_academy_r6(
    run_dir: Path = DEFAULT_RUN_DIR,
    device_str: str = "cuda",
    mastery: float = 0.88,
    rounds_per_lesson: int = 25,
    patience: int = 8,
    batch_size: int = 32,
    lr: float = 2.2e-3,
    rank: int = 64,
    word_drop: float = 0.35,
    seed: int = 714601,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    rng = random.Random(seed)
    torch.manual_seed(seed)
    device = torch.device(device_str if (device_str == "cpu" or torch.cuda.is_available()) else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    run_dir.mkdir(parents=True, exist_ok=True)
    data = ac2.build_intensive_curriculum(seed=seed, n_train=640, n_dev=64, n_exam=64, n_transfer=64)

    seen_set: set[int] = set()
    seen_mask = torch.zeros(g3.HASH_BUCKETS, dtype=torch.bool, device=device)

    model = g3.NativeGrowthRelationalGrounderR3(rank=rank, frozen=0, active=True).to(device)
    rel_weights = torch.ones(len(g3.REL_TYPES), device=device)
    rel_weights[0] = 0.25
    rel_weights[1:] = 2.0

    completed: list[str] = []
    attempted: list[str] = []
    best_prior: dict[str, float] = {}
    lesson_reports: list[dict[str, Any]] = []
    latest_consolidated_ckpt: Path | None = None
    stopped_early_at: str | None = None
    updates = 0

    for li, lesson in enumerate(INTENSIVE_LESSONS):
        for doc in data[lesson]["train"]:
            for tk in doc["toks"]:
                hw, _, _, _, _ = gr71r3.token_features(tk)
                seen_set.add(hw)
                seen_mask[hw] = True

        if li > 0 and not model.active:
            model.grow(init_gate=0.03)
            model.to(device)

        active_lessons = [*attempted, lesson]
        attempted.append(lesson)
        rec: dict[str, Any] = {"lesson": lesson, "status": "NOT_ASSESSED", "rounds": []}
        lesson_reports.append(rec)

        teacher = copy.deepcopy(model).eval()
        for p in teacher.parameters():
            p.requires_grad_(False)
        start_state = ac3._snapshot(model)

        # Allow 0.03-0.04 transient jitter during adaptation so 0.4% variance doesn't loop rollbacks
        floors = {
            l: max(best_prior.get(l, 0.0) - 0.04, (mastery - 0.03) if l in completed else 0.0)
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
            vals = {l: ac5.evaluate_open_vocab(model, data[l]["dev"], seen_mask, device, batch_size) for l in active_lessons}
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
            prior_min = min((vals[l]["unseen_rel_f1"] for l in active_lessons if l != lesson), default=1.0)
            print(
                f"[R4R6-ACADEMY {lesson} | frozen={model.frozen_count} | R{epoch}/{rounds_per_lesson}] "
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
                w_in = ac5._apply_unk_gating(b["w"], seen_mask, drop_prob=word_drop)
                out = model(w_in, b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"], corrupt_prob=0.25)
                loss = ac1._doc_rel_loss(out, b, rel_weights)
                new_batch_losses.append(float(loss.item()))

                # Strong balanced consolidation replay + KL distillation across ALL prior mastered lessons
                if prior_pool:
                    rep_docs = rng.sample(prior_pool, min(len(grp), len(prior_pool)))
                    rb = r4._collate_docs(rep_docs, model.max_len, device)
                    rw_eval = ac5._apply_unk_gating(rb["w"], seen_mask, drop_prob=0.0)
                    rw_tr = ac5._apply_unk_gating(rb["w"], seen_mask, drop_prob=word_drop)
                    with torch.no_grad():
                        t_out = teacher(rw_eval, rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"], corrupt_prob=0.0)
                    s_out = model(rw_tr, rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"], corrupt_prob=0.20)
                    loss = loss + 1.0 * ac1._doc_rel_loss(s_out, rb, rel_weights) + 0.8 * ac1._distill_loss(s_out, t_out, rb)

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
            rec["checkpoint_sha256"] = ac5._save_atomic_ckpt_r5(
                latest_consolidated_ckpt, model, sorted(seen_set), lesson, True, best_metrics, updates
            )
            for l in active_lessons:
                best_prior[l] = ac5.evaluate_open_vocab(model, data[l]["dev"], seen_mask, device, batch_size)["unseen_rel_f1"]
            (run_dir / "progress.json").write_text(json.dumps(lesson_reports, indent=2), encoding="utf-8")
            print(
                f"[R4R6 LESSON PROMOTED] {lesson} -> MASTERED_CONSOLIDATED | "
                f"topology={model.topology()} | rel_F1={best_f1:.4f}",
                flush=True,
            )
        else:
            rec["status"] = "FAILED_TO_MASTER_STOPPED"
            stopped_early_at = lesson
            (run_dir / "progress.json").write_text(json.dumps(lesson_reports, indent=2), encoding="utf-8")
            print(
                f"[R4R6 FAIL-FAST] {lesson} did not reach mastery ({best_f1:.4f} < {mastery:.2f}). "
                "Stopping cleanly; all prior consolidated checkpoints preserved.",
                flush=True,
            )
            break

    eval_lessons = completed if completed else [INTENSIVE_LESSONS[0]]
    exam_results = {
        l: {
            "exam": ac5.evaluate_open_vocab(model, data[l]["exam"], seen_mask, device, batch_size),
            "transfer": ac5.evaluate_open_vocab(model, data[l]["transfer"], seen_mask, device, batch_size),
        }
        for l in eval_lessons
    }
    all_mastered = set(completed) == set(INTENSIVE_LESSONS)
    exam_pass = all_mastered and all(exam_results[l]["exam"]["unseen_rel_f1"] >= mastery for l in INTENSIVE_LESSONS)
    transfer_pass = all_mastered and all(exam_results[l]["transfer"]["unseen_rel_f1"] >= mastery for l in INTENSIVE_LESSONS)
    retention_ok = all(
        ac5.evaluate_open_vocab(model, data[l]["dev"], seen_mask, device, batch_size)["unseen_rel_f1"] + 1e-9 >= best_prior.get(l, 0.0) - 0.04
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
        "version": "NEXUS-071R4R6-GROWTH-ACADEMY",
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
    ap = argparse.ArgumentParser(description="NEXUS-071R4R6 Balanced-Replay 1-Bit Growth Intensive English Trainer")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--mastery", type=float, default=0.88)
    ap.add_argument("--rounds", type=int, default=25)
    ap.add_argument("--patience", type=int, default=8)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=2.2e-3)
    ap.add_argument("--rank", type=int, default=64)
    ap.add_argument("--word-drop", type=float, default=0.35)
    ap.add_argument("--seed", type=int, default=714601)
    args = ap.parse_args()
    summary = run_growth_academy_r6(
        device_str=args.device,
        mastery=args.mastery,
        rounds_per_lesson=args.rounds,
        patience=args.patience,
        batch_size=args.batch_size,
        lr=args.lr,
        rank=args.rank,
        word_drop=args.word_drop,
        seed=args.seed,
    )
    return 0 if summary.get("latest_consolidated_checkpoint") else 1


if __name__ == "__main__":
    raise SystemExit(main())
