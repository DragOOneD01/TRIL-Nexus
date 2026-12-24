"""NEXUS-032: Progressive Neural Growth + LittleBit-2 Consolidation on HLR (Branch +1).

Protocol:
  1. Load frozen parent HLR checkpoint (`runs/NEXUS-005R6/soft_corrupt/selected.pt`, read-only).
  2. Consolidate Branch 0 into 1-bit uint8 packed LittleBit-2 buffers (`core.consolidate()`)
     and prove exact logit parity (`max_abs_diff <= 1e-6`).
  3. Grow Branch 1 (`core.grow()`, rank=128, initial_gate=0) and prove exact zero-interference parity.
  4. Train ONLY Branch 1 Plastic parameters + epistemic_head with joint NEXUS-005R6 replay.
  5. Consolidate Branch 1 into 1-bit uint8 packed buffers (`topology: frozen=2, active=False`)
     and prove exact consolidation parity.
  6. Evaluate on disjoint NEXUS-005R6 retention (clean + corrupt stress) and disjoint NEXUS-032
     epistemic/negation/contradiction exam (including 4-hop OOD, order invariance, counterfactual flips).
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import random
import time

import torch
from torch.nn import functional as F

from nexus.checkpoint import file_hash, write_json
from nexus.learning import device_for, setup
from nexus003 import clean, cpu_state, mem, reset_mem
import nexus005r6 as r6
from nexus032_data import (
    EpistemicTask,
    VERDICTS,
    make_counterfactual_pairs,
    make_order_invariance_pairs,
    make_split,
    sample_train_batch,
    split_digest,
)
from nexus032_model import (
    HLRGrowth32,
    load_from_r6_checkpoint,
    pack_epistemic,
    save_grown_checkpoint,
)

ROOT = Path(__file__).resolve().parent
DEFAULT_PARENT = ROOT / "runs" / "NEXUS-005R6" / "soft_corrupt" / "selected.pt"


@torch.no_grad()
def capture_r6_logits(
    model: HLRGrowth32,
    rows: list[r6.Task],
    device: torch.device,
    bs: int,
) -> list[torch.Tensor]:
    model.eval()
    out: list[torch.Tensor] = []
    for i in range(0, len(rows), bs):
        chunk = rows[i : i + bs]
        final, _ = r6.rollout(model, list(map(r6.public, chunk)), device, "soft_corrupt", seed=0, prob=0.0)
        out.append(final.cpu())
    return out


@torch.no_grad()
def check_r6_parity(
    before: list[torch.Tensor],
    model: HLRGrowth32,
    rows: list[r6.Task],
    device: torch.device,
    bs: int,
) -> dict:
    after = capture_r6_logits(model, rows, device, bs)
    max_diff = 0.0
    exact = True
    same_argmax = True
    for a, b in zip(before, after):
        max_diff = max(max_diff, float((a - b).abs().max()))
        exact = exact and torch.equal(a, b)
        same_argmax = same_argmax and torch.equal(a.argmax(-1), b.argmax(-1))
    return {
        "rows": len(rows),
        "max_abs_logit_diff": max_diff,
        "exact_logits": exact,
        "all_argmax_equal": same_argmax,
        "pass": bool(same_argmax and max_diff <= 1e-6),
    }


@torch.no_grad()
def capture_epistemic_logits(
    model: HLRGrowth32,
    rows: list[EpistemicTask],
    device: torch.device,
    bs: int,
    rounds: int,
) -> list[torch.Tensor]:
    model.eval()
    out: list[torch.Tensor] = []
    for i in range(0, len(rows), bs):
        chunk = rows[i : i + bs]
        logits, _ = model.forward_epistemic(pack_epistemic(chunk, device), rounds=rounds)
        out.append(logits.cpu())
    return out


@torch.no_grad()
def check_epistemic_parity(
    before: list[torch.Tensor],
    model: HLRGrowth32,
    rows: list[EpistemicTask],
    device: torch.device,
    bs: int,
    rounds: int,
) -> dict:
    after = capture_epistemic_logits(model, rows, device, bs, rounds)
    max_diff = 0.0
    exact = True
    same_argmax = True
    for a, b in zip(before, after):
        max_diff = max(max_diff, float((a - b).abs().max()))
        exact = exact and torch.equal(a, b)
        same_argmax = same_argmax and torch.equal(a.argmax(-1), b.argmax(-1))
    return {
        "rows": len(rows),
        "max_abs_logit_diff": max_diff,
        "exact_logits": exact,
        "all_argmax_equal": same_argmax,
        "pass": bool(same_argmax and max_diff <= 1e-6),
    }


@torch.no_grad()
def eval_epistemic(
    model: HLRGrowth32,
    rows: list[EpistemicTask],
    device: torch.device,
    bs: int,
    rounds: int,
) -> dict:
    model.eval()
    by_group: dict[str, dict[str, int]] = defaultdict(lambda: {"correct": 0, "total": 0})
    by_verdict: dict[str, dict[str, int]] = defaultdict(lambda: {"correct": 0, "total": 0})
    total_correct = 0
    for i in range(0, len(rows), bs):
        chunk = rows[i : i + bs]
        logits, _ = model.forward_epistemic(pack_epistemic(chunk, device), rounds=rounds)
        if not torch.isfinite(logits).all():
            raise FloatingPointError("Nonfinite epistemic logits")
        preds = logits.argmax(-1).cpu().tolist()
        for row, pred in zip(chunk, preds):
            ok = int(pred == row.verdict)
            total_correct += ok
            by_group[row.group]["total"] += 1
            by_group[row.group]["correct"] += ok
            by_verdict[VERDICTS[row.verdict]]["total"] += 1
            by_verdict[VERDICTS[row.verdict]]["correct"] += ok
    return {
        "correct": total_correct,
        "total": len(rows),
        "accuracy": total_correct / max(1, len(rows)),
        "by_group": {k: dict(v) for k, v in sorted(by_group.items())},
        "by_verdict": {k: dict(v) for k, v in sorted(by_verdict.items())},
    }


@torch.no_grad()
def eval_pairs(
    model: HLRGrowth32,
    pairs: list[tuple[EpistemicTask, EpistemicTask]],
    device: torch.device,
    bs: int,
    rounds: int,
    require_same_pred: bool,
) -> dict:
    model.eval()
    left = [a for a, _ in pairs]
    right = [b for _, b in pairs]
    pl: list[int] = []
    pr: list[int] = []
    for i in range(0, len(left), bs):
        ll, _ = model.forward_epistemic(pack_epistemic(left[i : i + bs], device), rounds=rounds)
        rr, _ = model.forward_epistemic(pack_epistemic(right[i : i + bs], device), rounds=rounds)
        pl.extend(ll.argmax(-1).cpu().tolist())
        pr.extend(rr.argmax(-1).cpu().tolist())
    both_correct = 0
    invariant_or_flipped = 0
    for (a, b), pa, pb in zip(pairs, pl, pr):
        if pa == a.verdict and pb == b.verdict:
            both_correct += 1
        if require_same_pred:
            if pa == pb:
                invariant_or_flipped += 1
        else:
            if pa != pb and pa == a.verdict and pb == b.verdict:
                invariant_or_flipped += 1
    return {
        "both_correct": both_correct,
        "target_behavior": invariant_or_flipped,
        "total": len(pairs),
        "accuracy": both_correct / max(1, len(pairs)),
    }


def lr_for_step(step: int, total_steps: int, warmup: int, base_lr: float, min_lr: float) -> float:
    if step < warmup:
        return base_lr * (step + 1) / max(1, warmup)
    progress = (step - warmup) / max(1, total_steps - warmup)
    return min_lr + 0.5 * (base_lr - min_lr) * (1.0 + math.cos(math.pi * min(1.0, progress)))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parent", type=Path, default=DEFAULT_PARENT)
    ap.add_argument("--steps", type=int, default=1200)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--r6-batch", type=int, default=16)
    ap.add_argument("--eval-batch", type=int, default=64)
    ap.add_argument("--eval-every", type=int, default=100)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--min-lr", type=float, default=1e-5)
    ap.add_argument("--warmup", type=int, default=100)
    ap.add_argument("--rounds", type=int, default=4)
    ap.add_argument("--r6-weight", type=float, default=1.0)
    ap.add_argument("--seed", type=int, default=3201)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-032-HLR-GROWTH-B1")
    args = ap.parse_args()

    device = device_for(args.device)
    setup(args.seed, device)
    ts = str(time.time_ns())
    out_dir = args.out_root / ts
    out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()

    parent_sha = file_hash(args.parent)
    src_hashes = {
        name: file_hash(ROOT / name)
        for name in ("nexus032_data.py", "nexus032_model.py", "nexus032_train.py")
    }

    print(f"NEXUS-032 start | device={device} | steps={args.steps} | out={out_dir}", flush=True)

    # 1. Build leak-free 005R6 replay/dev/exam datasets (reusing exact historical ban).
    print("Building disjoint NEXUS-005R6 retention datasets + NEXUS-032 epistemic datasets...", flush=True)
    r6_ban = r6.historical()
    r6_train = r6.dataset(args.seed + 11, "train", 40, r6_ban, train=True)
    r6_dev = r6.dataset(args.seed + 12, "dev", 6, r6_ban, train=False)
    r6_exam = r6.dataset(args.seed + 13, "exam", 8, r6_ban, train=False)

    # Build leak-free NEXUS-032 dev, exam (with 4-hop OOD), order invariance, and counterfactual pairs.
    epi_dev, seen_epi = make_split(args.seed + 101, "dev", per_spec=16, banned=set(), include_ood=False)
    epi_exam, seen_epi = make_split(args.seed + 202, "exam", per_spec=24, banned=seen_epi, include_ood=True)
    epi_order_pairs = make_order_invariance_pairs(epi_exam, seed=args.seed + 303, count=48)
    epi_cf_pairs = make_counterfactual_pairs(seed=args.seed + 404, banned=seen_epi, count=32)

    # 2. Load parent HLR (read-only) and verify Stage 1 consolidation (Branch 0 -> 1-bit uint8).
    print("Stage 1: Loading frozen 005R6 HLR & consolidating Branch 0 to LittleBit-2 uint8...", flush=True)
    model, parent_ck = load_from_r6_checkpoint(args.parent, device)
    storage_before_b0 = model.storage_report()
    r6_dev_logits_before = capture_r6_logits(model, r6_dev, device, args.eval_batch)
    r6_parent_exam = r6.assess(model, r6_exam, device, "soft_corrupt", args.eval_batch, prob=0.0, seed=args.seed)
    r6_parent_acc = r6_parent_exam["metrics"]["all"]["correct"] / r6_parent_exam["metrics"]["all"]["total"]

    model.consolidate()
    parity_b0 = check_r6_parity(r6_dev_logits_before, model, r6_dev, device, args.eval_batch)
    storage_after_b0 = model.storage_report()
    print(
        f"  Branch 0 consolidated | parity={parity_b0['pass']} (max_diff={parity_b0['max_abs_logit_diff']:.2e}) "
        f"| linear_compression={storage_after_b0['linear_compression_ratio_vs_dense']}x "
        f"| parent_r6_exam={r6_parent_exam['metrics']['all']['correct']}/{r6_parent_exam['metrics']['all']['total']} ({r6_parent_acc:.3f})",
        flush=True,
    )
    if not parity_b0["pass"]:
        raise RuntimeError(f"Branch 0 consolidation parity failed: {parity_b0}")

    # 3. Stage 2: Grow Branch 1 (Plastic, rank=128, initial_gate=0) and verify exact zero-interference parity.
    print("Stage 2: Growing Branch 1 (rank=128, initial_gate=0.0)...", flush=True)
    model.grow()
    model.freeze_for_new_branch()
    parity_grow = check_r6_parity(r6_dev_logits_before, model, r6_dev, device, args.eval_batch)
    storage_after_grow = model.storage_report()
    epi_baseline_dev = eval_epistemic(model, epi_dev, device, args.eval_batch, args.rounds)
    print(
        f"  Branch 1 grown | parity={parity_grow['pass']} (max_diff={parity_grow['max_abs_logit_diff']:.2e}) "
        f"| trainable_params={storage_after_grow['trainable_params']:,} "
        f"| untrained_epi_dev={epi_baseline_dev['correct']}/{epi_baseline_dev['total']} ({epi_baseline_dev['accuracy']:.3f})",
        flush=True,
    )
    if not parity_grow["pass"]:
        raise RuntimeError(f"Branch 1 grow parity failed: {parity_grow}")
    del r6_dev_logits_before

    # 4. Stage 3: Joint training of Branch 1 + 005R6 replay.
    print("Stage 3: Training Branch 1 (Plastic) with joint 005R6 retention replay...", flush=True)
    trainable = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(trainable, lr=args.lr, weight_decay=0.01, foreach=False, fused=False)
    train_rng = random.Random(args.seed + 999)
    reset_mem(device)

    best_state = cpu_state(model)
    best_score = (-1.0, -1.0)
    best_step = 0
    history: list[dict] = []

    for step in range(1, args.steps + 1):
        model.train()
        cur_lr = lr_for_step(step - 1, args.steps, args.warmup, args.lr, args.min_lr)
        for pg in opt.param_groups:
            pg["lr"] = cur_lr

        opt.zero_grad(set_to_none=True)

        # (a) New cognitive task: NEXUS-032 multi-hop epistemic/negation/contradiction
        epi_rows = sample_train_batch(train_rng, args.batch, seen_epi)
        epi_logits, _ = model.forward_epistemic(pack_epistemic(epi_rows, device), rounds=args.rounds)
        epi_targets = torch.tensor([r.verdict for r in epi_rows], device=device, dtype=torch.long)
        loss_epi = F.cross_entropy(epi_logits, epi_targets)

        # (b) Replay on NEXUS-005R6 (soft_corrupt prob=0.25) to guarantee zero interference
        r6_rows = r6.sample(r6_train, args.seed, step, args.r6_batch)
        r6_final, r6_stack = r6.rollout(model, list(map(r6.public, r6_rows)), device, "soft_corrupt", seed=step, prob=0.25)
        loss_r6 = r6.loss_for(r6_final, r6_stack, r6_rows, device, "soft_corrupt")

        loss = loss_epi + args.r6_weight * loss_r6
        loss.backward()
        torch.nn.utils.clip_grad_norm_(trainable, 1.0)
        opt.step()

        if step % args.eval_every == 0 or step == args.steps:
            epi_res = eval_epistemic(model, epi_dev, device, args.eval_batch, args.rounds)
            r6_res = r6.assess(model, r6_dev, device, "soft_corrupt", args.eval_batch, prob=0.0, seed=args.seed)
            r6_acc = r6_res["metrics"]["all"]["correct"] / r6_res["metrics"]["all"]["total"]
            rec = {
                "step": step,
                "lr": round(cur_lr, 7),
                "loss_epi": round(float(loss_epi.item()), 4),
                "loss_r6": round(float(loss_r6.item()), 4),
                "epi_dev_acc": round(epi_res["accuracy"], 4),
                "epi_dev_correct": epi_res["correct"],
                "epi_dev_total": epi_res["total"],
                "r6_dev_acc": round(r6_acc, 4),
                "r6_dev_correct": r6_res["metrics"]["all"]["correct"],
                "r6_dev_total": r6_res["metrics"]["all"]["total"],
            }
            history.append(rec)
            print(
                f"  step {step:4d}/{args.steps} | lr={cur_lr:.2e} | loss_epi={rec['loss_epi']:.3f} loss_r6={rec['loss_r6']:.3f} "
                f"| epi_dev={rec['epi_dev_correct']}/{rec['epi_dev_total']} ({rec['epi_dev_acc']:.3f}) "
                f"| r6_dev={rec['r6_dev_correct']}/{rec['r6_dev_total']} ({rec['r6_dev_acc']:.3f})",
                flush=True,
            )
            # Only promote candidates that keep >= 99% on 005R6 retention dev.
            score_key = (int(r6_acc >= 0.99), epi_res["accuracy"], r6_acc)
            if score_key > (best_score[0], best_score[1], -1.0) if len(best_score) == 2 else score_key > best_score:
                best_score = score_key
                best_step = step
                best_state = cpu_state(model)

    peak_train_mem = mem(device)
    model.load_state_dict(best_state, strict=True)
    print(f"Restored best Branch 1 candidate from step {best_step}.", flush=True)

    # 5. Stage 4: Consolidate Branch 1 -> 1-bit uint8 (topology: frozen=2, active=False).
    print("Stage 4: Consolidating Branch 1 into 1-bit uint8 LittleBit-2 buffers...", flush=True)
    r6_before_b1 = capture_r6_logits(model, r6_dev, device, args.eval_batch)
    epi_before_b1 = capture_epistemic_logits(model, epi_dev, device, args.eval_batch, args.rounds)
    model.consolidate_all()
    parity_b1_r6 = check_r6_parity(r6_before_b1, model, r6_dev, device, args.eval_batch)
    parity_b1_epi = check_epistemic_parity(epi_before_b1, model, epi_dev, device, args.eval_batch, args.rounds)
    storage_final = model.storage_report()
    print(
        f"  Branch 1 consolidated | topology={model.topology()} "
        f"| parity_r6={parity_b1_r6['pass']} parity_epi={parity_b1_epi['pass']} "
        f"| linear_compression={storage_final['linear_compression_ratio_vs_dense']}x "
        f"| packed_1bit_MB={storage_final['packed_1bit_bytes'] / 1e6:.2f} MB vs dense_equiv_MB={storage_final['dense_fp32_equivalent_bytes'] / 1e6:.2f} MB",
        flush=True,
    )
    if not (parity_b1_r6["pass"] and parity_b1_epi["pass"]):
        raise RuntimeError(f"Branch 1 consolidation parity failed: r6={parity_b1_r6}, epi={parity_b1_epi}")

    # 6. Stage 5: Full Disjoint Exams (Retention + New Cognitive Competency).
    print("Stage 5: Running full disjoint exams (005R6 retention + NEXUS-032 epistemic)...", flush=True)
    clean(device)
    reset_mem(device)
    r6_exam_clean = r6.assess(model, r6_exam, device, "soft_corrupt", args.eval_batch, prob=0.0, seed=args.seed)
    r6_exam_corrupt = r6.assess(model, r6_exam, device, "soft_corrupt", args.eval_batch, prob=1.0, seed=args.seed)
    epi_exam_res = eval_epistemic(model, epi_exam, device, args.eval_batch, args.rounds)
    order_res = eval_pairs(model, epi_order_pairs, device, args.eval_batch, args.rounds, require_same_pred=True)
    cf_res = eval_pairs(model, epi_cf_pairs, device, args.eval_batch, args.rounds, require_same_pred=False)
    eval_mem = mem(device)

    r6_clean_acc = r6_exam_clean["metrics"]["all"]["correct"] / r6_exam_clean["metrics"]["all"]["total"]
    r6_corrupt_acc = r6_exam_corrupt["metrics"]["all"]["correct"] / r6_exam_corrupt["metrics"]["all"]["total"]
    ood_4hop = epi_exam_res["by_group"].get("4hop_yes", {"correct": 0, "total": 0})
    ood_4hop_acc = ood_4hop["correct"] / max(1, ood_4hop["total"])

    gates = {
        "b0_consolidate_parity": parity_b0["pass"],
        "b1_grow_zero_interference": parity_grow["pass"],
        "b1_consolidate_parity": bool(parity_b1_r6["pass"] and parity_b1_epi["pass"]),
        "r6_clean_retention_ge_99": bool(r6_clean_acc >= 0.99),
        "r6_corrupt_retention_ge_98": bool(r6_corrupt_acc >= 0.98),
        "epi_exam_ge_90": bool(epi_exam_res["accuracy"] >= 0.90),
        "order_invariance_ge_90": bool(order_res["accuracy"] >= 0.90),
        "counterfactual_flip_ge_90": bool(cf_res["accuracy"] >= 0.90),
    }
    all_passed = all(gates.values())

    ckpt_path = out_dir / "hlr_grown_b2.pt"
    save_grown_checkpoint(
        model,
        ckpt_path,
        meta={
            "parent_path": str(args.parent),
            "parent_sha256": parent_sha,
            "best_step": best_step,
            "gates": gates,
            "all_passed": all_passed,
        },
    )

    summary = {
        "version": "NEXUS-032-HLR-GROWTH-B1",
        "status": "PASS" if all_passed else "PARTIAL_OR_FAIL",
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "parent": {
            "path": str(args.parent),
            "sha256": parent_sha,
            "r6_exam_clean": r6_parent_exam["metrics"]["all"],
        },
        "source_hashes": src_hashes,
        "dataset_digests": {
            "epi_dev": split_digest(epi_dev),
            "epi_exam": split_digest(epi_exam),
        },
        "args": {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()},
        "topology_final": model.topology(),
        "parity": {
            "b0_consolidate": parity_b0,
            "b1_grow": parity_grow,
            "b1_consolidate_r6": parity_b1_r6,
            "b1_consolidate_epi": parity_b1_epi,
        },
        "storage": {
            "before_b0_consolidate": storage_before_b0,
            "after_b0_consolidate": storage_after_b0,
            "after_b1_grow": storage_after_grow,
            "final_2branch_packed": storage_final,
        },
        "memory": {
            "peak_train": peak_train_mem,
            "eval": eval_mem,
        },
        "training": {
            "best_step": best_step,
            "untrained_epi_dev": epi_baseline_dev,
            "history": history,
        },
        "exams": {
            "r6_retention_clean": {
                "all": r6_exam_clean["metrics"]["all"],
                "accuracy": round(r6_clean_acc, 4),
            },
            "r6_retention_corrupt": {
                "all": r6_exam_corrupt["metrics"]["all"],
                "accuracy": round(r6_corrupt_acc, 4),
            },
            "nexus032_epistemic_exam": epi_exam_res,
            "ood_4hop_yes": {**ood_4hop, "accuracy": round(ood_4hop_acc, 4)},
            "order_invariance": order_res,
            "counterfactual_flip": cf_res,
        },
        "gates": gates,
        "checkpoint": {
            "path": str(ckpt_path),
            "sha256": file_hash(ckpt_path),
        },
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)

    print("\n=== NEXUS-032 FINAL SUMMARY ===", flush=True)
    print(f"Status: {summary['status']} | Elapsed: {summary['elapsed_seconds']}s", flush=True)
    print(f"Topology: {model.topology()} | Compression vs Dense FP32: {storage_final['linear_compression_ratio_vs_dense']}x", flush=True)
    print(f"005R6 Retention Clean:   {r6_exam_clean['metrics']['all']['correct']}/{r6_exam_clean['metrics']['all']['total']} ({r6_clean_acc:.4f})", flush=True)
    print(f"005R6 Retention Corrupt: {r6_exam_corrupt['metrics']['all']['correct']}/{r6_exam_corrupt['metrics']['all']['total']} ({r6_corrupt_acc:.4f})", flush=True)
    print(f"NEXUS-032 Epistemic Exam:{epi_exam_res['correct']}/{epi_exam_res['total']} ({epi_exam_res['accuracy']:.4f})", flush=True)
    print(f"  - OOD 4-hop YES:       {ood_4hop['correct']}/{ood_4hop['total']} ({ood_4hop_acc:.4f})", flush=True)
    print(f"  - Order Invariance:    {order_res['both_correct']}/{order_res['total']} ({order_res['accuracy']:.4f})", flush=True)
    print(f"  - Counterfactual Flip: {cf_res['both_correct']}/{cf_res['total']} ({cf_res['accuracy']:.4f})", flush=True)
    print(f"Gates: {json.dumps(gates)}", flush=True)
    print(f"Summary saved: {summary_path}", flush=True)


if __name__ == "__main__":
    main()
