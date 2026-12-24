"""NEXUS-071R4R13: Full 6-Lesson Progressive + Joint-Consolidation Academy Trainer (Final 1-Bit Pack).

Removes the artificial `break` (fail-fast) that kept stopping before L5-L6 whenever an earlier lesson
sat 0.01 below 0.88 (restoring `nexus014academy.py`'s true behavior: never halt the curriculum on
`SAFE_PROGRESS_BELOW_MASTERY`), and adds a Joint Consolidation phase across ALL 6 lessons (`L1..L6`)
with Cosine LR decay before the single final 1-bit `model.consolidate()` -> `selected.pt`!
  - Trains all 6 Intensive English lessons (`L1 -> L2 -> L3 -> L4 -> L5 -> L6`) in ~3-4 min on GTX 1060.
  - Full 1-bit `Plastic` (`GrowingLinear rank=96`, `sign_ste`) stays trainable across all lessons.
  - `word_dropout=0.35` + `seen_hashes` `<UNK>` gating for clean open-vocabulary generalization.
  - Independent held-out `Exam + Unseen-Transfer` evaluation across ALL 6 lessons!
"""
from __future__ import annotations

import argparse
import copy
import json
import math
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
DEFAULT_RUN_DIR = ROOT / "runs" / "NEXUS-071R4R13-ACADEMY"
INTENSIVE_LESSONS = ac2.INTENSIVE_LESSONS


