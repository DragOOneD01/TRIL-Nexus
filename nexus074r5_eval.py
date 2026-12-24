"""NEXUS-074R5: Independent Stage, Transfer, Real-vs-Synthetic & Matched-Compute Evaluation (Sections D, H).

Key guarantees:
  - Reports R1 (R1A..R1E) metrics independently of untrained later stages (`--stages R1` etc.).
  - Separates:
      1. Clean graph preservation (`clean_inputs`)
      2. Synthetic calibrated corruption recovery (`synthetic_corrupted`)
      3. Actual grounder error recovery (`real_grounder_errors` — zero synthetic injection!)
      4. Unseen-entity transfer (`unseen_entity_transfer` on strictly disjoint `transfer` vocab)
  - Compares `full_hrl_006_controller` against `matched_compute_uniform_control` (same steps,
    no 006 cognitive selection), `no_typed_binding_005r7`, `no_soft_feedback`,
    `no_verifiers_008_012r6`, and `unchanged_initial`.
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
import nexus071r4r5_academy_english as ac5
import nexus072_benchmark_compare as bench72
import nexus073a_engine as eng73a
import nexus074_eval as eval74
import nexus074r2_eval as eval74r2
import nexus074r5_curriculum as cur74r5
import nexus074r5_recovery_model as rec74r5

ROOT = Path(__file__).resolve().parent
DEFAULT_EVAL_OUT = ROOT / "runs" / "NEXUS-074R5-RECOVERY" / "eval_report_074r5.json"


@torch.no_grad()
def evaluate_arm_074r5(
    model: rec74r5.NativeCognitiveRecovery074R5,
    docs: list[dict[str, Any]],
    seen_mask: torch.Tensor,
    device: torch.device,
    *,
    stage_name: str | None = None,
    mode: str = "synthetic",  # "clean" | "synthetic" | "real_grounder"
    recovery_steps: int = 3,
    use_hrl_006: bool = True,
    use_typed_binding_005r7: bool = True,
    use_soft_feedback: bool = True,
    use_verifiers: bool = True,
    matched_compute_no_early_halt: bool = False,
    batch_size: int = 32,
    seed: int = 74599,
) -> dict[str, Any]:
    """Evaluate one mode (`clean`, `synthetic`, or `real_grounder`) with per-step metrics & 006 HRL trace."""
    model.eval()
    if not docs:
        return {"docs": 0}
    rng = random.Random(seed)
    step_preds_all: dict[int, list[torch.Tensor]] = {}
    gold_all: list[torch.Tensor] = []
    init_all: list[torch.Tensor] = []
    steps_list: list[int] = []
    hrl_agg: dict[int, dict[str, list[float]]] = {}
    max_T = min(model.base.max_len, max(len(d["toks"]) for d in docs))

    for i in range(0, len(docs), batch_size):
        chunk = docs[i:i + batch_size]
        b = r4._collate_docs(chunk, model.base.max_len, device)
        w_in = ac5._apply_unk_gating(b["w"], seen_mask, drop_prob=0.0)
        _, T = w_in.shape

        # Always compute complete original Pass-1 + Pass-2 natural grounder logits
        base_full = model.base(w_in, b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"])
        nat_rel = base_full["f_rel"].detach()

        if mode == "real_grounder":
            init_override = nat_rel
        elif mode == "clean":
            init_override, _ = cur74r5.calibrated_corruption_logits(b["y_rel"], b["y_rel"], nat_rel, mode="clean")
        else:
            cor_mat = b["y_rel"].clone()
            cor_modes: list[str] = []
            for bi, ex in enumerate(chunk):
                st_n = stage_name or ex.get("stage_name", "R1C_competing_entities")
                n = min(T, len(ex["toks"]))
                cm, _, cmode = cur74r5.apply_stage_corruption_074r5(b["y_rel"][bi, :n, :n], ex, st_n, rng)
                cor_mat[bi, :n, :n] = cm
                cor_modes.append(cmode)
            use_mode = "uncertain" if cor_modes.count("uncertain") > len(cor_modes) // 2 else "confident_wrong"
            init_override, _ = cur74r5.calibrated_corruption_logits(b["y_rel"], cor_mat, nat_rel, mode=use_mode)

        out = model.forward_recovery(
            w_in, b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"],
            init_rel_override=init_override,
            max_steps=recovery_steps,
            use_hrl_006=use_hrl_006,
            use_typed_binding_005r7=use_typed_binding_005r7,
            use_soft_feedback=use_soft_feedback,
            use_verifiers=use_verifiers,
            matched_compute_no_early_halt=matched_compute_no_early_halt,
        )
        steps_list.append(int(out["steps_executed"]))
        for tr in out["hrl_trace"]:
            sk = int(tr["step"])
            bk = hrl_agg.setdefault(sk, {"p_rec": [], "p_ver": [], "p_acc": [], "v008": [], "v012": []})
            bk["p_rec"].append(float(tr["p_recover"]))
            bk["p_ver"].append(float(tr["p_verify_rebind"]))
            bk["p_acc"].append(float(tr["p_accept"]))
            bk["v008"].append(float(tr["ver008"]))
            bk["v012"].append(float(tr["ver012r6"]))

        def _pad(m: torch.Tensor) -> torch.Tensor:
            if m.size(1) == max_T:
                return m
            om = torch.full((m.size(0), max_T, max_T), -100, dtype=m.dtype, device=m.device)
            om[:, :m.size(1), :m.size(2)] = m
            return om

        gold_all.append(_pad(b["y_rel"]))
        init_all.append(_pad(out["step_rels"][0].argmax(-1)))
        for s_idx, sr in enumerate(out["step_rels"]):
            step_preds_all.setdefault(s_idx, []).append(_pad(sr.argmax(-1)))

    gold_cat = torch.cat(gold_all, dim=0)
    init_cat = torch.cat(init_all, dim=0)
    per_step: dict[str, Any] = {}
    final_key = max(step_preds_all.keys())
    for s_idx in sorted(step_preds_all.keys()):
        per_step[f"step_{s_idx}"] = eval74._compute_graph_metrics(
            torch.cat(step_preds_all[s_idx], dim=0), gold_cat, init_cat, docs, max_T
        )

    hrl_summary = {
        f"step_{k}": {
            "p_recover": round(sum(v["p_rec"]) / max(1, len(v["p_rec"])), 4),
            "p_verify_rebind": round(sum(v["p_ver"]) / max(1, len(v["p_ver"])), 4),
            "p_accept": round(sum(v["p_acc"]) / max(1, len(v["p_acc"])), 4),
            "ver008": round(sum(v["v008"]) / max(1, len(v["v008"])), 4),
            "ver012r6": round(sum(v["v012"]) / max(1, len(v["v012"])), 4),
        }
        for k, v in sorted(hrl_agg.items())
    }
    return {
        "mode": mode,
        "docs": len(docs),
        "avg_recovery_steps": round(sum(steps_list) / max(1, len(steps_list)), 3),
        "initial": per_step["step_0"],
        "per_step": per_step,
        "final": per_step[f"step_{final_key}"],
        "hrl_006_trace": hrl_summary,
    }


def evaluate_stage_complete_074r5(
    model: rec74r5.NativeCognitiveRecovery074R5,
    data: dict[str, dict[str, list[dict[str, Any]]]],
    stage_name: str,
    seen_mask: torch.Tensor,
    device: torch.device,
    *,
    split: str = "dev",
    recovery_steps: int = 3,
) -> dict[str, Any]:
    """Evaluate one stage independently across clean, synthetic corruption, real grounder errors, and unseen-entity transfer."""
    split_docs = data[stage_name][split]
    trf_docs = data[stage_name]["transfer"]
    clean_docs = [d for d in split_docs if d.get("corruption_level", 0) == 0]
    cor_docs = [d for d in split_docs if d.get("corruption_level", 0) > 0]
    trf_cor = [d for d in trf_docs if d.get("corruption_level", 0) > 0] or trf_docs

    return {
        "stage": stage_name,
        "split": split,
        "clean_preservation": evaluate_arm_074r5(
            model, clean_docs, seen_mask, device, stage_name=stage_name, mode="clean", recovery_steps=recovery_steps
        ),
        "synthetic_corruption_recovery": evaluate_arm_074r5(
            model, cor_docs, seen_mask, device, stage_name=stage_name, mode="synthetic", recovery_steps=recovery_steps
        ),
        "real_grounder_error_recovery": evaluate_arm_074r5(
            model, split_docs, seen_mask, device, stage_name=stage_name, mode="real_grounder", recovery_steps=recovery_steps
        ),
        "unseen_entity_transfer": evaluate_arm_074r5(
            model, trf_cor, seen_mask, device, stage_name=stage_name,
            mode="clean" if stage_name == "R0_preserve_clean_graphs" else "synthetic",
            recovery_steps=recovery_steps,
        ),
    }


def run_local_evaluation_074r5(
    ckpt_path: Path,
    stages: list[str],
    device_str: str = "cuda",
    recovery_steps: int = 3,
    split: str = "exam",
    check_retention: bool = False,
    external_json: Path | None = None,
    out_path: Path = DEFAULT_EVAL_OUT,
    seed: int = 74501,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    device = torch.device(device_str if (device_str == "cuda" and torch.cuda.is_available()) else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    model, seen_set, _, _ = rec74r5.load_recovery_074r5_from_checkpoint(ckpt_path, device, grow_if_consolidated=False)
    seen_mask = eval74r2.build_seen_mask(seen_set, device)
    data = cur74r5.build_recovery_dataset_074r5(seed=seed, n_train=40, n_dev=80, n_exam=80, n_transfer=80)

    # 1. Per-stage independent evaluation ONLY on requested stages (so R1 is never diluted by untrained later stages!)
    per_stage: dict[str, Any] = {}
    pool_cor: list[dict[str, Any]] = []
    for st_name in stages:
        per_stage[st_name] = evaluate_stage_complete_074r5(
            model, data, st_name, seen_mask, device, split=split, recovery_steps=recovery_steps
        )
        pool_cor.extend([d for d in data[st_name][split] if d.get("corruption_level", 0) > 0] or data[st_name][split])

    # 2. Ablations including matched-compute control (Section D)
    arms = {
        "full_hrl_006_controller": evaluate_arm_074r5(
            model, pool_cor, seen_mask, device, mode="synthetic", recovery_steps=recovery_steps,
            use_hrl_006=True, use_typed_binding_005r7=True, use_soft_feedback=True, use_verifiers=True,
            matched_compute_no_early_halt=True,
        ),
        "matched_compute_uniform_control": evaluate_arm_074r5(
            model, pool_cor, seen_mask, device, mode="synthetic", recovery_steps=recovery_steps,
            use_hrl_006=False, use_typed_binding_005r7=True, use_soft_feedback=True, use_verifiers=True,
            matched_compute_no_early_halt=True,
        ),
        "no_typed_binding_005r7": evaluate_arm_074r5(
            model, pool_cor, seen_mask, device, mode="synthetic", recovery_steps=recovery_steps,
            use_hrl_006=True, use_typed_binding_005r7=False, use_soft_feedback=True, use_verifiers=True,
            matched_compute_no_early_halt=True,
        ),
        "no_soft_feedback": evaluate_arm_074r5(
            model, pool_cor, seen_mask, device, mode="synthetic", recovery_steps=recovery_steps,
            use_hrl_006=True, use_typed_binding_005r7=True, use_soft_feedback=False, use_verifiers=True,
        ),
        "no_verifiers_008_012r6": evaluate_arm_074r5(
            model, pool_cor, seen_mask, device, mode="synthetic", recovery_steps=recovery_steps,
            use_hrl_006=True, use_typed_binding_005r7=True, use_soft_feedback=True, use_verifiers=False,
            matched_compute_no_early_halt=True,
        ),
        "unchanged_initial": evaluate_arm_074r5(
            model, pool_cor, seen_mask, device, mode="synthetic", recovery_steps=0,
            use_hrl_006=False, use_typed_binding_005r7=True, use_soft_feedback=False, use_verifiers=False,
        ),
    }

    full_ex = float(arms["full_hrl_006_controller"].get("final", {}).get("complete_graph_exact", 0.0))
    contributions = {
        "hrl_006_vs_matched_compute_exact_delta": round(
            full_ex - float(arms["matched_compute_uniform_control"].get("final", {}).get("complete_graph_exact", 0.0)), 4
        ),
        "typed_binding_005r7_exact_delta": round(
            full_ex - float(arms["no_typed_binding_005r7"].get("final", {}).get("complete_graph_exact", 0.0)), 4
        ),
        "soft_feedback_exact_delta": round(
            full_ex - float(arms["no_soft_feedback"].get("final", {}).get("complete_graph_exact", 0.0)), 4
        ),
        "verifiers_008_012r6_exact_delta": round(
            full_ex - float(arms["no_verifiers_008_012r6"].get("final", {}).get("complete_graph_exact", 0.0)), 4
        ),
    }

    retention_res = None
    if check_retention:
        eng = eng73a.NativeCognitiveEngine073A(device=device_str, allow_online=False)
        eng.grounder = rec74r5.NeuralCognitiveRecoveryInterface074R5(
            ckpt_path=ckpt_path, device=device_str, recovery_steps=recovery_steps
        )
        passed = 0
        probe_out = {}
        for pid, prompt, exp in bench72.PROBES:
            r = eng.handle_turn(prompt, allow_web=False)
            ok = bench72._check_hit(str(r.get("answer", "")), exp, pid)
            passed += int(ok)
            probe_out[pid] = {"pass": ok, "route": r.get("route", "")}
        retention_res = {"score": f"{passed}/{len(bench72.PROBES)}", "probes": probe_out}

    ext_res = None
    if external_json is not None:
        raw = json.loads(external_json.read_text(encoding="utf-8"))
        items = raw["problems"] if isinstance(raw, dict) and "problems" in raw else raw
        eng = eng73a.NativeCognitiveEngine073A(device=device_str, allow_online=False)
        eng.grounder = rec74r5.NeuralCognitiveRecoveryInterface074R5(
            ckpt_path=ckpt_path, device=device_str, recovery_steps=recovery_steps
        )
        ext_res = [
            {
                "id": it.get("id", f"ext_{idx+1}") if isinstance(it, dict) else f"ext_{idx+1}",
                "route": (res := eng.handle_turn(it.get("prompt", it.get("text", "")) if isinstance(it, dict) else str(it), allow_web=False)).get("route", ""),
                "recovery_trace": eng.grounder.last_recovery_trace,
                "answer": res.get("answer", ""),
            }
            for idx, it in enumerate(items)
        ]

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
    report = {
        "version": "NEXUS-074R5-EVAL",
        "checkpoint": str(ckpt_path),
        "stages_evaluated": stages,
        "split": split,
        "recovery_steps_budget": recovery_steps,
        "topology": model.topology(),
        "component_contributions": contributions,
        "per_stage": per_stage,
        "arms": arms,
        "prior_competence_retention": retention_res,
        "external_evaluation": ext_res,
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "version": report["version"],
        "checkpoint": report["checkpoint"],
        "stages_evaluated": stages,
        "component_contributions": contributions,
        "prior_competence_retention": retention_res,
        "peak_vram_mb": peak_vram_mb,
        "report_path": str(out_path),
    }, indent=2, ensure_ascii=False))
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-074R5 Independent Stage & Matched-Compute Evaluation")
    ap.add_argument("--ckpt", type=Path, required=True, help="Explicit checkpoint path to evaluate")
    ap.add_argument("--stages", type=str, default="R1", help="Stages to evaluate independently: R0, R1, R1A..R1E, R2..R5, all")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--recovery-steps", type=int, default=3)
    ap.add_argument("--split", type=str, default="exam", choices=("dev", "exam", "transfer"))
    ap.add_argument("--check-retention", action="store_true")
    ap.add_argument("--external-json", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=DEFAULT_EVAL_OUT)
    ap.add_argument("--seed", type=int, default=74501)
    args = ap.parse_args()
    run_local_evaluation_074r5(
        ckpt_path=args.ckpt,
        stages=cur74r5.parse_r5_stages(args.stages),
        device_str=args.device,
        recovery_steps=args.recovery_steps,
        split=args.split,
        check_retention=args.check_retention,
        external_json=args.external_json,
        out_path=args.out,
        seed=args.seed,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
