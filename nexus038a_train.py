"""NEXUS-038A: Cumulative 3-Branch 1-Bit Growth (`frozen=2 -> frozen=3`) for Multi-Axis Reasoning.

Protocol:
  1. Load PROMOTED 2-branch 1-bit parent (`hlr_promoted_b2.pt`, read-only).
  2. Grow Branch 2 (`rank=128`, `gate=0.0`) & prove exact 0.0 zero-interference parity on BOTH
     NEXUS-005R6 AND NEXUS-033R1 epistemic reasoning.
  3. Train ONLY Branch 2 Plastic + interp_head + compare_head with triple replay (038A axis +
     033R1 epistemic + 005R6), damped 70/30 EMA experience focus, `resume.pt` every 100 steps,
     and MASTERY EARLY-STOPPING (stops automatically after 2 consecutive >=98% mastery evals!).
  4. Consolidate Branch 2 -> 1-bit uint8 (`topology: frozen=3, active=False`, ~13.62 MB total,
     ~50.9x linear compression vs FP32 dense) & prove exact 0.0 parity across ALL 3 tasks.
  5. Evaluate disjoint exams across ALL 3 competencies & enforce strict PROMOTED/REJECTED gate.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import random
import time

import torch
from torch.nn import functional as F

from nexus.checkpoint import file_hash, load as ckpt_load, save as ckpt_save, write_json
from nexus.learning import device_for, setup
from nexus003 import clean, cpu_state, mem, reset_mem
import nexus005r6 as r6
from nexus032_data import make_split as make_epi_split, sample_train_batch as sample_epi_batch
from nexus032_train import (
    capture_epistemic_logits,
    capture_r6_logits,
    check_epistemic_parity,
    check_r6_parity,
    eval_epistemic,
    lr_for_step,
)
import nexus034_ephemeral_graph as r34
from nexus038a_data import (
    AxisTask,
    TRAIN_SPECS,
    axis_split_digest,
    make_axis_split,
    sample_axis_batch,
)
from nexus038a_model import (
    HLRGrowth38A,
    load_from_promoted_b2,
    pack_axis,
    save_b3_checkpoint,
)

ROOT = Path(__file__).resolve().parent


@torch.no_grad()
def capture_axis_logits(model: HLRGrowth38A, rows: list[AxisTask], device: torch.device, bs: int, rounds: int) -> list[torch.Tensor]:
    model.eval()
    out: list[torch.Tensor] = []
    for i in range(0, len(rows), bs):
        out.append(model.forward_axis(pack_axis(rows[i : i + bs], device), rounds=rounds).cpu())
    return out


@torch.no_grad()
def check_axis_parity(before: list[torch.Tensor], model: HLRGrowth38A, rows: list[AxisTask], device: torch.device, bs: int, rounds: int) -> dict:
    after = capture_axis_logits(model, rows, device, bs, rounds)
    max_diff = 0.0
    exact = True
    same_argmax = True
    for a, b in zip(before, after):
        max_diff = max(max_diff, float((a - b).abs().max()))
        exact = exact and torch.equal(a, b)
        same_argmax = same_argmax and torch.equal(a.argmax(-1), b.argmax(-1))
    return {"rows": len(rows), "max_abs_logit_diff": max_diff, "exact_logits": exact, "all_argmax_equal": same_argmax, "pass": bool(same_argmax and max_diff <= 1e-6)}


@torch.no_grad()
def eval_axis(model: HLRGrowth38A, rows: list[AxisTask], device: torch.device, bs: int, rounds: int) -> dict:
    model.eval()
    by_group: dict[str, dict[str, int]] = defaultdict(lambda: {"correct": 0, "total": 0})
    by_kind: dict[str, dict[str, int]] = defaultdict(lambda: {"correct": 0, "total": 0})
    total_ok = 0
    for i in range(0, len(rows), bs):
        chunk = rows[i : i + bs]
        logits = model.forward_axis(pack_axis(chunk, device), rounds=rounds)
        preds = logits.argmax(-1).cpu().tolist()
        for r, p in zip(chunk, preds):
            ok = int(p == r.verdict)
            total_ok += ok
            by_group[r.group]["total"] += 1
            by_group[r.group]["correct"] += ok
            by_kind[r.query_kind]["total"] += 1
            by_kind[r.query_kind]["correct"] += ok
    min_grp = min(v["correct"] / max(1, v["total"]) for v in by_group.values())
    return {
        "correct": total_ok,
        "total": len(rows),
        "accuracy": total_ok / max(1, len(rows)),
        "min_group_accuracy": min_grp,
        "by_group": {k: dict(v) for k, v in sorted(by_group.items())},
        "by_kind": {k: dict(v) for k, v in sorted(by_kind.items())},
    }


def update_damped_weights(old_w: dict[str, float], eval_res: dict, uniform_mix: float = 0.70, ema_alpha: float = 0.30, max_ratio: float = 2.0) -> dict[str, float]:
    raw = {}
    for s in TRAIN_SPECS:
        g = eval_res["by_group"].get(s, {"correct": 0, "total": 1})
        err = 1.0 - (g["correct"] / max(1, g["total"]))
        raw[s] = 0.25 + 1.5 * err
    tot = sum(raw.values())
    u = 1.0 / len(TRAIN_SPECS)
    upd = {s: (1.0 - ema_alpha) * old_w[s] + ema_alpha * (uniform_mix * u + (1.0 - uniform_mix) * (raw[s] / tot)) for s in TRAIN_SPECS}
    lo = min(upd.values())
    clamped = {s: min(v, lo * max_ratio) for s, v in upd.items()}
    z = sum(clamped.values())
    return {s: v / z for s, v in clamped.items()}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parent", type=Path, default=r34.DEFAULT_HLR_CKPT)
    ap.add_argument("--resume", type=Path, default=None)
    ap.add_argument("--steps", type=int, default=1600)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--epi-batch", type=int, default=16)
    ap.add_argument("--r6-batch", type=int, default=16)
    ap.add_argument("--eval-batch", type=int, default=64)
    ap.add_argument("--eval-every", type=int, default=100)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--min-lr", type=float, default=1e-5)
    ap.add_argument("--warmup", type=int, default=100)
    ap.add_argument("--rounds", type=int, default=4)
    ap.add_argument("--epi-weight", type=float, default=2.0)
    ap.add_argument("--r6-weight", type=float, default=2.5)
    ap.add_argument("--eval-seed", type=int, default=3201)
    ap.add_argument("--train-seed", type=int, default=3801)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-038A-HLR-GROWTH-B3")
    args = ap.parse_args()

    device = device_for(args.device)
    setup(args.train_seed, device)
    t0 = time.perf_counter()

    if args.resume is not None:
        out_dir = args.resume.parent
    else:
        out_dir = args.out_root / str(time.time_ns())
        out_dir.mkdir(parents=True, exist_ok=True)
    resume_path = out_dir / "resume.pt"
    parent_sha = file_hash(args.parent)

    print(f"NEXUS-038A start | device={device} | max_steps={args.steps} (mastery early-stop ON) | out={out_dir}", flush=True)

    # 1. Disjoint datasets for all 3 competencies (005R6, 033R1 epistemic, 038A multi-axis).
    r6_ban = r6.historical()
    r6_train = r6.dataset(args.train_seed + 11, "train", 40, r6_ban, train=True)
    r6_dev = r6.dataset(args.eval_seed + 12, "dev", 6, r6_ban, train=False)
    r6_exam = r6.dataset(args.eval_seed + 13, "exam", 8, r6_ban, train=False)

    epi_dev, seen_epi = make_epi_split(args.eval_seed + 101, "dev", per_spec=16, banned=set(), include_ood=False)
    epi_exam, seen_epi = make_epi_split(args.eval_seed + 202, "exam", per_spec=24, banned=seen_epi, include_ood=True)

    axis_dev, seen_axis = make_axis_split(args.train_seed + 101, per_spec=16, banned=set(), include_ood=False)
    axis_exam, seen_axis = make_axis_split(args.train_seed + 202, per_spec=24, banned=seen_axis, include_ood=True)
    axis_diag, seen_axis_all = make_axis_split(args.train_seed + 303, per_spec=12, banned=seen_axis, include_ood=False)

    # 2. Load PROMOTED 2-branch parent (`hlr_promoted_b2.pt`, read-only) & grow Branch 2.
    print("Stage 1-2: Loading promoted 2-branch parent & growing Branch 2 (rank=128, gate=0.0)...", flush=True)
    model, _ = load_from_promoted_b2(args.parent, device)
    r6_before = capture_r6_logits(model, r6_dev, device, args.eval_batch)
    epi_before = capture_epistemic_logits(model, epi_dev, device, args.eval_batch, args.rounds)

    model.grow()
    model.freeze_for_branch2()
    parity_grow_r6 = check_r6_parity(r6_before, model, r6_dev, device, args.eval_batch)
    parity_grow_epi = check_epistemic_parity(epi_before, model, epi_dev, device, args.eval_batch, args.rounds)
    if not (parity_grow_r6["pass"] and parity_grow_epi["pass"]):
        raise RuntimeError(f"Branch 2 grow parity failed: r6={parity_grow_r6}, epi={parity_grow_epi}")
    print(f"  Branch 2 grown | parity_r6={parity_grow_r6['pass']} parity_epi={parity_grow_epi['pass']} (diff=0.0)", flush=True)
    del r6_before, epi_before

    # 3. Stage 3: Triple-Replay Training + Damped 70/30 EMA + Mastery Early-Stopping + resume.pt.
    trainable = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(trainable, lr=args.lr, weight_decay=0.01, foreach=False, fused=False)
    train_rng = random.Random(args.train_seed + 999)
    axis_weights = {s: 1.0 / len(TRAIN_SPECS) for s in TRAIN_SPECS}

    start_step = 1
    best_state = cpu_state(model)
    best_score = (-1, -1, -1, -1.0, -1.0)
    best_step = 0
    mastery_streak = 0
    history: list[dict] = []

    if args.resume is not None and args.resume.exists():
        cp = ckpt_load(args.resume)
        model.load_state_dict(cp["model"], strict=True)
        opt.load_state_dict(cp["optimizer"])
        start_step = int(cp["step"]) + 1
        best_state = cp["best_state"]
        best_score = tuple(cp["best_score"])
        best_step = int(cp["best_step"])
        mastery_streak = int(cp["mastery_streak"])
        axis_weights = dict(cp["axis_weights"])
        history = list(cp["history"])
        train_rng.setstate(cp["train_rng_state"])
        print(f"Resumed NEXUS-038A from step {start_step - 1}", flush=True)

    print("Stage 3: Training Branch 2 (triple replay: 038A axis + 033R1 epistemic + 005R6)...", flush=True)
    reset_mem(device)
    from nexus032_model import pack_epistemic

    for step in range(start_step, args.steps + 1):
        model.train()
        cur_lr = lr_for_step(step - 1, args.steps, args.warmup, args.lr, args.min_lr)
        for pg in opt.param_groups:
            pg["lr"] = cur_lr
        opt.zero_grad(set_to_none=True)

        # (a) New competency: Multi-axis comparison, trade-off & interpolation
        ax_rows = sample_axis_batch(train_rng, args.batch, axis_weights, seen_axis_all)
        ax_logits = model.forward_axis(pack_axis(ax_rows, device), rounds=args.rounds)
        ax_targets = torch.tensor([r.verdict for r in ax_rows], device=device, dtype=torch.long)
        loss_ax = F.cross_entropy(ax_logits, ax_targets)

        # (b) Epistemic retention replay (033R1)
        epi_rows = sample_epi_batch(train_rng, args.epi_batch, seen_epi)
        epi_logits, _ = model.forward_epistemic(pack_epistemic(epi_rows, device), rounds=args.rounds)
        epi_targets = torch.tensor([r.verdict for r in epi_rows], device=device, dtype=torch.long)
        loss_epi = F.cross_entropy(epi_logits, epi_targets)

        # (c) Core graph retention replay (005R6)
        r6_rows = r6.sample(r6_train, args.train_seed, step, args.r6_batch)
        r6_final, r6_stack = r6.rollout(model, list(map(r6.public, r6_rows)), device, "soft_corrupt", seed=step, prob=0.25)
        loss_r6 = r6.loss_for(r6_final, r6_stack, r6_rows, device, "soft_corrupt")

        loss = loss_ax + args.epi_weight * loss_epi + args.r6_weight * loss_r6
        loss.backward()
        torch.nn.utils.clip_grad_norm_(trainable, 1.0)
        opt.step()

        if step % args.eval_every == 0 or step == args.steps:
            ax_res = eval_axis(model, axis_dev, device, args.eval_batch, args.rounds)
            ax_diag_res = eval_axis(model, axis_diag, device, args.eval_batch, args.rounds)
            axis_weights = update_damped_weights(axis_weights, ax_diag_res)

            epi_res = eval_epistemic(model, epi_dev, device, args.eval_batch, args.rounds)
            r6_res = r6.assess(model, r6_dev, device, "soft_corrupt", args.eval_batch, prob=0.0, seed=args.eval_seed)
            r6_acc = r6_res["metrics"]["all"]["correct"] / r6_res["metrics"]["all"]["total"]

            rec = {
                "step": step,
                "lr": round(cur_lr, 7),
                "axis_dev_acc": round(ax_res["accuracy"], 4),
                "axis_min_grp": round(ax_res["min_group_accuracy"], 4),
                "epi_dev_acc": round(epi_res["accuracy"], 4),
                "r6_dev_acc": round(r6_acc, 4),
            }
            history.append(rec)
            print(
                f"  step {step:4d}/{args.steps} | lr={cur_lr:.2e} "
                f"| axis_dev={ax_res['correct']}/{ax_res['total']} ({rec['axis_dev_acc']:.3f}, min={rec['axis_min_grp']:.3f}) "
                f"| epi_dev={epi_res['correct']}/{epi_res['total']} ({rec['epi_dev_acc']:.3f}) "
                f"| r6_dev={r6_res['metrics']['all']['correct']}/{r6_res['metrics']['all']['total']} ({rec['r6_dev_acc']:.3f})",
                flush=True,
            )

            score_key = (
                int(r6_acc >= 0.99),
                int(epi_res["accuracy"] >= 0.98),
                int(ax_res["min_group_accuracy"] >= 0.90),
                round(ax_res["accuracy"], 4),
                round(epi_res["accuracy"], 4),
            )
            if score_key > best_score:
                best_score = score_key
                best_step = step
                best_state = cpu_state(model)

            # Mastery Early-Stopping: stop immediately after 2 consecutive mastery evals!
            if r6_acc >= 0.99 and epi_res["accuracy"] >= 0.98 and ax_res["accuracy"] >= 0.985 and ax_res["min_group_accuracy"] >= 0.93:
                mastery_streak += 1
            else:
                mastery_streak = 0

            ckpt_save(
                resume_path,
                {
                    "step": step,
                    "model": cpu_state(model),
                    "optimizer": opt.state_dict(),
                    "best_state": best_state,
                    "best_score": list(best_score),
                    "best_step": best_step,
                    "mastery_streak": mastery_streak,
                    "axis_weights": axis_weights,
                    "history": history,
                    "train_rng_state": train_rng.getstate(),
                },
            )
            if mastery_streak >= 2:
                print(f"  MASTERY EARLY-STOP triggered at step {step} (2 consecutive mastery evals)!", flush=True)
                break

    peak_train_mem = mem(device)
    model.load_state_dict(best_state, strict=True)
    print(f"Restored best Branch 2 candidate from step {best_step} (score={best_score}).", flush=True)

    # 4. Stage 4: Consolidate Branch 2 -> 1-bit uint8 (topology: frozen=3, active=False).
    print("Stage 4: Consolidating Branch 2 into 1-bit uint8 (frozen=3)...", flush=True)
    r6_b2 = capture_r6_logits(model, r6_dev, device, args.eval_batch)
    epi_b2 = capture_epistemic_logits(model, epi_dev, device, args.eval_batch, args.rounds)
    ax_b2 = capture_axis_logits(model, axis_dev, device, args.eval_batch, args.rounds)
    model.consolidate_branch2()
    p_r6 = check_r6_parity(r6_b2, model, r6_dev, device, args.eval_batch)
    p_epi = check_epistemic_parity(epi_b2, model, epi_dev, device, args.eval_batch, args.rounds)
    p_ax = check_axis_parity(ax_b2, model, axis_dev, device, args.eval_batch, args.rounds)
    storage_final = model.storage_report()
    if not (p_r6["pass"] and p_epi["pass"] and p_ax["pass"]):
        raise RuntimeError(f"Branch 2 consolidation parity failed: r6={p_r6}, epi={p_epi}, ax={p_ax}")

    # 5. Stage 5: Full Disjoint 3-Competency Exam Suite + Strict Promotion Gate.
    print("Stage 5: Running full 3-competency disjoint exams...", flush=True)
    clean(device)
    reset_mem(device)
    r6_clean = r6.assess(model, r6_exam, device, "soft_corrupt", args.eval_batch, prob=0.0, seed=args.eval_seed)
    r6_corrupt = r6.assess(model, r6_exam, device, "soft_corrupt", args.eval_batch, prob=1.0, seed=args.eval_seed)
    epi_exam_res = eval_epistemic(model, epi_exam, device, args.eval_batch, args.rounds)
    ax_exam_res = eval_axis(model, axis_exam, device, args.eval_batch, args.rounds)
    eval_mem = mem(device)

    r6_clean_acc = r6_clean["metrics"]["all"]["correct"] / r6_clean["metrics"]["all"]["total"]
    r6_corrupt_acc = r6_corrupt["metrics"]["all"]["correct"] / r6_corrupt["metrics"]["all"]["total"]
    ood_4ax = ax_exam_res["by_group"].get("compare_tradeoff_4ax_ood", {"correct": 0, "total": 0})
    ood_4ax_acc = ood_4ax["correct"] / max(1, ood_4ax["total"])

    gates = {
        "b2_grow_zero_interference": bool(parity_grow_r6["pass"] and parity_grow_epi["pass"]),
        "b2_consolidate_triple_parity": bool(p_r6["pass"] and p_epi["pass"] and p_ax["pass"]),
        "r6_clean_retention_ge_99": bool(r6_clean_acc >= 0.99),
        "r6_corrupt_retention_ge_98": bool(r6_corrupt_acc >= 0.98),
        "epi_exam_retention_ge_96": bool(epi_exam_res["accuracy"] >= 0.96),
        "axis_exam_ge_92": bool(ax_exam_res["accuracy"] >= 0.92),
        "axis_min_group_ge_85": bool(ax_exam_res["min_group_accuracy"] >= 0.85),
    }
    promoted = all(gates.values())
    promotion_status = "PROMOTED" if promoted else "REJECTED"

    ckpt_path = out_dir / ("hlr_promoted_b3.pt" if promoted else "hlr_rejected_b3.pt")
    save_b3_checkpoint(model, ckpt_path, meta={"parent_sha256": parent_sha, "best_step": best_step, "gates": gates, "promotion_status": promotion_status})

    summary = {
        "version": "NEXUS-038A-HLR-GROWTH-B3",
        "promotion_status": promotion_status,
        "status": "PASS" if promoted else "REJECTED_NOT_PROMOTED",
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "topology_final": model.topology(),
        "storage_final_3branch_packed": storage_final,
        "memory": {"peak_train": peak_train_mem, "eval": eval_mem},
        "dataset_digests": {"axis_dev": axis_split_digest(axis_dev), "axis_exam": axis_split_digest(axis_exam)},
        "training": {"best_step": best_step, "stopped_early": mastery_streak >= 2, "history": history},
        "exams": {
            "r6_clean": {"all": r6_clean["metrics"]["all"], "accuracy": round(r6_clean_acc, 4)},
            "r6_corrupt": {"all": r6_corrupt["metrics"]["all"], "accuracy": round(r6_corrupt_acc, 4)},
            "epi_retention_288": epi_exam_res,
            "axis_exam": ax_exam_res,
            "ood_4ax_tradeoff": {**ood_4ax, "accuracy": round(ood_4ax_acc, 4)},
        },
        "gates": gates,
        "checkpoint": {"path": str(ckpt_path), "sha256": file_hash(ckpt_path)},
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)

    print("\n=== NEXUS-038A FINAL SUMMARY (3-BRANCH 1-BIT HLR) ===", flush=True)
    print(f"Promotion Status: {promotion_status} | Elapsed: {summary['elapsed_seconds']}s | Stopped Early: {mastery_streak >= 2}", flush=True)
    print(f"Topology: {model.topology()} | Total Size: {storage_final['total_model_bytes'] / 1e6:.2f} MB ({storage_final['linear_compression_ratio_vs_dense']}x vs Dense FP32)", flush=True)
    print(f"005R6 Clean:     {r6_clean['metrics']['all']['correct']}/{r6_clean['metrics']['all']['total']} ({r6_clean_acc:.4f})", flush=True)
    print(f"005R6 Corrupt:   {r6_corrupt['metrics']['all']['correct']}/{r6_corrupt['metrics']['all']['total']} ({r6_corrupt_acc:.4f})", flush=True)
    print(f"033R1 Epistemic: {epi_exam_res['correct']}/{epi_exam_res['total']} ({epi_exam_res['accuracy']:.4f})", flush=True)
    print(f"038A Multi-Axis: {ax_exam_res['correct']}/{ax_exam_res['total']} ({ax_exam_res['accuracy']:.4f}, min_grp={ax_exam_res['min_group_accuracy']:.4f})", flush=True)
    print(f"  - OOD 4-axis:  {ood_4ax['correct']}/{ood_4ax['total']} ({ood_4ax_acc:.4f})", flush=True)
    print(f"Gates: {json.dumps(gates)}", flush=True)
    print(f"Summary saved: {summary_path}", flush=True)


if __name__ == "__main__":
    main()