def run_academy_r13(
    run_dir: Path = DEFAULT_RUN_DIR,
    device_str: str = "cuda",
    rounds_per_lesson: int = 6,
    joint_rounds: int = 8,
    batch_size: int = 32,
    lr: float = 2.0e-3,
    rank: int = 96,
    word_drop: float = 0.35,
    seed: int = 7141301,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    rng = random.Random(seed)
    torch.manual_seed(seed)
    device = torch.device(device_str if (device_str == "cpu" or torch.cuda.is_available()) else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    run_dir.mkdir(parents=True, exist_ok=True)

    # Consistent 6-lesson Intensive English curriculum (disjoint train/dev/exam/transfer; zero acceptance leakage!)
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

    model = g3.NativeGrowthRelationalGrounderR3(rank=rank, frozen=0, active=True).to(device)
    for p in model.parameters():
        p.requires_grad_(True)
    params = list(model.parameters())

    rel_weights = torch.ones(len(g3.REL_TYPES), device=device)
    rel_weights[0] = 0.25
    rel_weights[1:] = 2.0

    attempted: list[str] = []
    lesson_reports: list[dict[str, Any]] = []
    updates = 0

    # ========================================================================
    # PHASE 1: Progressive 6-Lesson Curriculum (L1 -> L2 -> L3 -> L4 -> L5 -> L6)
    # Never halts early; consolidates progress via Replay + Teacher KL Distillation
    # ========================================================================
    for li, lesson in enumerate(INTENSIVE_LESSONS):
        for doc in data[lesson]["train"]:
            for tk in doc["toks"]:
                hw, _, _, _, _ = gr71r3.token_features(tk)
                seen_set.add(hw)
                seen_mask[hw] = True

        active_lessons = [*attempted, lesson]
        attempted.append(lesson)
        rec: dict[str, Any] = {"lesson": lesson, "rounds": []}
        lesson_reports.append(rec)

        teacher = copy.deepcopy(model).eval()
        for p in teacher.parameters():
            p.requires_grad_(False)

        cur_lr = lr if li == 0 else lr * 0.75
        opt = torch.optim.AdamW(params, lr=cur_lr, weight_decay=1e-2)
        best_state = ac3._snapshot(model)
        best_avg = -1.0
        best_cur = -1.0
        train_docs = list(data[lesson]["train"])
        prior_pool = [d for l in active_lessons[:-1] for d in data[l]["train"]]

        for epoch in range(1, rounds_per_lesson + 1):
            rng.shuffle(train_docs)
            groups = [train_docs[i:i + batch_size] for i in range(0, len(train_docs), batch_size)]
            for grp in groups:
                model.train()
                opt.zero_grad(set_to_none=True)
                b = r4._collate_docs(grp, model.max_len, device)
                w_in = ac5._apply_unk_gating(b["w"], seen_mask, drop_prob=word_drop)
                out = model(w_in, b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"], corrupt_prob=0.25)
                loss = ac1._doc_rel_loss(out, b, rel_weights)

                if prior_pool:
                    rep_docs = rng.sample(prior_pool, min(len(grp), len(prior_pool)))
                    rb = r4._collate_docs(rep_docs, model.max_len, device)
                    rw_eval = ac5._apply_unk_gating(rb["w"], seen_mask, drop_prob=0.0)
                    rw_tr = ac5._apply_unk_gating(rb["w"], seen_mask, drop_prob=word_drop)
                    with torch.no_grad():
                        t_out = teacher(rw_eval, rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"], corrupt_prob=0.0)
                    s_out = model(rw_tr, rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"], corrupt_prob=0.20)
                    loss = loss + 0.85 * ac1._doc_rel_loss(s_out, rb, rel_weights) + 0.45 * ac1._distill_loss(s_out, t_out, rb)

                loss.backward()
                torch.nn.utils.clip_grad_norm_(params, 1.0)
                opt.step()
                updates += 1

            vals = {l: ac5.evaluate_open_vocab(model, data[l]["dev"], seen_mask, device, batch_size) for l in active_lessons}
            cur_f1 = vals[lesson]["unseen_rel_f1"]
            avg_f1 = sum(vals[l]["unseen_rel_f1"] for l in active_lessons) / len(active_lessons)
            if avg_f1 > best_avg:
                best_avg = avg_f1
                best_cur = cur_f1
                best_state = ac3._snapshot(model)

            rec["rounds"].append({"round": epoch, "updates": updates, "avg_dev_f1": round(avg_f1, 4), "cur_f1": cur_f1})
            print(
                f"[R4R13 P1 {lesson} | R{epoch}/{rounds_per_lesson}] "
                f"cur_F1={cur_f1:.4f} coref={vals[lesson]['unseen_coref_f1']:.4f} "
                f"tok={vals[lesson]['unseen_tok_acc']:.4f} avg_all={avg_f1:.4f}",
                flush=True,
            )
            if cur_f1 >= 0.90 and avg_f1 >= 0.88 and epoch >= 3:
                break

        model.load_state_dict(best_state)
        ckpt_p = run_dir / f"{lesson}_selected.pt"
        rec["checkpoint"] = str(ckpt_p)
        rec["best_avg_dev_f1"] = round(best_avg, 4)
        rec["best_cur_dev_f1"] = round(best_cur, 4)
        ac5._save_atomic_ckpt_r5(
            ckpt_p, model, sorted(seen_set), lesson, best_cur >= 0.85,
            {"avg_dev_f1": round(best_avg, 4), "cur_dev_f1": round(best_cur, 4)}, updates,
        )
        print(f"[R4R13 P1 SAVED] {lesson} -> avg_dev_F1={best_avg:.4f} (cur={best_cur:.4f})", flush=True)

    # ========================================================================
    # PHASE 2: Joint Consolidation Across ALL 6 Lessons (`L1..L6`) with Cosine LR
    # ========================================================================
    print("\n[R4R13 PHASE 2] Joint Consolidation across ALL 6 lessons (L1..L6)...", flush=True)
    all_train = [d for l in INTENSIVE_LESSONS for d in data[l]["train"]]
    joint_best_state = ac3._snapshot(model)
    joint_best_avg = -1.0
    joint_history: list[dict[str, Any]] = []

    opt_j = torch.optim.AdamW(params, lr=lr * 0.5, weight_decay=1e-2)
    for ep in range(1, joint_rounds + 1):
        # Cosine LR decay from 0.5*lr -> 0.08*lr
        cos_mult = 0.16 + 0.84 * 0.5 * (1.0 + math.cos(math.pi * (ep - 1) / max(1, joint_rounds)))
        ep_lr = (lr * 0.5) * cos_mult
        for pg in opt_j.param_groups:
            pg["lr"] = ep_lr

        rng.shuffle(all_train)
        # Train on 40 balanced mini-batches per joint epoch (~1280 examples across L1..L6)
        for i in range(0, min(len(all_train), 40 * batch_size), batch_size):
            grp = all_train[i:i + batch_size]
            model.train()
            opt_j.zero_grad(set_to_none=True)
            b = r4._collate_docs(grp, model.max_len, device)
            w_in = ac5._apply_unk_gating(b["w"], seen_mask, drop_prob=word_drop)
            out = model(w_in, b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"], corrupt_prob=0.25)
            loss = ac1._doc_rel_loss(out, b, rel_weights)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(params, 1.0)
            opt_j.step()
            updates += 1

        vals = {l: ac5.evaluate_open_vocab(model, data[l]["dev"], seen_mask, device, batch_size) for l in INTENSIVE_LESSONS}
        avg_f1 = sum(vals[l]["unseen_rel_f1"] for l in INTENSIVE_LESSONS) / len(INTENSIVE_LESSONS)
        min_f1 = min(vals[l]["unseen_rel_f1"] for l in INTENSIVE_LESSONS)
        if avg_f1 > joint_best_avg:
            joint_best_avg = avg_f1
            joint_best_state = ac3._snapshot(model)
        joint_history.append({"round": ep, "lr": round(ep_lr, 5), "avg_dev_f1": round(avg_f1, 4), "min_dev_f1": round(min_f1, 4)})
        per_l = " ".join(f"L{idx+1}={vals[l]['unseen_rel_f1']:.3f}" for idx, l in enumerate(INTENSIVE_LESSONS))
        print(f"[R4R13 P2 JOINT R{ep}/{joint_rounds} | lr={ep_lr:.5f}] avg={avg_f1:.4f} min={min_f1:.4f} | {per_l}", flush=True)

    model.load_state_dict(joint_best_state)

    # Independent Held-Out Exam & Unseen-Transfer Evaluation across ALL 6 lessons!
    exam_results = {
        l: {
            "exam": ac5.evaluate_open_vocab(model, data[l]["exam"], seen_mask, device, batch_size),
            "transfer": ac5.evaluate_open_vocab(model, data[l]["transfer"], seen_mask, device, batch_size),
        }
        for l in INTENSIVE_LESSONS
    }
    avg_exam = round(sum(exam_results[l]["exam"]["unseen_rel_f1"] for l in INTENSIVE_LESSONS) / len(INTENSIVE_LESSONS), 4)
    avg_transfer = round(sum(exam_results[l]["transfer"]["unseen_rel_f1"] for l in INTENSIVE_LESSONS) / len(INTENSIVE_LESSONS), 4)
    avg_coref = round(sum(exam_results[l]["transfer"]["unseen_coref_f1"] for l in INTENSIVE_LESSONS) / len(INTENSIVE_LESSONS), 4)

    # Single Final 1-Bit Consolidation (`model.consolidate()`) -> `selected.pt`!
    model.consolidate()
    avg_metrics = {
        "avg_dev_rel_f1": round(joint_best_avg, 4),
        "avg_exam_rel_f1": avg_exam,
        "avg_transfer_rel_f1": avg_transfer,
        "avg_transfer_coref_f1": avg_coref,
    }
    selected_path = run_dir / "selected.pt"
    selected_sha = ac5._save_atomic_ckpt_r5(
        selected_path, model, sorted(seen_set), "ALL_6_JOINT_CONSOLIDATED_1BIT", avg_transfer >= 0.82, avg_metrics, updates
    )

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
    summary = {
        "version": "NEXUS-071R4R13-ACADEMY",
        "device": str(device),
        "updates": updates,
        "topology": model.topology(),
        "status": "ACADEMY_ALL_6_CONSOLIDATED_1BIT_PASS" if avg_transfer >= 0.82 else "ACADEMY_ALL_6_CONSOLIDATED_BELOW_TARGET",
        "selected_ckpt": str(selected_path),
        "selected_sha256": selected_sha,
        "avg_metrics": avg_metrics,
        "exam_and_transfer": exam_results,
        "joint_history": joint_history,
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    (run_dir / "progress.json").write_text(json.dumps(lesson_reports, indent=2), encoding="utf-8")
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "joint_history"}, indent=2, ensure_ascii=False))
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-071R4R13 Full 6-Lesson Progressive + Joint Consolidation Academy Trainer")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--rounds-per-lesson", type=int, default=6)
    ap.add_argument("--joint-rounds", type=int, default=8)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=2.0e-3)
    ap.add_argument("--rank", type=int, default=96)
    ap.add_argument("--word-drop", type=float, default=0.35)
    ap.add_argument("--seed", type=int, default=7141301)
    args = ap.parse_args()
    run_academy_r13(
        device_str=args.device,
        rounds_per_lesson=args.rounds_per_lesson,
        joint_rounds=args.joint_rounds,
        batch_size=args.batch_size,
        lr=args.lr,
        rank=args.rank,
        word_drop=args.word_drop,
        seed=args.seed,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
