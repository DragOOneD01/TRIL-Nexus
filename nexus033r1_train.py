"""NEXUS-033R1: Clean Branch 1 Growth from validated 005R6 + Damped 70/30 EMA Experience + Promotion Gate.

Respects strict inter-stage promotion: never builds on top of a PARTIAL_OR_FAIL branch.
Starts from the last 100%-validated parent (`runs/NEXUS-005R6/soft_corrupt/selected.pt`, read-only),
consolidates Branch 0 to 1-bit uint8, grows Branch 1 (`rank=128`, `gate=0.0`), trains with:
  - DampedExperienceBank (70% uniform + 30% EMA error focus, max ratio 2.0x -> zero ping-pong)
  - Proven 005R6 retention protection (`r6_batch=24`, `r6_weight=2.5`, adaptive up to `4.5`)
  - `resume.pt` checkpointing every 100 steps
  - Strict Promotion Gate (`PROMOTED` only if ALL 9 gates pass, including every verdict >= 85%).
"""
from __future__ import annotations

import argparse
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
from nexus032_data import (
    make_counterfactual_pairs,
    make_order_invariance_pairs,
    make_split,
    split_digest,
)
from nexus032_model import (
    load_from_r6_checkpoint,
    pack_epistemic,
    save_grown_checkpoint,
)
from nexus032_train import (
    DEFAULT_PARENT,
    capture_epistemic_logits,
    capture_r6_logits,
    check_epistemic_parity,
    check_r6_parity,
    eval_epistemic,
    eval_pairs,
    lr_for_step,
)
from nexus033r1_experience import DampedExperienceBank

ROOT = Path(__file__).resolve().parent


