"""NEXUS-074R5: Native Cognitive Recovery Trainer (Sections A–H).

Key guarantees:
  - Integrates real frozen 005R7/006/008/012R6 checkpoints via explicit trainable adapters.
  - Uses COMPLETE original 073B inference path (Pass 1 + Pass 2 Soft Feedback) as retention
    teacher; fails explicitly if `--teacher-ckpt` is missing.
  - Calibrated corruption logits (`confident_wrong` + `uncertain`) — zero artificial ±5 walls.
  - Atomic checkpoint consistency: saves separate `<stage>_best_eval.pt` (model, optimizer,
    scheduler, RNG, curriculum state from the EXACT same best-eval iteration) and
    `<stage>_latest_continuation.pt`; fails explicitly on any restoration error.
  - Per-stage acquisition + unseen-entity transfer + clean retention gates before advancing.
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
import nexus071r4r5_academy_english as ac5
import nexus074r1_train as tr74r1
import nexus074r2_eval as eval74r2
import nexus074r5_curriculum as cur74r5
import nexus074r5_eval as eval74r5
import nexus074r5_recovery_model as rec74r5

ROOT = Path(__file__).resolve().parent
DEFAULT_RUN_DIR = ROOT / "runs" / "NEXUS-074R5-RECOVERY"
DEFAULT_TEACHER_CKPT = ROOT / "runs" / "NEXUS-073B-IDENTITY" / "selected_073b.pt"


def _capture_atomic_snapshot(
    model: rec74r5.NativeCognitiveRecovery074R5,
    opt: torch.optim.Optimizer,
    sched: Any,
    curriculum_pos: dict[str, Any],
    acquired_stages: list[str],
    metrics: dict[str, Any],
) -> dict[str, Any]:
    """Section G: Capture model, optimizer, scheduler, RNG & curriculum from the EXACT same iteration."""
    return {
        "state_dict": {k: v.detach().cpu().clone() for k, v in model.state_dict().items()},
        "optimizer_state_dict": copy.deepcopy(opt.state_dict()),
        "scheduler_state_dict": copy.deepcopy(sched.state_dict()),
        "param_group_lrs": [float(g["lr"]) for g in opt.param_groups],
        "rng_states": tr74r1._capture_rng_states(),
        "curriculum_position": dict(curriculum_pos),
        "acquired_stages": list(acquired_stages),
        "metrics": metrics,
    }


def _save_snapshot_074r5(
    path: Path,
    snap: dict[str, Any],
    model: rec74r5.NativeCognitiveRecovery074R5,
    seen_word_ids: list[int],
    dataset_cfg: dict[str, Any],
    model_cfg: dict[str, Any],
    consolidated: bool,
    teacher_ckpt: str,
) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    cfg = dict(model_cfg)
    cfg["layers1"] = len(model.base.blocks1)
    cfg["layers2"] = len(model.base.blocks2)
    payload = {
        "version": "NEXUS-074R5",
        "consolidated": consolidated,
        "topology": model.topology(),
        "model_cfg": cfg,
        "state_dict": snap["state_dict"],
        "optimizer_state_dict": snap["optimizer_state_dict"],
        "scheduler_state_dict": snap["scheduler_state_dict"],
        "param_group_lrs": snap["param_group_lrs"],
        "rng_states": snap["rng_states"],
        "curriculum_position": snap["curriculum_position"],
        "acquired_stages": snap["acquired_stages"],
        "dataset_cfg": dataset_cfg,
        "seen_word_ids": seen_word_ids,
        "teacher_ckpt": teacher_ckpt,
        "metrics": snap["metrics"],
    }
    torch.save(payload, path)
    return tr74r1._sha256(path)


def _restore_rng_strict(rng_states: dict[str, Any]) -> None:
    """Section G: Strict RNG restoration — raises RuntimeError on failure instead of silent pass."""
    if not isinstance(rng_states, dict) or "python" not in rng_states or "torch_cpu" not in rng_states:
        raise RuntimeError("Invalid or incomplete `rng_states` in NEXUS-074R5 continuation checkpoint.")
    random.setstate(rng_states["python"])
    cpu_st = rng_states["torch_cpu"]
    if isinstance(cpu_st, torch.Tensor):
        cpu_st = cpu_st.detach().to(device="cpu", dtype=torch.uint8)
    torch.set_rng_state(cpu_st)
    if torch.cuda.is_available() and rng_states.get("torch_cuda") is not None:
        cuda_st = [
            s.detach().to(device="cpu", dtype=torch.uint8) if isinstance(s, torch.Tensor) else s
            for s in rng_states["torch_cuda"]
        ]
        torch.cuda.set_rng_state_all(cuda_st)


def _build_param_groups_074r5(
    model: rec74r5.NativeCognitiveRecovery074R5,
    shared_lr: float,
    plastic_lr: float,
    adapter_lr: float,
    saved_lrs: list[float] | None = None,
) -> list[dict[str, Any]]:
    """Separate shared backbone, active plastic branch, and explicit representation adapters."""
    adapter_prefixes = ("typed_binding_005r7.", "hrl_controller_006.", "verifier_008.", "premise_verifier_012r6.", "rel_feedback.", "self_loop_suppress")
    shared_p, plastic_p, adapter_p = [], [], []
    for name, p in model.named_parameters():
        if not p.requires_grad:
            continue
        if name.startswith(adapter_prefixes):
            adapter_p.append(p)
        elif "plastic" in name or "gate" in name:
            plastic_p.append(p)
        else:
            shared_p.append(p)

    lrs = saved_lrs if (saved_lrs and len(saved_lrs) == 3) else [shared_lr, plastic_lr, adapter_lr]
    groups = []
    if shared_p:
        groups.append({"name": "shared_backbone", "params": shared_p, "lr": float(lrs[0])})
    if plastic_p:
        groups.append({"name": "active_plastic", "params": plastic_p, "lr": float(lrs[1])})
    if adapter_p:
        groups.append({"name": "cognitive_adapters_and_feedback", "params": adapter_p, "lr": float(lrs[2])})
    return groups


def run_nexus074r5_training(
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
    min_transfer_exact: float = 0.70,
    max_regression: float = 0.02,
    max_cf_err: float = 0.03,
    max_consolidation_drop: float = 0.02,
    batch_size: int = 32,
    shared_lr: float = 1.5e-4,
    plastic_lr: float = 7.0e-4,
    adapter_lr: float = 1.2e-3,
    seed: int = 74501,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    device = torch.device(device_str if (device_str == "cuda" and torch.cuda.is_available()) else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()
    run_dir.mkdir(parents=True, exist_ok=True)

    # Section F: Fail explicitly if requested teacher checkpoint is missing!
    teacher_base = rec74r5.load_complete_073b_teacher_base(teacher_ckpt, device)

    # Load model (073B, 073BR3, or 074R5 continuation checkpoint)
    model, seen_set, ckpt_meta, is_074r5 = rec74r5.load_recovery_074r5_from_checkpoint(
        resume_from, device, grow_if_consolidated=True
    )
    model_cfg = dict(ckpt_meta["model_cfg"])
    model_cfg["layers1"] = len(model.base.blocks1)
    model_cfg["layers2"] = len(model.base.blocks2)

    ds_cfg = ckpt_meta.get("dataset_cfg") if is_074r5 else None
    if ds_cfg:
        seed = int(ds_cfg["seed"])
        n_train, n_dev, n_exam, n_transfer = int(ds_cfg["n_train"]), int(ds_cfg["n_dev"]), int(ds_cfg["n_exam"]), int(ds_cfg["n_transfer"])
    else:
        n_train, n_dev, n_exam, n_transfer = 400, 80, 80, 80
        ds_cfg = {"seed": seed, "n_train": n_train, "n_dev": n_dev, "n_exam": n_exam, "n_transfer": n_transfer, "max_len": model.base.max_len}

    data = cur74r5.build_recovery_dataset_074r5(seed=seed, n_train=n_train, n_dev=n_dev, n_exam=n_exam, n_transfer=n_transfer)
    for st in stages:
        seen_set |= eval74r2.collect_seen_word_ids(data[st]["train"])
    seen_mask = eval74r2.build_seen_mask(seen_set, device)

    saved_lrs = ckpt_meta.get("param_group_lrs") if is_074r5 else None
    param_groups = _build_param_groups_074r5(model, shared_lr, plastic_lr, adapter_lr, saved_lrs=saved_lrs)
    opt = torch.optim.AdamW(param_groups, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=max(1, epochs_per_stage * len(stages)), eta_min=1e-5)

    acquired_stages: list[str] = list(ckpt_meta.get("acquired_stages", [])) if is_074r5 else []
    total_updates = int(ckpt_meta.get("curriculum_position", {}).get("total_updates", 0)) if is_074r5 else 0

    # Section G: Strict restoration — never silently ignore restoration failures on 074R5 resume!
    if is_074r5:
        if ckpt_meta.get("optimizer_state_dict") is None or ckpt_meta.get("scheduler_state_dict") is None:
            raise RuntimeError(f"Continuation checkpoint `{resume_from}` is missing optimizer or scheduler state.")
        opt.load_state_dict(ckpt_meta["optimizer_state_dict"])
        if saved_lrs:
            for g, lr_val in zip(opt.param_groups, saved_lrs):
                g["lr"] = float(lr_val)
        sched.load_state_dict(ckpt_meta["scheduler_state_dict"])
        _restore_rng_strict(ckpt_meta["rng_states"])

    rel_weights = torch.full((len(r4.REL_TYPES),), 10.0, device=device)
    rel_weights[0] = 1.0
    rng = random.Random(seed + total_updates)

    stage_reports: list[dict[str, Any]] = []
    latest_best_ckpt: Path | None = None
    latest_cont_ckpt: Path | None = None
    stopped_at: str | None = None

    for s_idx, s_name in enumerate(stages):
        pol = cur74r5.STAGE_POLICY_074R5[s_name]
        lex_drop = float(pol["lex_drop_prob"])
        fb_noise = float(pol["fb_noise_prob"])
        real_mix = float(pol["real_error_mix"])
        train_docs = data[s_name]["train"]

        # Replay pool: R0 clean graphs + all previously acquired stages
        replay_pool: list[dict[str, Any]] = list(data["R0_preserve_clean_graphs"]["train"])
        for acq in acquired_stages:
            if acq in data and acq != "R0_preserve_clean_graphs":
                replay_pool.extend(data[acq]["train"])

        best_score = -1e9
        best_snap: dict[str, Any] | None = None
        latest_snap: dict[str, Any] | None = None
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

                # Complete original 073B teacher predictions (Pass 1 + Pass 2 Soft Feedback!)
                t_full = rec74r5.run_complete_073b_teacher(teacher_base, w_in, b)
                nat_rel = t_full["f_rel"].detach()

                if s_name == "R0_preserve_clean_graphs":
                    init_override, _ = cur74r5.calibrated_corruption_logits(b["y_rel"], b["y_rel"], nat_rel, mode="clean")
                    init_mat = b["y_rel"].clone()
                elif rng.random() < real_mix:
                    # Real complete 073B grounder errors!
                    init_override = nat_rel
                    init_mat = init_override.argmax(-1)
                else:
                    cor_mat = b["y_rel"].clone()
                    modes: list[str] = []
                    for bi, ex in enumerate(grp):
                        if ex.get("corruption_level", 0) > 0:
                            n = min(T, len(ex["toks"]))
                            cm, _, cmode = cur74r5.apply_stage_corruption_074r5(b["y_rel"][bi, :n, :n], ex, s_name, rng)
                            cor_mat[bi, :n, :n] = cm
                            modes.append(cmode)
                    use_m = "uncertain" if modes.count("uncertain") > len(modes) // 2 else "confident_wrong"
                    init_override, _ = cur74r5.calibrated_corruption_logits(b["y_rel"], cor_mat, nat_rel, mode=use_m)
                    init_mat = cor_mat

                opt.zero_grad(set_to_none=True)
                out = model.forward_recovery(
                    w_in, b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"],
                    init_rel_override=init_override,
                    max_steps=recovery_steps,
                    corrupt_prob=fb_noise,
                    use_hrl_006=True,
                    use_typed_binding_005r7=True,
                    use_soft_feedback=True,
                    use_verifiers=True,
                )
                loss_d = rec74r5.recovery_objective_loss_074r5(out, b, grp, init_mat, rel_weights, model.base.max_len)
                loss = loss_d["total"]

                # Section F: Complete 073B Pass-1 + Pass-2 retention teacher replay distillation!
                rep_docs = rng.sample(replay_pool, min(len(grp), len(replay_pool)))
                rb = r4._collate_docs(rep_docs, model.base.max_len, device)
                rw = ac5._apply_unk_gating(rb["w"], seen_mask, drop_prob=0.0)
                t_rep = rec74r5.run_complete_073b_teacher(teacher_base, rw, rb)
                s_rep = model.forward_recovery(
                    rw, rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"],
                    init_rel_override=t_rep["f_rel"].detach(),
                    max_steps=recovery_steps,
                    use_hrl_006=True, use_typed_binding_005r7=True, use_soft_feedback=True, use_verifiers=True,
                )
                loss = loss + 0.5 * ac1._distill_loss(s_rep, t_rep, rb)

                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()
                stage_updates += 1
                total_updates += 1

            sched.step()

            # Independent per-stage evaluation: clean + synthetic + real grounder + unseen-entity transfer!
            st_ev = eval74r5.evaluate_stage_complete_074r5(
                model, data, s_name, seen_mask, device, split="dev", recovery_steps=recovery_steps
            )
            cln_f = st_ev["clean_preservation"].get("final", {})
            syn_f = st_ev["synthetic_corruption_recovery"].get("final", {})
            real_f = st_ev["real_grounder_error_recovery"].get("final", {})
            real_0 = st_ev["real_grounder_error_recovery"].get("initial", {})
            trf_f = st_ev["unseen_entity_transfer"].get("final", {})

            cln_reg = float(cln_f.get("correct_to_incorrect_regression_rate", 1.0))
            trf_ex = float(trf_f.get("complete_graph_exact", 0.0))

            if s_name == "R0_preserve_clean_graphs":
                c_exact = float(real_f.get("complete_graph_exact", 0.0))
                c_f1 = float(real_f.get("rel_f1", 0.0))
                init_f1 = float(real_0.get("rel_f1", 0.0))
                c_rec = float(real_f.get("incorrect_to_correct_recovery_rate", 0.0))
                cf_err = float(real_f.get("cf_error_rate", 0.0))
                gate_ok = (cln_reg <= max_regression and c_f1 >= init_f1 and cf_err <= max_cf_err)
            elif s_name == "R4_real_grounder_errors":
                c_exact = float(real_f.get("complete_graph_exact", 0.0))
                c_f1 = float(real_f.get("rel_f1", 0.0))
                c_rec = float(real_f.get("incorrect_to_correct_recovery_rate", 0.0))
                cf_err = float(real_f.get("cf_error_rate", 1.0))
                gate_ok = (c_exact >= mastery_exact and c_f1 >= mastery_f1 and cln_reg <= max_regression and cf_err <= max_cf_err)
            else:
                c_exact = float(syn_f.get("complete_graph_exact", 0.0))
                c_f1 = float(syn_f.get("rel_f1", 0.0))
                c_rec = float(syn_f.get("incorrect_to_correct_recovery_rate", 0.0))
                cf_err = float(syn_f.get("cf_error_rate", 1.0))
                gate_ok = (
                    c_exact >= mastery_exact
                    and c_f1 >= mastery_f1
                    and trf_ex >= min_transfer_exact
                    and cln_reg <= max_regression
                    and cf_err <= max_cf_err
                )

            cur_pos = {"stage_name": s_name, "stage_idx": s_idx, "epoch": ep, "total_updates": total_updates}
            latest_snap = _capture_atomic_snapshot(model, opt, sched, cur_pos, acquired_stages, st_ev)
            score = c_exact + 0.5 * trf_ex - 2.0 * cln_reg
            if score > best_score:
                best_score = score
                best_snap = latest_snap

            print(
                f"[NEXUS-074R5 {s_name} | ep {ep}/{epochs_per_stage} | upd={stage_updates}] "
                f"exact={c_exact:.4f} F1={c_f1:.4f} rec={c_rec:.4f} trf_exact={trf_ex:.4f} "
                f"clean_reg={cln_reg:.5f} cf={cf_err:.4f} gate={gate_ok}",
                flush=True,
            )
            if gate_ok:
                stage_passed = True
                if s_name not in acquired_stages:
                    acquired_stages.append(s_name)
                best_snap = _capture_atomic_snapshot(model, opt, sched, cur_pos, acquired_stages, st_ev)
                latest_snap = best_snap
                break

        assert best_snap is not None and latest_snap is not None
        # Restore exact best-eval model weights before moving to next stage
        model.load_state_dict(best_snap["state_dict"], strict=True)

        # Section G: Save SEPARATE atomic best-eval and latest-continuation checkpoints!
        best_path = run_dir / f"{s_name}_best_eval.pt"
        cont_path = run_dir / f"{s_name}_latest_continuation.pt"
        sha_best = _save_snapshot_074r5(best_path, best_snap, model, sorted(seen_set), ds_cfg, model_cfg, False, str(teacher_ckpt))
        sha_cont = _save_snapshot_074r5(cont_path, latest_snap, model, sorted(seen_set), ds_cfg, model_cfg, False, str(teacher_ckpt))
        latest_best_ckpt = best_path
        latest_cont_ckpt = cont_path
        stage_reports.append({
            "stage": s_name, "passed_gate": stage_passed,
            "best_eval_ckpt": str(best_path), "best_sha256": sha_best,
            "latest_continuation_ckpt": str(cont_path), "cont_sha256": sha_cont,
            "dev": best_snap["metrics"],
        })
        if not stage_passed:
            stopped_at = s_name
            print(
                f"[NEXUS-074R5 HOLD — DO NOT ADVANCE] `{s_name}` did not pass acquisition + transfer gate. "
                f"Resume cleanly from `{cont_path}`.",
                flush=True,
            )
            break

    # Pre-consolidation & post-consolidation verification ONLY if ALL stages in the full curriculum are acquired
    all_acquired = all(st in acquired_stages for st in cur74r5.RECOVERY_STAGES_074R5)
    consolidated_ckpt_path: Path | None = None
    post_consolidation_status = "SKIPPED_NOT_ALL_STAGES_ACQUIRED"
    post_eval_summary: dict[str, Any] = {}

    if stopped_at is None and all_acquired:
        pre_r1 = eval74r5.evaluate_stage_complete_074r5(model, data, "R1C_competing_entities", seen_mask, device, split="exam", recovery_steps=recovery_steps)
        pre_r5 = eval74r5.evaluate_stage_complete_074r5(model, data, "R5_unseen_structure_transfer", seen_mask, device, split="exam", recovery_steps=recovery_steps)
        pre_ex = float(pre_r1["synthetic_corruption_recovery"].get("final", {}).get("complete_graph_exact", 0.0))
        pre_trf = float(pre_r5["unseen_entity_transfer"].get("final", {}).get("complete_graph_exact", 0.0))
        pre_reg = float(pre_r1["clean_preservation"].get("final", {}).get("correct_to_incorrect_regression_rate", 1.0))

        if pre_ex >= mastery_exact and pre_trf >= min_transfer_exact and pre_reg <= max_regression:
            pre_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
            model.consolidate()
            post_r1 = eval74r5.evaluate_stage_complete_074r5(model, data, "R1C_competing_entities", seen_mask, device, split="exam", recovery_steps=recovery_steps)
            post_r5 = eval74r5.evaluate_stage_complete_074r5(model, data, "R5_unseen_structure_transfer", seen_mask, device, split="exam", recovery_steps=recovery_steps)
            post_ex = float(post_r1["synthetic_corruption_recovery"].get("final", {}).get("complete_graph_exact", 0.0))
            post_trf = float(post_r5["unseen_entity_transfer"].get("final", {}).get("complete_graph_exact", 0.0))
            post_reg = float(post_r1["clean_preservation"].get("final", {}).get("correct_to_incorrect_regression_rate", 1.0))
            post_eval_summary = {
                "pre_exact": pre_ex, "post_exact": post_ex, "exact_drop": round(pre_ex - post_ex, 4),
                "pre_trf": pre_trf, "post_trf": post_trf, "trf_drop": round(pre_trf - post_trf, 4),
                "post_clean_reg": post_reg,
            }
            if (pre_ex - post_ex) <= max_consolidation_drop and (pre_trf - post_trf) <= max_consolidation_drop and post_reg <= max_regression:
                consolidated_ckpt_path = run_dir / "selected_074r5_1bit.pt"
                snap_1b = _capture_atomic_snapshot(
                    model, opt, sched, {"stage_name": "CONSOLIDATED_1BIT", "stage_idx": len(stages), "epoch": 0, "total_updates": total_updates},
                    acquired_stages, post_eval_summary,
                )
                _save_snapshot_074r5(consolidated_ckpt_path, snap_1b, model, sorted(seen_set), ds_cfg, model_cfg, True, str(teacher_ckpt))
                post_consolidation_status = "PROMOTED_1BIT_VERIFIED"
            else:
                model.load_state_dict(pre_state, strict=False)
                post_consolidation_status = "REJECTED_1BIT_REGRESSION_KEPT_UNCONSOLIDATED"

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
    summary = {
        "version": "NEXUS-074R5-RECOVERY-TRAINER",
        "resume_from": str(resume_from),
        "teacher_ckpt": str(teacher_ckpt),
        "stages_requested": stages,
        "acquired_stages": acquired_stages,
        "stopped_at": stopped_at,
        "latest_best_eval_ckpt": str(latest_best_ckpt) if latest_best_ckpt else None,
        "latest_continuation_ckpt": str(latest_cont_ckpt) if latest_cont_ckpt else None,
        "post_consolidation_status": post_consolidation_status,
        "post_consolidation": post_eval_summary,
        "consolidated_1bit_ckpt": str(consolidated_ckpt_path) if consolidated_ckpt_path else None,
        "total_updates": total_updates,
        "param_group_lrs": [float(g["lr"]) for g in opt.param_groups],
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    (run_dir / "summary_074r5.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (run_dir / "stage_reports_074r5.json").write_text(json.dumps(stage_reports, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-074R5 Native Cognitive Recovery Trainer")
    ap.add_argument("--resume-from", type=Path, required=True, help="Explicit checkpoint path (073B, 073BR3, or 074R5)")
    ap.add_argument("--teacher-ckpt", type=Path, default=DEFAULT_TEACHER_CKPT, help="Complete original 073B retention teacher (fails explicitly if missing)")
    ap.add_argument("--stages", type=str, default="R0,R1", help="Stages: R0, R1, R1A..R1E, R2..R5, or all")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--epochs-per-stage", type=int, default=12)
    ap.add_argument("--max-updates", type=int, default=1200)
    ap.add_argument("--recovery-steps", type=int, default=3)
    ap.add_argument("--mastery-exact", type=float, default=0.80)
    ap.add_argument("--mastery-f1", type=float, default=0.94)
    ap.add_argument("--min-transfer-exact", type=float, default=0.70)
    ap.add_argument("--max-regression", type=float, default=0.02)
    ap.add_argument("--max-cf-err", type=float, default=0.03)
    ap.add_argument("--max-consolidation-drop", type=float, default=0.02)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--shared-lr", type=float, default=1.5e-4)
    ap.add_argument("--plastic-lr", type=float, default=7.0e-4)
    ap.add_argument("--adapter-lr", type=float, default=1.2e-3)
    ap.add_argument("--seed", type=int, default=74501)
    args = ap.parse_args()

    selected = cur74r5.parse_r5_stages(args.stages)
    rep = run_nexus074r5_training(
        resume_from=args.resume_from,
        teacher_ckpt=args.teacher_ckpt,
        stages=selected,
        device_str=args.device,
        epochs_per_stage=args.epochs_per_stage,
        max_updates=args.max_updates,
        recovery_steps=args.recovery_steps,
        mastery_exact=args.mastery_exact,
        mastery_f1=args.mastery_f1,
        min_transfer_exact=args.min_transfer_exact,
        max_regression=args.max_regression,
        max_cf_err=args.max_cf_err,
        max_consolidation_drop=args.max_consolidation_drop,
        batch_size=args.batch_size,
        shared_lr=args.shared_lr,
        plastic_lr=args.plastic_lr,
        adapter_lr=args.adapter_lr,
        seed=args.seed,
    )
    return 0 if rep.get("latest_best_eval_ckpt") else 1


if __name__ == "__main__":
    raise SystemExit(main())
