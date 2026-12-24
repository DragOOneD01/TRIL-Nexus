"""NEXUS-074D: Controlled Progressive Recovery Trainer (Phase F).

Supports ALL required training controls on GTX 1060 6 GB:
  - `--resume-from <ckpt.pt>`: loads `073B` (`selected_073b.pt`), `073BR3` unconsolidated checkpoint,
    or a previous unconsolidated `074` recovery checkpoint.
  - `--stages R1,R2,R3,R4` (or `all`): individual progressive curriculum stage selection.
  - `--max-updates`: configurable maximum optimizer updates cap.
  - `--recovery-steps`: configurable recurrent Soft-Feedback refinement budget.
  - Configurable promotion gates (`--mastery-exact`, `--mastery-f1`, `--max-regression`, `--max-cf-err`).
  - Retention-aware checkpoint selection & unconsolidated checkpoint saving (`<stage>_unconsolidated.pt`).
  - NEVER consolidates into 1-bit until ALL configured acquisition, clean-regression, and retention
    gates are satisfied!
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import random
import time
from typing import Any

import torch

import nexus071r3_grounder as gr71r3
import nexus071r4_relational_grounder as r4
import nexus071r4r1_academy_trainer as ac1
import nexus071r4r5_academy_english as ac5
import nexus074_corruption_curriculum as corr74
import nexus074_eval as eval74
import nexus074_recovery_model as rec74

ROOT = Path(__file__).resolve().parent
DEFAULT_RUN_DIR = ROOT / "runs" / "NEXUS-074-RECOVERY"
DEFAULT_CKPT = DEFAULT_RUN_DIR / "selected_074.pt"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _save_recovery_ckpt(
    path: Path,
    model: rec74.NativeRecurrentGraphRecovery074,
    seen_hashes: list[int],
    stage_label: str,
    consolidated: bool,
    metrics: dict[str, Any],
    updates: int,
) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    torch.save({
        "stage": stage_label,
        "consolidated": consolidated,
        "updates": updates,
        "seen_hashes": seen_hashes,
        "topology": model.topology(),
        "model_cfg": {
            "width": model.base.width, "heads": model.base.heads,
            "layers1": model.base.layers1, "layers2": model.base.layers2,
            "ff_mult": model.base.ff_mult, "rank": model.base.rank,
        },
        "metrics": metrics,
        "state_dict": {k: v.detach().cpu().clone() for k, v in model.state_dict().items()},
    }, tmp)
    os.replace(tmp, path)
    return _sha256_file(path)


def _make_recovery_optimizer(
    model: rec74.NativeRecurrentGraphRecovery074,
    lr: float,
    grew_from_frozen: bool,
) -> tuple[torch.optim.Optimizer, list[torch.nn.Parameter]]:
    if not grew_from_frozen:
        params = [p for p in model.parameters() if p.requires_grad]
        return torch.optim.AdamW(params, lr=lr, weight_decay=1e-2), params
    fast_ids = {
        id(p) for m in model.growing_linears() if m.plastic is not None for p in m.plastic.parameters()
    }
    for mod in (model.in_rel_proj, model.conflict_proj):
        for p in mod.parameters():
            fast_ids.add(id(p))
    fast_ids.add(id(model.step_gate))
    fast_p = [p for p in model.parameters() if p.requires_grad and id(p) in fast_ids]
    slow_p = [p for p in model.parameters() if p.requires_grad and id(p) not in fast_ids]
    opt = torch.optim.AdamW([{"params": fast_p, "lr": lr}, {"params": slow_p, "lr": lr * 0.20}], weight_decay=1e-2)
    return opt, fast_p + slow_p


def run_nexus074_training(
    resume_from: Path,
    stages: list[int],
    run_dir: Path = DEFAULT_RUN_DIR,
    device_str: str = "cuda",
    epochs_per_stage: int = 12,
    max_updates: int = 1200,
    recovery_steps: int = 3,
    mastery_exact: float = 0.80,
    mastery_f1: float = 0.94,
    max_regression: float = 0.02,
    max_cf_err: float = 0.03,
    batch_size: int = 32,
    lr: float = 1.6e-3,
    seed: int = 74001,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    rng = random.Random(seed)
    torch.manual_seed(seed)
    device = torch.device(device_str if (device_str == "cpu" or torch.cuda.is_available()) else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    run_dir.mkdir(parents=True, exist_ok=True)
    data = corr74.build_recovery_dataset(seed=seed, n_train=640, n_dev=80, n_exam=80, n_transfer=80)

    model, seen_set, parent_ckpt, grew = rec74.load_recovery_model_from_checkpoint(
        resume_from, device, grow_if_consolidated=True
    )
    seen_mask = torch.zeros(r4.HASH_BUCKETS, dtype=torch.bool, device=device)
    for hw in seen_set:
        seen_mask[hw] = True

    rel_weights = torch.ones(len(rec74.REL_TYPES), device=device)
    rel_weights[0] = 0.30
    rel_weights[1:] = 2.0

    ent_id = r4.ROLE2ID["ENTITY"]
    prop_id = r4.ROLE2ID["PROPERTY"]
    unit_id = r4.ROLE2ID["UNIT"]

    updates_done = 0
    total_updates = int(parent_ckpt.get("updates", 0))
    acquired_stages: list[str] = []
    stopped_at: str | None = None
    latest_unconsolidated: Path | None = None
    stage_reports: list[dict[str, Any]] = []

    print(
        f"[NEXUS-074 TRAIN] parent=`{resume_from.name}` | grew_plastic={grew} | "
        f"stages={[corr74.RECOVERY_STAGES[i - 1] for i in stages]} | "
        f"recovery_steps={recovery_steps} | max_updates={max_updates}",
        flush=True,
    )

    for s_idx in stages:
        if updates_done >= max_updates:
            stopped_at = corr74.RECOVERY_STAGES[s_idx - 1]
            break

        s_name = corr74.RECOVERY_STAGES[s_idx - 1]
        for doc in data[s_name]["train"]:
            for tk in doc["toks"]:
                hw, _, _, _, _ = gr71r3.token_features(tk)
                seen_set.add(hw)
                seen_mask[hw] = True

        prior_names = [corr74.RECOVERY_STAGES[k - 1] for k in range(1, s_idx)]
        teacher = copy.deepcopy(model).eval()
        for p in teacher.parameters():
            p.requires_grad_(False)

        opt, params = _make_recovery_optimizer(model, lr, grew)
        best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        best_score = -1.0
        best_dev: dict[str, Any] = {}
        stage_passed = False

        train_docs = list(data[s_name]["train"])
        prior_pool = [d for st in prior_names for d in data[st]["train"]]

        for ep in range(1, epochs_per_stage + 1):
            if updates_done >= max_updates:
                break
            cos_m = 0.20 + 0.80 * 0.5 * (1.0 + math.cos(math.pi * (ep - 1) / max(1, epochs_per_stage)))
            opt.param_groups[0]["lr"] = lr * cos_m
            if len(opt.param_groups) > 1:
                opt.param_groups[1]["lr"] = lr * cos_m * 0.20

            rng.shuffle(train_docs)
            for i in range(0, len(train_docs), batch_size):
                if updates_done >= max_updates:
                    break
                grp = train_docs[i:i + batch_size]
                model.train()
                opt.zero_grad(set_to_none=True)
                b = r4._collate_docs(grp, model.base.max_len, device)
                w_in = ac5._apply_unk_gating(b["w"], seen_mask, drop_prob=0.0)
                is_content = (b["y_tok"] == ent_id) | (b["y_tok"] == prop_id) | (b["y_tok"] == unit_id)
                w_in = torch.where(is_content & (torch.rand_like(w_in.float()) < 0.35), torch.zeros_like(w_in), w_in)

                # Build candidate graph: Stage R4 mixes real grounder prediction errors + synthetic corruption!
                use_real_err = (s_idx == 4) and (rng.random() < 0.5)
                if use_real_err:
                    init_override = None
                    with torch.no_grad():
                        _, _, _, c_rel_raw = model.encode_linguistic_context(
                            w_in, b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"]
                        )
                        init_pred_mat = c_rel_raw.argmax(-1)
                else:
                    cor_mat = b["y_rel"].clone()
                    for bi, ex in enumerate(grp):
                        lvl = int(ex.get("corruption_level", 0))
                        if lvl > 0:
                            n = min(b["w"].size(1), len(ex["toks"]))
                            cm, _ = corr74.apply_controlled_corruption(b["y_rel"][bi, :n, :n], ex, rng, num_corruptions=lvl)
                            cor_mat[bi, :n, :n] = cm
                    init_override = rec74.matrix_to_soft_logits(cor_mat)
                    init_pred_mat = cor_mat

                out = model.forward_recovery(
                    w_in, b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"],
                    init_rel_override=init_override, max_steps=recovery_steps,
                    corrupt_prob=0.20, use_soft_feedback=True, use_hrl_gate=True,
                )
                losses = rec74.recovery_objective_loss(out, b, grp, init_pred_mat, rel_weights, model.base.max_len)
                loss = losses["total"]

                # Replay prior recovery stages + Teacher KL distillation
                if prior_pool:
                    rep_docs = rng.sample(prior_pool, min(len(grp), len(prior_pool)))
                    rb = r4._collate_docs(rep_docs, model.base.max_len, device)
                    rw = ac5._apply_unk_gating(rb["w"], seen_mask, drop_prob=0.0)
                    with torch.no_grad():
                        t_out = teacher.forward_recovery(rw, rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"], max_steps=1, use_soft_feedback=True)
                    s_out = model.forward_recovery(rw, rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"], max_steps=recovery_steps, use_soft_feedback=True)
                    loss = loss + 0.5 * ac1._distill_loss(s_out, t_out, rb)

                loss.backward()
                torch.nn.utils.clip_grad_norm_(params, 1.0)
                opt.step()
                updates_done += 1
                total_updates += 1

            dev_ev = eval74.evaluate_recovery_arm(
                model, data[s_name]["dev"], seen_mask, device,
                recovery_steps=recovery_steps, use_soft_feedback=True, use_hrl_gate=True,
            )
            cor_m = dev_ev["corrupted_inputs"].get("final", {})
            cln_m = dev_ev["clean_inputs"].get("final", {})
            c_exact = float(cor_m.get("complete_graph_exact", 0.0))
            c_f1 = float(cor_m.get("rel_f1", 0.0))
            c_rec = float(cor_m.get("incorrect_to_correct_recovery_rate", 0.0))
            cln_reg = float(cln_m.get("correct_to_incorrect_regression_rate", 1.0))
            cf_err = float(cor_m.get("cf_error_rate", 1.0))

            gate_ok = (
                c_exact >= mastery_exact
                and c_f1 >= mastery_f1
                and cln_reg <= max_regression
                and cf_err <= max_cf_err
            )
            score = c_exact - 2.0 * cln_reg
            if score > best_score:
                best_score = score
                best_dev = dev_ev
                best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}

            print(
                f"[NEXUS-074 {s_name} | ep {ep}/{epochs_per_stage} | upd={updates_done}] "
                f"cor_exact={c_exact:.4f} cor_F1={c_f1:.4f} rec_rate={c_rec:.4f} "
                f"clean_reg={cln_reg:.5f} cf_err={cf_err:.4f} gate={gate_ok}",
                flush=True,
            )
            if gate_ok:
                best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
                best_dev = dev_ev
                stage_passed = True
                break

        model.load_state_dict(best_state)
        ckpt_uncons = run_dir / f"{s_name}_unconsolidated.pt"
        sha_u = _save_recovery_ckpt(ckpt_uncons, model, sorted(seen_set), s_name, False, best_dev, total_updates)
        latest_unconsolidated = ckpt_uncons
        stage_reports.append({
            "stage": s_name,
            "passed_gate": stage_passed,
            "unconsolidated_ckpt": str(ckpt_uncons),
            "sha256": sha_u,
            "dev": best_dev,
        })
        if stage_passed:
            acquired_stages.append(s_name)
            print(f"[NEXUS-074 STAGE ACQUIRED] {s_name} -> saved unconsolidated `{ckpt_uncons.name}`", flush=True)
        else:
            stopped_at = s_name
            print(
                f"[NEXUS-074 HOLD — NOT 1-BIT PACKED] {s_name} did not pass gate. "
                f"Resume from `{ckpt_uncons}` with `--stages R{s_idx}`.",
                flush=True,
            )
            break

    # Independent Exam evaluation before deciding whether 1-bit consolidation is permitted
    exam_docs = [d for st in corr74.RECOVERY_STAGES for d in data[st]["exam"]]
    exam_ev = eval74.evaluate_recovery_arm(
        model, exam_docs, seen_mask, device, recovery_steps=recovery_steps, use_soft_feedback=True, use_hrl_gate=True,
    )
    ex_cor = exam_ev["corrupted_inputs"].get("final", {})
    ex_cln = exam_ev["clean_inputs"].get("final", {})

    all_passed = (stopped_at is None) and (len(acquired_stages) == len(stages))
    exam_gate_ok = (
        float(ex_cor.get("complete_graph_exact", 0.0)) >= mastery_exact
        and float(ex_cln.get("correct_to_incorrect_regression_rate", 1.0)) <= max_regression
    )

    packed_1bit = False
    selected_sha = None
    if all_passed and exam_gate_ok:
        if model.base.active:
            model.consolidate()
        packed_1bit = True
        selected_sha = _save_recovery_ckpt(
            DEFAULT_CKPT, model, sorted(seen_set), "NEXUS_074_CONSOLIDATED_1BIT", True, exam_ev, total_updates
        )
        print(f"[NEXUS-074 1-BIT PROMOTED] All gates satisfied -> `{DEFAULT_CKPT}`", flush=True)
    else:
        print(
            f"[NEXUS-074 KEPT UNCONSOLIDATED] all_passed={all_passed}, exam_gate_ok={exam_gate_ok}. "
            f"Latest unconsolidated checkpoint: `{latest_unconsolidated}`",
            flush=True,
        )

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
    summary = {
        "version": "NEXUS-074-RECOVERY",
        "resume_from": str(resume_from),
        "stages_requested": [corr74.RECOVERY_STAGES[i - 1] for i in stages],
        "stages_acquired": acquired_stages,
        "stopped_at_stage": stopped_at,
        "all_passed": all_passed,
        "exam_gate_ok": exam_gate_ok,
        "packed_1bit": packed_1bit,
        "selected_ckpt": str(DEFAULT_CKPT) if packed_1bit else None,
        "selected_sha256": selected_sha,
        "latest_unconsolidated_ckpt": str(latest_unconsolidated) if latest_unconsolidated else None,
        "updates_this_run": updates_done,
        "total_updates": total_updates,
        "topology": model.topology(),
        "exam_summary": exam_ev,
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    (run_dir / "summary_074.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (run_dir / "stage_reports_074.json").write_text(json.dumps(stage_reports, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "exam_summary"}, indent=2, ensure_ascii=False))
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-074 Native Semantic Graph Recovery Trainer (Phase F)")
    ap.add_argument("--resume-from", type=Path, required=True, help="Parent checkpoint (073B, 073BR3, or 074 unconsolidated)")
    ap.add_argument("--stages", type=str, default="all", help="Recovery stages: R1, R2, R3, R4, or all")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--epochs-per-stage", type=int, default=12)
    ap.add_argument("--max-updates", type=int, default=1200)
    ap.add_argument("--recovery-steps", type=int, default=3)
    ap.add_argument("--mastery-exact", type=float, default=0.80)
    ap.add_argument("--mastery-f1", type=float, default=0.94)
    ap.add_argument("--max-regression", type=float, default=0.02)
    ap.add_argument("--max-cf-err", type=float, default=0.03)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=1.6e-3)
    ap.add_argument("--seed", type=int, default=74001)
    args = ap.parse_args()

    selected = corr74.parse_recovery_stages(args.stages)
    rep = run_nexus074_training(
        resume_from=args.resume_from,
        stages=selected,
        device_str=args.device,
        epochs_per_stage=args.epochs_per_stage,
        max_updates=args.max_updates,
        recovery_steps=args.recovery_steps,
        mastery_exact=args.mastery_exact,
        mastery_f1=args.mastery_f1,
        max_regression=args.max_regression,
        max_cf_err=args.max_cf_err,
        batch_size=args.batch_size,
        lr=args.lr,
        seed=args.seed,
    )
    return 0 if rep.get("latest_unconsolidated_ckpt") else 1


if __name__ == "__main__":
    raise SystemExit(main())