def min_verdict_accuracy(epi_res: dict) -> float:
    return min(v["correct"] / max(1, v["total"]) for v in epi_res["by_verdict"].values())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parent", type=Path, default=DEFAULT_PARENT)
    ap.add_argument("--resume", type=Path, default=None)
    ap.add_argument("--steps", type=int, default=1600)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--r6-batch", type=int, default=24)
    ap.add_argument("--eval-batch", type=int, default=64)
    ap.add_argument("--eval-every", type=int, default=100)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--min-lr", type=float, default=1e-5)
    ap.add_argument("--warmup", type=int, default=100)
    ap.add_argument("--rounds", type=int, default=4)
    ap.add_argument("--r6-weight", type=float, default=2.5)
    ap.add_argument("--r6-weight-max", type=float, default=4.5)
    ap.add_argument("--eval-seed", type=int, default=3201)
    ap.add_argument("--train-seed", type=int, default=3311)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-033R1-PROMOTED-B1")
    args = ap.parse_args()

    device = device_for(args.device)
    setup(args.train_seed, device)
    t0 = time.perf_counter()

    if args.resume is not None:
        out_dir = args.resume.parent
    else:
        ts = str(time.time_ns())
        out_dir = args.out_root / ts
        out_dir.mkdir(parents=True, exist_ok=True)
    resume_path = out_dir / "resume.pt"

    parent_sha = file_hash(args.parent)
    src_hashes = {
        name: file_hash(ROOT / name)
        for name in (
            "nexus032_data.py",
            "nexus032_model.py",
            "nexus032_train.py",
            "nexus033r1_experience.py",
            "nexus033r1_train.py",
        )
    }

    print(f"NEXUS-033R1 start | device={device} | steps={args.steps} | out={out_dir}", flush=True)

    # 1. Exact apples-to-apples disjoint splits + disjoint diagnostic split.
    r6_ban = r6.historical()
    r6_train = r6.dataset(args.train_seed + 11, "train", 40, r6_ban, train=True)
    r6_dev = r6.dataset(args.eval_seed + 12, "dev", 6, r6_ban, train=False)
    r6_exam = r6.dataset(args.eval_seed + 13, "exam", 8, r6_ban, train=False)

    epi_dev, seen_epi = make_split(args.eval_seed + 101, "dev", per_spec=16, banned=set(), include_ood=False)
    epi_exam, seen_epi = make_split(args.eval_seed + 202, "exam", per_spec=24, banned=seen_epi, include_ood=True)
    epi_order_pairs = make_order_invariance_pairs(epi_exam, seed=args.eval_seed + 303, count=48)
    epi_cf_pairs = make_counterfactual_pairs(seed=args.eval_seed + 404, banned=seen_epi, count=32)
    epi_diag, seen_all = make_split(args.train_seed + 505, "diag", per_spec=12, banned=seen_epi, include_ood=False)

    # 2. Stage 1: Load validated 005R6 parent & consolidate Branch 0 -> 1-bit uint8.
    print("Stage 1: Loading validated 005R6 parent & consolidating Branch 0 to 1-bit uint8...", flush=True)
    model, _ = load_from_r6_checkpoint(args.parent, device)
    r6_dev_before = capture_r6_logits(model, r6_dev, device, args.eval_batch)
    model.consolidate()
    parity_b0 = check_r6_parity(r6_dev_before, model, r6_dev, device, args.eval_batch)
    if not parity_b0["pass"]:
        raise RuntimeError(f"Branch 0 consolidation parity failed: {parity_b0}")
    print(f"  Branch 0 consolidated | parity={parity_b0['pass']} (diff={parity_b0['max_abs_logit_diff']:.2e})", flush=True)

    # 3. Stage 2: Grow Branch 1 (`rank=128`, `gate=0.0`) & prove zero-interference parity.
    print("Stage 2: Growing Branch 1 (rank=128, gate=0.0)...", flush=True)
    model.grow()
    model.freeze_for_new_branch()
    parity_grow = check_r6_parity(r6_dev_before, model, r6_dev, device, args.eval_batch)
    if not parity_grow["pass"]:
        raise RuntimeError(f"Branch 1 grow parity failed: {parity_grow}")
    print(f"  Branch 1 grown | parity={parity_grow['pass']} (diff={parity_grow['max_abs_logit_diff']:.2e})", flush=True)
    del r6_dev_before

    # 4. Stage 3: Damped 70/30 EMA Experience Training + Strong 005R6 Protection + resume.pt.
    trainable = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(trainable, lr=args.lr, weight_decay=0.01, foreach=False, fused=False)
    train_rng = random.Random(args.train_seed + 999)
    bank = DampedExperienceBank(uniform_mix=0.70, ema_alpha=0.30, max_ratio=2.0)

    start_step = 1
    cur_r6_weight = float(args.r6_weight)
    best_state = cpu_state(model)
    best_score = (-1, -1, -1.0, -1.0, -1.0)
    best_step = 0
    history: list[dict] = []

    if args.resume is not None and args.resume.exists():
        cp = ckpt_load(args.resume)
        model.load_state_dict(cp["model"], strict=True)
        opt.load_state_dict(cp["optimizer"])
        start_step = int(cp["step"]) + 1
        cur_r6_weight = float(cp["cur_r6_weight"])
        best_state = cp["best_state"]
        best_score = tuple(cp["best_score"])
        best_step = int(cp["best_step"])
        history = list(cp["history"])
        bank = DampedExperienceBank.from_dict(cp["experience_bank"])
        train_rng.setstate(cp["train_rng_state"])
        print(f"Resumed NEXUS-033R1 from step {start_step - 1} (best_step={best_step})", flush=True)

    print("Stage 3: Training Branch 1 (70/30 damped EMA experience + r6_weight=2.5)...", flush=True)
    reset_mem(device)

    for step in range(start_step, args.steps + 1):
        model.train()
        cur_lr = lr_for_step(step - 1, args.steps, args.warmup, args.lr, args.min_lr)
        for pg in opt.param_groups:
            pg["lr"] = cur_lr

        opt.zero_grad(set_to_none=True)

        epi_rows = bank.sample_batch(train_rng, args.batch, seen_all)
        epi_logits, _ = model.forward_epistemic(pack_epistemic(epi_rows, device), rounds=args.rounds)
        epi_targets = torch.tensor([r.verdict for r in epi_rows], device=device, dtype=torch.long)
        loss_epi = F.cross_entropy(epi_logits, epi_targets)

        r6_rows = r6.sample(r6_train, args.train_seed, step, args.r6_batch)
        r6_final, r6_stack = r6.rollout(model, list(map(r6.public, r6_rows)), device, "soft_corrupt", seed=step, prob=0.25)
        loss_r6 = r6.loss_for(r6_final, r6_stack, r6_rows, device, "soft_corrupt")

        loss = loss_epi + cur_r6_weight * loss_r6
        loss.backward()
        torch.nn.utils.clip_grad_norm_(trainable, 1.0)
        opt.step()

        if step % args.eval_every == 0 or step == args.steps:
            epi_res = eval_epistemic(model, epi_dev, device, args.eval_batch, args.rounds)
            min_v = min_verdict_accuracy(epi_res)
            r6_res = r6.assess(model, r6_dev, device, "soft_corrupt", args.eval_batch, prob=0.0, seed=args.eval_seed)
            r6_acc = r6_res["metrics"]["all"]["correct"] / r6_res["metrics"]["all"]["total"]

            snap = bank.update_from_model(model, epi_diag, device, args.eval_batch, args.rounds, tag=f"step_{step}")
            top2 = sorted(snap["sampling_weights"].items(), key=lambda kv: kv[1], reverse=True)[:2]

            if r6_acc < 1.0:
                cur_r6_weight = min(args.r6_weight_max, cur_r6_weight + 0.5)

            rec = {
                "step": step,
                "lr": round(cur_lr, 7),
                "r6_weight": round(cur_r6_weight, 2),
                "loss_epi": round(float(loss_epi.item()), 4),
                "loss_r6": round(float(loss_r6.item()), 4),
                "epi_dev_acc": round(epi_res["accuracy"], 4),
                "min_verdict_dev_acc": round(min_v, 4),
                "epi_dev_correct": epi_res["correct"],
                "epi_dev_total": epi_res["total"],
                "r6_dev_acc": round(r6_acc, 4),
                "r6_dev_correct": r6_res["metrics"]["all"]["correct"],
                "r6_dev_total": r6_res["metrics"]["all"]["total"],
                "top_focus_specs": top2,
            }
            history.append(rec)
            print(
                f"  step {step:4d}/{args.steps} | lr={cur_lr:.2e} | r6_w={cur_r6_weight:.1f} "
                f"| epi_dev={rec['epi_dev_correct']}/{rec['epi_dev_total']} ({rec['epi_dev_acc']:.3f}, min_cls={min_v:.3f}) "
                f"| r6_dev={rec['r6_dev_correct']}/{rec['r6_dev_total']} ({rec['r6_dev_acc']:.3f})",
                flush=True,
            )

            score_key = (int(r6_acc >= 0.99), int(min_v >= 0.85), round(epi_res["accuracy"], 4), round(min_v, 4), r6_acc)
            if score_key > best_score:
                best_score = score_key
                best_step = step
                best_state = cpu_state(model)

            ckpt_save(
                resume_path,
                {
                    "step": step,
                    "cur_r6_weight": cur_r6_weight,
                    "model": cpu_state(model),
                    "optimizer": opt.state_dict(),
                    "best_state": best_state,
                    "best_score": list(best_score),
                    "best_step": best_step,
                    "history": history,
                    "experience_bank": bank.to_dict(),
                    "train_rng_state": train_rng.getstate(),
                },
            )

    peak_train_mem = mem(device)
    model.load_state_dict(best_state, strict=True)
    print(f"Restored best balanced Branch 1 candidate from step {best_step} (score={best_score}).", flush=True)

    # 5. Stage 4: Consolidate Branch 1 -> 1-bit uint8 (topology: frozen=2, active=False).
    print("Stage 4: Consolidating Branch 1 into 1-bit uint8 LittleBit-2 buffers...", flush=True)
    r6_before_b1 = capture_r6_logits(model, r6_dev, device, args.eval_batch)
    epi_before_b1 = capture_epistemic_logits(model, epi_dev, device, args.eval_batch, args.rounds)
    model.consolidate_all()
    parity_b1_r6 = check_r6_parity(r6_before_b1, model, r6_dev, device, args.eval_batch)
    parity_b1_epi = check_epistemic_parity(epi_before_b1, model, epi_dev, device, args.eval_batch, args.rounds)
    storage_final = model.storage_report()
    if not (parity_b1_r6["pass"] and parity_b1_epi["pass"]):
        raise RuntimeError(f"Branch 1 consolidation parity failed: r6={parity_b1_r6}, epi={parity_b1_epi}")

    # 6. Stage 5: Full Disjoint Exams + Strict Promotion Gate.
    print("Stage 5: Running full disjoint exams & strict promotion gate...", flush=True)
    clean(device)
    reset_mem(device)
    r6_exam_clean = r6.assess(model, r6_exam, device, "soft_corrupt", args.eval_batch, prob=0.0, seed=args.eval_seed)
    r6_exam_corrupt = r6.assess(model, r6_exam, device, "soft_corrupt", args.eval_batch, prob=1.0, seed=args.eval_seed)
    epi_exam_res = eval_epistemic(model, epi_exam, device, args.eval_batch, args.rounds)
    order_res = eval_pairs(model, epi_order_pairs, device, args.eval_batch, args.rounds, require_same_pred=True)
    cf_res = eval_pairs(model, epi_cf_pairs, device, args.eval_batch, args.rounds, require_same_pred=False)
    eval_mem = mem(device)

    bank.update_from_model(model, epi_diag, device, args.eval_batch, args.rounds, tag="final_frozen_b2")
    exp_bank_path = out_dir / "experience_bank.json"
    bank.save(exp_bank_path)

    r6_clean_acc = r6_exam_clean["metrics"]["all"]["correct"] / r6_exam_clean["metrics"]["all"]["total"]
    r6_corrupt_acc = r6_exam_corrupt["metrics"]["all"]["correct"] / r6_exam_corrupt["metrics"]["all"]["total"]
    exam_min_v = min_verdict_accuracy(epi_exam_res)
    ood_4hop = epi_exam_res["by_group"].get("4hop_yes", {"correct": 0, "total": 0})
    ood_4hop_acc = ood_4hop["correct"] / max(1, ood_4hop["total"])

    gates = {
        "b0_consolidate_parity": parity_b0["pass"],
        "b1_grow_zero_interference": parity_grow["pass"],
        "b1_consolidate_parity": bool(parity_b1_r6["pass"] and parity_b1_epi["pass"]),
        "r6_clean_retention_ge_99": bool(r6_clean_acc >= 0.99),
        "r6_corrupt_retention_ge_98": bool(r6_corrupt_acc >= 0.98),
        "epi_exam_ge_90": bool(epi_exam_res["accuracy"] >= 0.90),
        "all_4_verdicts_ge_85": bool(exam_min_v >= 0.85),
        "order_invariance_ge_90": bool(order_res["accuracy"] >= 0.90),
        "counterfactual_flip_ge_90": bool(cf_res["accuracy"] >= 0.90),
    }
    promoted = all(gates.values())
    promotion_status = "PROMOTED" if promoted else "REJECTED"

    ckpt_path = out_dir / ("hlr_promoted_b2.pt" if promoted else "hlr_rejected_b2.pt")
    save_grown_checkpoint(
        model,
        ckpt_path,
        meta={
            "parent_path": str(args.parent),
            "parent_sha256": parent_sha,
            "best_step": best_step,
            "gates": gates,
            "promotion_status": promotion_status,
            "experience_bank_path": str(exp_bank_path),
        },
    )

    summary = {
        "version": "NEXUS-033R1-PROMOTED-B1",
        "promotion_status": promotion_status,
        "status": "PASS" if promoted else "REJECTED_NOT_PROMOTED",
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "parent": {"path": str(args.parent), "sha256": parent_sha},
        "source_hashes": src_hashes,
        "dataset_digests": {
            "epi_dev": split_digest(epi_dev),
            "epi_exam": split_digest(epi_exam),
            "epi_diag": split_digest(epi_diag),
        },
        "args": {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()},
        "topology_final": model.topology(),
        "parity": {
            "b0_consolidate": parity_b0,
            "b1_grow": parity_grow,
            "b1_consolidate_r6": parity_b1_r6,
            "b1_consolidate_epi": parity_b1_epi,
        },
        "storage": {"final_2branch_packed": storage_final},
        "memory": {"peak_train": peak_train_mem, "eval": eval_mem},
        "training": {"best_step": best_step, "final_r6_weight": cur_r6_weight, "history": history},
        "exams": {
            "r6_retention_clean": {"all": r6_exam_clean["metrics"]["all"], "accuracy": round(r6_clean_acc, 4)},
            "r6_retention_corrupt": {"all": r6_exam_corrupt["metrics"]["all"], "accuracy": round(r6_corrupt_acc, 4)},
            "nexus033r1_epistemic_exam": epi_exam_res,
            "min_verdict_accuracy": round(exam_min_v, 4),
            "ood_4hop_yes": {**ood_4hop, "accuracy": round(ood_4hop_acc, 4)},
            "order_invariance": order_res,
            "counterfactual_flip": cf_res,
        },
        "gates": gates,
        "artifacts": {
            "checkpoint": {"path": str(ckpt_path), "sha256": file_hash(ckpt_path)},
            "experience_bank": {"path": str(exp_bank_path), "sha256": file_hash(exp_bank_path)},
        },
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)

    print("\n=== NEXUS-033R1 FINAL SUMMARY ===", flush=True)
    print(f"Promotion Status: {promotion_status} | Elapsed: {summary['elapsed_seconds']}s", flush=True)
    print(
        f"Topology: {model.topology()} | Total Size: {storage_final['total_model_bytes'] / 1e6:.2f} MB "
        f"| Compression vs Dense FP32: {storage_final['linear_compression_ratio_vs_dense']}x",
        flush=True,
    )
    print(f"005R6 Retention Clean:   {r6_exam_clean['metrics']['all']['correct']}/{r6_exam_clean['metrics']['all']['total']} ({r6_clean_acc:.4f})", flush=True)
    print(f"005R6 Retention Corrupt: {r6_exam_corrupt['metrics']['all']['correct']}/{r6_exam_corrupt['metrics']['all']['total']} ({r6_corrupt_acc:.4f})", flush=True)
    print(f"Epistemic Exam (288):    {epi_exam_res['correct']}/{epi_exam_res['total']} ({epi_exam_res['accuracy']:.4f}, min_verdict={exam_min_v:.4f})", flush=True)
    print(f"  - By Verdict:          {epi_exam_res['by_verdict']}", flush=True)
    print(f"  - OOD 4-hop YES:       {ood_4hop['correct']}/{ood_4hop['total']} ({ood_4hop_acc:.4f})", flush=True)
    print(f"  - Order Invariance:    {order_res['both_correct']}/{order_res['total']} ({order_res['accuracy']:.4f})", flush=True)
    print(f"  - Counterfactual Flip: {cf_res['both_correct']}/{cf_res['total']} ({cf_res['accuracy']:.4f})", flush=True)
    print(f"Gates: {json.dumps(gates)}", flush=True)
    print(f"Summary saved: {summary_path}", flush=True)


if __name__ == "__main__":
    main()
