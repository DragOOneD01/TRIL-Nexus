"""NEXUS-071R4R11: Full-LR Position/Sentence Embeddings + 1-Bit Growth Resume (`L5 -> L6`).

Fixes the exact L5 bottleneck from R4R10:
  - `L1..L4` only reached token positions `0..48` and sentence IDs `0..3`.
  - `L5` & `L6` introduce positions `48..100` and sentence IDs `4..7`, which were starved at `0.15 * lr`
    (`6e-5` after decay), capping L5 at `0.708`.
  - Fix: `_make_diff_optimizer_r11` trains `Plastic` + `pos_emb` + `sent_emb` at `1.0 * lr` (`2.4e-3`),
    while keeping `word_emb/pref_emb/suff_emb` and output heads at `0.15 * lr` to preserve `L1..L4`!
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
import nexus071r4r10_finish_l5_l6 as ac10

ROOT = Path(__file__).resolve().parent
DEFAULT_PARENT_CKPT = ac10.DEFAULT_PARENT_CKPT
DEFAULT_RUN_DIR = ROOT / "runs" / "NEXUS-071R4R11-GROWTH-ACADEMY"
INTENSIVE_LESSONS = ac2.INTENSIVE_LESSONS


def _make_diff_optimizer_r11(
    model: g3.NativeGrowthRelationalGrounderR3,
    lr: float,
) -> tuple[torch.optim.Optimizer, list[torch.nn.Parameter]]:
    fast_ids = {
        id(p)
        for m in model.growing_linears()
        if m.plastic is not None
        for p in m.plastic.parameters()
    }
    # Give unseen long positions & sentence IDs full learning rate!
    for p in model.pos_emb.parameters():
        fast_ids.add(id(p))
    for p in model.sent_emb.parameters():
        fast_ids.add(id(p))

    fast_params = [p for p in model.parameters() if p.requires_grad and id(p) in fast_ids]
    slow_params = [p for p in model.parameters() if p.requires_grad and id(p) not in fast_ids]
    opt = torch.optim.AdamW(
        [
            {"params": fast_params, "lr": lr},
            {"params": slow_params, "lr": lr * 0.15},
        ],
        weight_decay=1e-2,
    )
    return opt, fast_params + slow_params


def run_finish_l5_l6_r11(
    parent_ckpt: Path = DEFAULT_PARENT_CKPT,
    run_dir: Path = DEFAULT_RUN_DIR,
    device_str: str = "cuda",
    mastery_l5_l6: float = 0.80,
    rounds_per_lesson: int = 16,
    patience: int = 6,
    batch_size: int = 32,
    lr: float = 2.4e-3,
    word_drop: float = 0.35,
    seed: int = 714601,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    rng = random.Random(seed + 1100)
    torch.manual_seed(seed + 1100)
    device = torch.device(device_str if (device_str == "cpu" or torch.cuda.is_available()) else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    if not parent_ckpt.exists():
        raise FileNotFoundError(f"Parent L4 consolidated checkpoint not found: {parent_ckpt}")

    run_dir.mkdir(parents=True, exist_ok=True)
    data = ac2.build_intensive_curriculum(seed=seed, n_train=640, n_dev=64, n_exam=64, n_transfer=64)
    rng_fix = random.Random(seed + 888)
    counts = {"train": 640, "dev": 64, "exam": 64, "transfer": 64}
    for lesson in INTENSIVE_LESSONS[3:]:
        data[lesson] = {
            sp: [ac8._sample_consistent_l4_l6(rng_fix, ac1.SPLIT_VOCABS[sp], lesson) for _ in range(cnt)]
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

    completed: list[str] = list(INTENSIVE_LESSONS[:4])
    attempted: list[str] = list(INTENSIVE_LESSONS[:4])
    best_prior: dict[str, float] = {
        l: ac5.evaluate_open_vocab(model, data[l]["dev"], seen_mask, device, batch_size)["unseen_rel_f1"]
        for l in completed
    }
    print(f"[R4R11 RESUME] Loaded `{parent_ckpt.name}` | topology={model.topology()} | prior_dev={best_prior}", flush=True)

    lesson_reports: list[dict[str, Any]] = []
    new_ckpt_in_run: Path | None = None
    stopped_early_at: str | None = None
    updates = int(ckpt.get("updates", 0))

    for lesson in INTENSIVE_LESSONS[4:]:
        for doc in data[lesson]["train"]:
            for tk in doc["toks"]:
                hw, _, _, _, _ = gr71r3.token_features(tk)
                seen_set.add(hw)
                seen_mask[hw] = True

        if not model.active:
            model.grow(init_gate=0.06)
            model.to(device)

        active_lessons = [*attempted, lesson]
        attempted.append(lesson)
        rec: dict[str, Any] = {"lesson": lesson, "status": "NOT_ASSESSED", "rounds": []}
        lesson_reports.append(rec)

        teacher = copy.deepcopy(model).eval()
        for p in teacher.parameters():
            p.requires_grad_(False)
        start_state = ac3._snapshot(model)

        floors = {l: max(0.75, best_prior[l] - 0.035) for l in active_lessons if l != lesson}
        cur_lr = lr
        opt, trainable_params = _make_diff_optimizer_r11(model, cur_lr)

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
            qualified = safe and cur_f1 >= mastery_l5_l6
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
                f"[R4R11-FINISH {lesson} | frozen={model.frozen_count} | R{epoch}/{rounds_per_lesson}] "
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
                cur_lr = max(4e-4, cur_lr * 0.5)
                opt, trainable_params = _make_diff_optimizer_r11(model, cur_lr)
                stagnant = 0
                print(f"  -> Retention rollback to R{selected_round}; lr -> {cur_lr:.5f}", flush=True)
            elif stagnant >= 4 and cur_lr > 5e-4:
                cur_lr = max(4e-4, cur_lr * 0.7)
                opt.param_groups[0]["lr"] = cur_lr
                opt.param_groups[1]["lr"] = cur_lr * 0.15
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
                f"[R4R11 LESSON PROMOTED] {lesson} -> MASTERED_CONSOLIDATED | "
                f"topology={model.topology()} | rel_F1={best_f1:.4f}",
                flush=True,
            )
        else:
            rec["status"] = "FAILED_TO_MASTER_STOPPED"
            stopped_early_at = lesson
            (run_dir / "progress.json").write_text(json.dumps(lesson_reports, indent=2), encoding="utf-8")
            print(f"[R4R11 FAIL-FAST] {lesson} did not reach mastery ({best_f1:.4f} < {mastery_l5_l6:.2f}).", flush=True)
            break

    exam_results = {
        l: {
            "exam": ac5.evaluate_open_vocab(model, data[l]["exam"], seen_mask, device, batch_size),
            "transfer": ac5.evaluate_open_vocab(model, data[l]["transfer"], seen_mask, device, batch_size),
        }
        for l in completed
    }
    all_mastered = set(completed) == set(INTENSIVE_LESSONS)
    exam_pass = all_mastered and all(exam_results[l]["exam"]["unseen_rel_f1"] >= 0.72 for l in INTENSIVE_LESSONS)
    transfer_pass = all_mastered and all(exam_results[l]["transfer"]["unseen_rel_f1"] >= mastery_l5_l6 for l in INTENSIVE_LESSONS)
    retention_ok = all(
        ac5.evaluate_open_vocab(model, data[l]["dev"], seen_mask, device, batch_size)["unseen_rel_f1"] + 1e-9 >= max(0.75, best_prior[l] - 0.035)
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
        "version": "NEXUS-071R4R11-GROWTH-ACADEMY",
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
    ap = argparse.ArgumentParser(description="NEXUS-071R4R11 Full-LR Pos/Sent Resume 1-Bit Growth Academy (L5->L6)")
    ap.add_argument("--parent-ckpt", type=Path, default=DEFAULT_PARENT_CKPT)
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--mastery-l5-l6", type=float, default=0.80)
    ap.add_argument("--rounds", type=int, default=16)
    ap.add_argument("--patience", type=int, default=6)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=2.4e-3)
    ap.add_argument("--word-drop", type=float, default=0.35)
    ap.add_argument("--seed", type=int, default=714601)
    args = ap.parse_args()
    summary = run_finish_l5_l6_r11(
        parent_ckpt=args.parent_ckpt,
        device_str=args.device,
        mastery_l5_l6=args.mastery_l5_l6,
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
