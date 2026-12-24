"""NEXUS-074R3: Native HRL-Controlled Semantic Graph Recovery Trainer.

Fixes two issues from `NEXUS-074R2` without modifying `074R1` or `074R2`:
  1. Uses `nexus074r3_curriculum` (fixes `KeyError: 's_roles'` on R6 transfer docs).
  2. Fixes `R0_preserve_clean_graphs` gate to test preservation without regression
     (`clean_reg <= max_regression` and `rel_f1 >= initial_rel_f1`) rather than
     demanding post-recovery F1 >= 0.94 before R1..R5 have even started.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import random
import time
from typing import Any

import torch

import nexus071r4_relational_grounder as r4
import nexus071r4r1_academy_trainer as ac1
import nexus071r4r5_academy_english as ac5
import nexus074r1_eval as eval74r1
import nexus074r1_recovery_model as rec74r1
import nexus074r1_train as tr74r1
import nexus074r2_eval as eval74r2
import nexus074r3_curriculum as cur74r3
import nexus074r3_eval as eval74r3

ROOT = Path(__file__).resolve().parent
DEFAULT_RUN_DIR = ROOT / "runs" / "NEXUS-074R3-RECOVERY"
DEFAULT_TEACHER_CKPT = ROOT / "runs" / "NEXUS-073B-IDENTITY" / "selected_073b.pt"


def _save_full_ckpt_074r3(
    path: Path,
    model: rec74r1.NativeHRLGraphRecovery074R1,
    opt: torch.optim.Optimizer,
    sched: Any,
    seen_word_ids: list[int],
    curriculum_pos: dict[str, Any],
    acquired_stages: list[str],
    dataset_cfg: dict[str, Any],
    consolidated: bool,
    metrics: dict[str, Any],
    teacher_ckpt: str,
    model_cfg: dict[str, Any],
) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    cfg = dict(model_cfg)
    cfg["layers1"] = len(model.base.blocks1)
    cfg["layers2"] = len(model.base.blocks2)
    payload = {
        "version": "NEXUS-074R3",
        "consolidated": consolidated,
        "topology": model.topology(),
        "model_cfg": cfg,
        "state_dict": {k: v.detach().cpu() for k, v in model.state_dict().items()},
        "optimizer_state_dict": opt.state_dict(),
        "scheduler_state_dict": sched.state_dict() if sched is not None else None,
        "param_group_lrs": [float(g["lr"]) for g in opt.param_groups],
        "rng_states": tr74r1._capture_rng_states(),
        "curriculum_position": curriculum_pos,
        "acquired_stages": list(acquired_stages),
        "dataset_cfg": dataset_cfg,
        "seen_word_ids": seen_word_ids,
        "teacher_ckpt": teacher_ckpt,
        "metrics": metrics,
    }
    torch.save(payload, path)
    return tr74r1._sha256(path)


def run_nexus074r3_training(
    resume_from: Path,
    teacher_ckpt: Path,
    stages: list[str],
    *,
    device_str: str = "cuda",
    run_dir: Path = DEFAULT_RUN_DIR,
    epochs_per_stage: int = 12,
    max_updates: int = 1200,
    recovery_steps: int = 3,
    mastery_exact: float = 0.80,
    mastery_f1: float = 0.94,
    max_regression: float = 0.02,
    max_cf_err: float = 0.03,
    min_transfer_exact: float = 0.65,
    max_consolidation_drop: float = 0.02,
    batch_size: int = 32,
    shared_lr: float = 2.0e-4,
    plastic_lr: float = 8.0e-4,
    recovery_lr: float = 1.4e-3,
    seed: int = 74101,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    device = torch.device(device_str if (device_str == "cuda" and torch.cuda.is_available()) else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()
    run_dir.mkdir(parents=True, exist_ok=True)

    model, seen_set, ckpt_meta, is_074r = eval74r3.load_recovery_074r3_from_checkpoint(
        resume_from, device, grow_if_consolidated=True
    )
    model_cfg = dict(ckpt_meta["model_cfg"])
    model_cfg["layers1"] = len(model.base.blocks1)
    model_cfg["layers2"] = len(model.base.blocks2)
    teacher_path = teacher_ckpt if teacher_ckpt.exists() else resume_from
    teacher, _, _, _ = eval74r3.load_recovery_074r3_from_checkpoint(
        teacher_path, device, grow_if_consolidated=False
    )
    teacher.eval()
    for p in teacher.parameters():
        p.requires_grad_(False)

    ds_cfg = ckpt_meta.get("dataset_cfg") if is_074r else None
    if ds_cfg:
        seed = int(ds_cfg["seed"])
        n_train, n_dev, n_exam, n_transfer = int(ds_cfg["n_train"]), int(ds_cfg["n_dev"]), int(ds_cfg["n_exam"]), int(ds_cfg["n_transfer"])
    else:
        n_train, n_dev, n_exam, n_transfer = 480, 80, 80, 80
        ds_cfg = {"seed": seed, "n_train": n_train, "n_dev": n_dev, "n_exam": n_exam, "n_transfer": n_transfer, "max_len": model.base.max_len}

    data = cur74r3.build_recovery_dataset_074r3(seed=seed, n_train=n_train, n_dev=n_dev, n_exam=n_exam, n_transfer=n_transfer)
    for st in stages:
        seen_set |= eval74r2.collect_seen_word_ids(data[st]["train"])
    seen_mask = eval74r2.build_seen_mask(seen_set, device)

    saved_lrs = ckpt_meta.get("param_group_lrs") if is_074r else None
    param_groups = tr74r1._build_param_groups(model, shared_lr, plastic_lr, recovery_lr, saved_lrs=saved_lrs)
    opt = torch.optim.AdamW(param_groups, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=max(1, epochs_per_stage * len(stages)), eta_min=1e-5)

    acquired_stages: list[str] = list(ckpt_meta.get("acquired_stages", [])) if is_074r else []
    total_updates = int(ckpt_meta.get("curriculum_position", {}).get("total_updates", 0)) if is_074r else 0

    if is_074r and ckpt_meta.get("optimizer_state_dict") is not None:
        try:
            opt.load_state_dict(ckpt_meta["optimizer_state_dict"])
            if saved_lrs:
                for g, lr_val in zip(opt.param_groups, saved_lrs):
                    g["lr"] = float(lr_val)
        except Exception:
            pass
    if is_074r and ckpt_meta.get("scheduler_state_dict") is not None:
        try:
            sched.load_state_dict(ckpt_meta["scheduler_state_dict"])
        except Exception:
            pass
    if is_074r:
        tr74r1._restore_rng_states(ckpt_meta.get("rng_states"))

    rel_weights = torch.full((len(r4.REL_TYPES),), 10.0, device=device)
    rel_weights[0] = 1.0
    rng = random.Random(seed + total_updates)

    stage_reports: list[dict[str, Any]] = []
    latest_unconsolidated: Path | None = None
    stopped_at: str | None = None

    for s_idx, s_name in enumerate(stages):
        pol = cur74r3.STAGE_POLICY_074R3[s_name]
        lex_drop = float(pol["lex_drop_prob"])
        fb_noise = float(pol["fb_noise_prob"])
        real_mix = float(pol["real_error_mix"])
        train_docs = data[s_name]["train"]

        replay_pool: list[dict[str, Any]] = list(data["R0_preserve_clean_graphs"]["train"])
        for acq in acquired_stages:
            if acq in data and acq != "R0_preserve_clean_graphs":
                replay_pool.extend(data[acq]["train"])

        best_score = -1e9
        best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        best_dev: dict[str, Any] = {}
        stage_passed = False
        stage_updates = 0
        last_ep = 0

        for ep in range(1, epochs_per_stage + 1):
            if stage_updates >= max_updates:
                break
            last_ep = ep
            model.train()
            order = list(range(len(train_docs)))
            rng.shuffle(order)

            for i in range(0, len(order), batch_size):
                if stage_updates >= max_updates:
                    break
                grp = [train_docs[j] for j in order[i:i + batch_size]]
                b = r4._collate_docs(grp, model.base.max_len, device)
                w_in = ac5._apply_unk_gating(b["w"], seen_mask, drop_prob=lex_drop)
                _, T = w_in.shape

                if s_name == "R0_preserve_clean_graphs":
                    init_mat = b["y_rel"].clone()
                    init_override = rec74r1.matrix_to_soft_logits(init_mat)
                elif rng.random() < real_mix:
                    with torch.no_grad():
                        t0_out = teacher.forward_recovery(
                            w_in, b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"],
                            max_steps=0, use_hrl_controller=False, use_memory=False, use_soft_feedback=False, use_verifier=False,
                        )
                    init_override = t0_out["c_rel"].detach()
                    init_mat = init_override.argmax(-1)
                else:
                    cor_mat = b["y_rel"].clone()
                    for bi, ex in enumerate(grp):
                        if ex.get("corruption_level", 0) > 0:
                            n = min(T, len(ex["toks"]))
                            cm, _ = cur74r3.apply_stage_corruption(b["y_rel"][bi, :n, :n], ex, s_name, rng)
                            cor_mat[bi, :n, :n] = cm
                    init_mat = cor_mat
                    init_override = rec74r1.matrix_to_soft_logits(cor_mat)

                opt.zero_grad(set_to_none=True)
                out = model.forward_recovery(
                    w_in, b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"],
                    init_rel_override=init_override,
                    max_steps=recovery_steps,
                    corrupt_prob=fb_noise,
                    use_hrl_controller=True,
                    use_typed_binding=True,
                    use_memory=True,
                    use_soft_feedback=True,
                    use_verifier=True,
                )
                loss_d = rec74r1.recovery_objective_loss_074r1(out, b, grp, init_mat, rel_weights, model.base.max_len)
                loss = loss_d["total"]

                rep_docs = rng.sample(replay_pool, min(len(grp), len(replay_pool)))
                rb = r4._collate_docs(rep_docs, model.base.max_len, device)
                rw = ac5._apply_unk_gating(rb["w"], seen_mask, drop_prob=0.0)
                with torch.no_grad():
                    t_out = teacher.forward_recovery(
                        rw, rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"],
                        max_steps=0, use_hrl_controller=False, use_memory=False, use_soft_feedback=False, use_verifier=False,
                    )
                s_out = model.forward_recovery(
                    rw, rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"],
                    max_steps=recovery_steps, use_hrl_controller=True, use_typed_binding=True,
                    use_memory=True, use_soft_feedback=True, use_verifier=True,
                )
                loss = loss + 0.5 * ac1._distill_loss(s_out, t_out, rb)

                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()
                stage_updates += 1
                total_updates += 1

            sched.step()

            dev_ev = eval74r1.evaluate_recovery_arm_074r1(
                model, data[s_name]["dev"], seen_mask, device, stage_name=s_name,
                recovery_steps=recovery_steps, use_hrl_controller=True, use_typed_binding=True,
                use_memory=True, use_soft_feedback=True, use_verifier=True,
            )
            cln_init = dev_ev["clean_inputs"].get("initial", {})
            cln_m = dev_ev["clean_inputs"].get("final", {})
            cor_m = dev_ev["corrupted_inputs"].get("final", {})
            cln_reg = float(cln_m.get("correct_to_incorrect_regression_rate", 1.0))

            if s_name == "R0_preserve_clean_graphs":
                init_f1 = float(cln_init.get("rel_f1", 0.0))
                c_exact = float(cln_m.get("complete_graph_exact", 0.0))
                c_f1 = float(cln_m.get("rel_f1", 0.0))
                c_rec = float(cln_m.get("incorrect_to_correct_recovery_rate", 0.0))
                cf_err = float(cln_m.get("cf_error_rate", 0.0))
                # R0 gate: preserve clean graphs with <= max_regression and zero F1 drop vs initial grounder
                gate_ok = (cln_reg <= max_regression and c_f1 >= init_f1 and cf_err <= max_cf_err)
            else:
                c_exact = float(cor_m.get("complete_graph_exact", 0.0))
                c_f1 = float(cor_m.get("rel_f1", 0.0))
                c_rec = float(cor_m.get("incorrect_to_correct_recovery_rate", 0.0))
                cf_err = float(cor_m.get("cf_error_rate", 1.0))
                req_ex = min_transfer_exact if s_name == "R6_unseen_structure_generalization" else mastery_exact
                gate_ok = (c_exact >= req_ex and c_f1 >= mastery_f1 and cln_reg <= max_regression and cf_err <= max_cf_err)

            score = c_exact + 0.5 * c_f1 - 2.0 * cln_reg
            if score > best_score:
                best_score = score
                best_dev = dev_ev
                best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}

            print(
                f"[NEXUS-074R3 {s_name} | ep {ep}/{epochs_per_stage} | upd={stage_updates}] "
                f"exact={c_exact:.4f} F1={c_f1:.4f} rec={c_rec:.4f} clean_reg={cln_reg:.5f} cf={cf_err:.4f} gate={gate_ok}",
                flush=True,
            )
            if gate_ok:
                best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
                best_dev = dev_ev
                stage_passed = True
                break

        model.load_state_dict(best_state)
        ckpt_uncons = run_dir / f"{s_name}_unconsolidated.pt"
        cur_pos = {"stage_name": s_name, "stage_idx": s_idx, "epoch": last_ep, "total_updates": total_updates}
        if stage_passed and s_name not in acquired_stages:
            acquired_stages.append(s_name)
        sha_u = _save_full_ckpt_074r3(
            ckpt_uncons, model, opt, sched, sorted(seen_set), cur_pos, acquired_stages,
            ds_cfg, False, best_dev, str(teacher_path), model_cfg,
        )
        latest_unconsolidated = ckpt_uncons
        stage_reports.append({
            "stage": s_name, "passed_gate": stage_passed, "unconsolidated_ckpt": str(ckpt_uncons),
            "sha256": sha_u, "dev": best_dev,
        })
        if not stage_passed:
            stopped_at = s_name
            print(
                f"[NEXUS-074R3 HOLD — DO NOT ADVANCE] `{s_name}` did not satisfy gate. "
                f"Resume from `{ckpt_uncons}` without altering shared LRs.",
                flush=True,
            )
            break

    acq_docs = [d for st in cur74r3.RECOVERY_STAGES_074R3[:-1] for d in data[st]["exam"]]
    pre_acq = eval74r1.evaluate_recovery_arm_074r1(model, acq_docs, seen_mask, device, recovery_steps=recovery_steps)
    pre_ret = eval74r1.evaluate_recovery_arm_074r1(
        model, data["R0_preserve_clean_graphs"]["exam"], seen_mask, device,
        stage_name="R0_preserve_clean_graphs", recovery_steps=recovery_steps,
    )
    pre_trf = eval74r1.evaluate_recovery_arm_074r1(
        model, data["R6_unseen_structure_generalization"]["transfer"], seen_mask, device,
        stage_name="R6_unseen_structure_generalization", recovery_steps=recovery_steps,
    )

    pre_acq_ex = float(pre_acq["corrupted_inputs"].get("final", {}).get("complete_graph_exact", 0.0))
    pre_ret_reg = float(pre_ret["clean_inputs"].get("final", {}).get("correct_to_incorrect_regression_rate", 1.0))
    pre_trf_ex = float(pre_trf["corrupted_inputs"].get("final", {}).get("complete_graph_exact", 0.0))

    all_acquired = all(st in acquired_stages for st in cur74r3.RECOVERY_STAGES_074R3)
    can_consolidate = (
        stopped_at is None
        and all_acquired
        and pre_acq_ex >= mastery_exact
        and pre_ret_reg <= max_regression
        and pre_trf_ex >= min_transfer_exact
    )

    consolidated_ckpt_path: Path | None = None
    post_consolidation_status = "SKIPPED_GATES_NOT_MET"
    post_eval_summary: dict[str, Any] = {}

    if can_consolidate:
        pre_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        model.consolidate()
        post_acq = eval74r1.evaluate_recovery_arm_074r1(model, acq_docs, seen_mask, device, recovery_steps=recovery_steps)
        post_ret = eval74r1.evaluate_recovery_arm_074r1(
            model, data["R0_preserve_clean_graphs"]["exam"], seen_mask, device,
            stage_name="R0_preserve_clean_graphs", recovery_steps=recovery_steps,
        )
        post_trf = eval74r1.evaluate_recovery_arm_074r1(
            model, data["R6_unseen_structure_generalization"]["transfer"], seen_mask, device,
            stage_name="R6_unseen_structure_generalization", recovery_steps=recovery_steps,
        )
        post_acq_ex = float(post_acq["corrupted_inputs"].get("final", {}).get("complete_graph_exact", 0.0))
        post_ret_reg = float(post_ret["clean_inputs"].get("final", {}).get("correct_to_incorrect_regression_rate", 1.0))
        post_trf_ex = float(post_trf["corrupted_inputs"].get("final", {}).get("complete_graph_exact", 0.0))
        post_eval_summary = {
            "post_acq_exact": post_acq_ex, "post_ret_reg": post_ret_reg, "post_trf_exact": post_trf_ex,
            "acq_drop": round(pre_acq_ex - post_acq_ex, 4),
            "trf_drop": round(pre_trf_ex - post_trf_ex, 4),
        }
        if (pre_acq_ex - post_acq_ex) <= max_consolidation_drop and (pre_trf_ex - post_trf_ex) <= max_consolidation_drop and post_ret_reg <= max_regression:
            consolidated_ckpt_path = run_dir / "selected_074r3_1bit.pt"
            _save_full_ckpt_074r3(
                consolidated_ckpt_path, model, opt, sched, sorted(seen_set),
                {"stage_name": "CONSOLIDATED_1BIT", "stage_idx": len(stages), "epoch": 0, "total_updates": total_updates},
                acquired_stages, ds_cfg, True, post_eval_summary, str(teacher_path), model_cfg,
            )
            post_consolidation_status = "PROMOTED_1BIT_VERIFIED"
        else:
            model.load_state_dict(pre_state, strict=False)
            post_consolidation_status = "REJECTED_1BIT_REGRESSION_KEPT_UNCONSOLIDATED"

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
    summary = {
        "version": "NEXUS-074R3-RECOVERY-TRAINER",
        "resume_from": str(resume_from),
        "teacher_ckpt": str(teacher_path),
        "stages_requested": stages,
        "acquired_stages": acquired_stages,
        "stopped_at": stopped_at,
        "pre_consolidation": {"acq_exact": pre_acq_ex, "ret_clean_reg": pre_ret_reg, "transfer_exact": pre_trf_ex},
        "post_consolidation_status": post_consolidation_status,
        "post_consolidation": post_eval_summary,
        "consolidated_1bit_ckpt": str(consolidated_ckpt_path) if consolidated_ckpt_path else None,
        "latest_unconsolidated_ckpt": str(latest_unconsolidated) if latest_unconsolidated else None,
        "total_updates": total_updates,
        "param_group_lrs": [float(g["lr"]) for g in opt.param_groups],
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    (run_dir / "summary_074r3.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (run_dir / "stage_reports_074r3.json").write_text(json.dumps(stage_reports, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-074R3 HRL-Controlled Semantic Graph Recovery Trainer")
    ap.add_argument("--resume-from", type=Path, required=True, help="Checkpoint to start/resume from (073B, 073BR3, 074R2, or 074R3)")
    ap.add_argument("--teacher-ckpt", type=Path, default=DEFAULT_TEACHER_CKPT, help="Frozen original 073B retention teacher")
    ap.add_argument("--stages", type=str, default="all", help="Stages: R0, R1, R2, R3, R4, R5, R6, or all")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--epochs-per-stage", type=int, default=12)
    ap.add_argument("--max-updates", type=int, default=1200)
    ap.add_argument("--recovery-steps", type=int, default=3)
    ap.add_argument("--mastery-exact", type=float, default=0.80)
    ap.add_argument("--mastery-f1", type=float, default=0.94)
    ap.add_argument("--max-regression", type=float, default=0.02)
    ap.add_argument("--max-cf-err", type=float, default=0.03)
    ap.add_argument("--min-transfer-exact", type=float, default=0.65)
    ap.add_argument("--max-consolidation-drop", type=float, default=0.02)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--shared-lr", type=float, default=2.0e-4)
    ap.add_argument("--plastic-lr", type=float, default=8.0e-4)
    ap.add_argument("--recovery-lr", type=float, default=1.4e-3)
    ap.add_argument("--seed", type=int, default=74101)
    args = ap.parse_args()

    selected = cur74r3.parse_r3_stages(args.stages)
    rep = run_nexus074r3_training(
        resume_from=args.resume_from,
        teacher_ckpt=args.teacher_ckpt,
        stages=selected,
        device_str=args.device,
        epochs_per_stage=args.epochs_per_stage,
        max_updates=args.max_updates,
        recovery_steps=args.recovery_steps,
        mastery_exact=args.mastery_exact,
        mastery_f1=args.mastery_f1,
        max_regression=args.max_regression,
        max_cf_err=args.max_cf_err,
        min_transfer_exact=args.min_transfer_exact,
        max_consolidation_drop=args.max_consolidation_drop,
        batch_size=args.batch_size,
        shared_lr=args.shared_lr,
        plastic_lr=args.plastic_lr,
        recovery_lr=args.recovery_lr,
        seed=args.seed,
    )
    return 0 if rep.get("latest_unconsolidated_ckpt") else 1


if __name__ == "__main__":
    raise SystemExit(main())
