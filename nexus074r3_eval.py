"""NEXUS-074R3: Local Evaluation, Per-Stage Audit & Ablation Suite (uses fixed R6 schema)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import time
from typing import Any

import torch

import nexus071r4r3_growth_grounder as g3
import nexus072_benchmark_compare as bench72
import nexus073a_engine as eng73a
import nexus074r1_eval as eval74r1
import nexus074r1_recovery_model as rec74r1
import nexus074r2_eval as eval74r2
import nexus074r3_curriculum as cur74r3

ROOT = Path(__file__).resolve().parent
DEFAULT_EVAL_OUT = ROOT / "runs" / "NEXUS-074R3-RECOVERY" / "eval_report_074r3.json"


def load_recovery_074r3_from_checkpoint(
    ckpt_path: Path,
    device: torch.device,
    grow_if_consolidated: bool = True,
) -> tuple[rec74r1.NativeHRLGraphRecovery074R1, set[int], dict[str, Any], bool]:
    """Load 073B, 073BR2/R3, 074R2, or 074R3 checkpoint cleanly (infers exact layers1/layers2 from state_dict)."""
    if not ckpt_path.exists():
        raise FileNotFoundError(f"Checkpoint not found: `{ckpt_path}`")
    ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    topo = ckpt["topology"]
    cfg = dict(ckpt["model_cfg"])
    sd = ckpt["state_dict"]

    # Infer true layers1 / layers2 from state_dict keys so checkpoints with mismatched metadata still resume cleanly
    b1_idxs = [int(k.split("blocks1.")[1].split(".")[0]) for k in sd.keys() if "blocks1." in k]
    b2_idxs = [int(k.split("blocks2.")[1].split(".")[0]) for k in sd.keys() if "blocks2." in k]
    if b1_idxs:
        cfg["layers1"] = max(b1_idxs) + 1
    if b2_idxs:
        cfg["layers2"] = max(b2_idxs) + 1

    base = g3.NativeGrowthRelationalGrounderR3(
        width=int(cfg["width"]), heads=int(cfg["heads"]),
        layers1=int(cfg["layers1"]), layers2=int(cfg["layers2"]),
        ff_mult=int(cfg["ff_mult"]), rank=int(cfg["rank"]),
        frozen=int(topo["frozen_branches"]), active=bool(topo["active_plastic"]),
    ).to(device)
    model = rec74r1.NativeHRLGraphRecovery074R1(base).to(device)

    is_074r = any(k.startswith("hrl_controller.") for k in sd.keys())
    if is_074r:
        model.load_state_dict(sd, strict=True)
    else:
        base_sd = {k[5:] if k.startswith("base.") else k: v for k, v in sd.items()
                   if k.startswith("base.") or not any(k.startswith(p) for p in ("in_rel_proj.", "conflict_proj.", "step_gate"))}
        model.base.load_state_dict(base_sd, strict=True)

    was_consolidated = not bool(topo["active_plastic"])
    if grow_if_consolidated and was_consolidated:
        model.grow(init_gate=0.05)
        model.to(device)

    seen_set = set(int(x) for x in ckpt.get("seen_word_ids", []))
    return model, seen_set, ckpt, is_074r


def run_local_evaluation_074r3(
    ckpt_path: Path,
    device_str: str = "cuda",
    recovery_steps: int = 3,
    split: str = "exam",
    check_retention: bool = False,
    external_json: Path | None = None,
    out_path: Path = DEFAULT_EVAL_OUT,
    seed: int = 74101,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    device = torch.device(device_str if (device_str == "cuda" and torch.cuda.is_available()) else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    model, seen_set, _, _ = load_recovery_074r3_from_checkpoint(ckpt_path, device, grow_if_consolidated=False)
    seen_mask = eval74r2.build_seen_mask(seen_set, device)

    data = cur74r3.build_recovery_dataset_074r3(seed=seed, n_train=40, n_dev=80, n_exam=80, n_transfer=80)

    per_stage: dict[str, Any] = {}
    eval_docs: list[dict[str, Any]] = []
    for st_name in cur74r3.RECOVERY_STAGES_074R3:
        st_split = "transfer" if (st_name == "R6_unseen_structure_generalization" and split == "exam") else split
        st_docs = data[st_name][st_split]
        per_stage[st_name] = eval74r1.evaluate_recovery_arm_074r1(
            model, st_docs, seen_mask, device, stage_name=st_name, recovery_steps=recovery_steps,
            use_hrl_controller=True, use_typed_binding=True, use_memory=True, use_soft_feedback=True, use_verifier=True,
        )
        eval_docs.extend(st_docs)

    arms = {
        "full_hrl_controller": eval74r1.evaluate_recovery_arm_074r1(
            model, eval_docs, seen_mask, device, recovery_steps=recovery_steps,
            use_hrl_controller=True, use_typed_binding=True, use_memory=True, use_soft_feedback=True, use_verifier=True,
        ),
        "disabled_hrl_controller": eval74r1.evaluate_recovery_arm_074r1(
            model, eval_docs, seen_mask, device, recovery_steps=recovery_steps,
            use_hrl_controller=False, use_typed_binding=True, use_memory=True, use_soft_feedback=True, use_verifier=True,
        ),
        "no_typed_binding": eval74r1.evaluate_recovery_arm_074r1(
            model, eval_docs, seen_mask, device, recovery_steps=recovery_steps,
            use_hrl_controller=True, use_typed_binding=False, use_memory=True, use_soft_feedback=True, use_verifier=True,
        ),
        "no_soft_feedback": eval74r1.evaluate_recovery_arm_074r1(
            model, eval_docs, seen_mask, device, recovery_steps=recovery_steps,
            use_hrl_controller=True, use_typed_binding=True, use_memory=True, use_soft_feedback=False, use_verifier=True,
        ),
        "no_memory": eval74r1.evaluate_recovery_arm_074r1(
            model, eval_docs, seen_mask, device, recovery_steps=recovery_steps,
            use_hrl_controller=True, use_typed_binding=True, use_memory=False, use_soft_feedback=True, use_verifier=True,
        ),
        "no_verifier": eval74r1.evaluate_recovery_arm_074r1(
            model, eval_docs, seen_mask, device, recovery_steps=recovery_steps,
            use_hrl_controller=True, use_typed_binding=True, use_memory=True, use_soft_feedback=True, use_verifier=False,
        ),
        "unchanged_initial": eval74r1.evaluate_recovery_arm_074r1(
            model, eval_docs, seen_mask, device, recovery_steps=0,
            use_hrl_controller=False, use_typed_binding=True, use_memory=False, use_soft_feedback=False, use_verifier=False,
        ),
    }

    full_ex = float(arms["full_hrl_controller"]["corrupted_inputs"].get("final", {}).get("complete_graph_exact", 0.0))
    contributions = {
        "hrl_contribution_exact_delta": round(
            full_ex - float(arms["disabled_hrl_controller"]["corrupted_inputs"].get("final", {}).get("complete_graph_exact", 0.0)), 4
        ),
        "typed_binding_contribution_exact_delta": round(
            full_ex - float(arms["no_typed_binding"]["corrupted_inputs"].get("final", {}).get("complete_graph_exact", 0.0)), 4
        ),
        "soft_feedback_contribution_exact_delta": round(
            full_ex - float(arms["no_soft_feedback"]["corrupted_inputs"].get("final", {}).get("complete_graph_exact", 0.0)), 4
        ),
        "memory_contribution_exact_delta": round(
            full_ex - float(arms["no_memory"]["corrupted_inputs"].get("final", {}).get("complete_graph_exact", 0.0)), 4
        ),
        "verifier_contribution_exact_delta": round(
            full_ex - float(arms["no_verifier"]["corrupted_inputs"].get("final", {}).get("complete_graph_exact", 0.0)), 4
        ),
    }

    retention_res = None
    if check_retention:
        eng = eng73a.NativeCognitiveEngine073A(device=device_str, allow_online=False)
        eng.grounder = rec74r1.NeuralGraphRecoveryInterface074R1(
            ckpt_path=ckpt_path, device=device_str, recovery_steps=recovery_steps
        )
        passed = 0
        probe_out = {}
        for pid, prompt, exp in bench72.PROBES:
            r = eng.handle_turn(prompt, allow_web=False)
            ok = bench72._check_hit(str(r.get("answer", "")), exp, pid)
            passed += int(ok)
            probe_out[pid] = {"pass": ok, "route": r.get("route", "")}
        retention_res = {
            "score": f"{passed}/{len(bench72.PROBES)}",
            "r0_clean_regression": per_stage["R0_preserve_clean_graphs"]["clean_inputs"].get("final", {}).get("correct_to_incorrect_regression_rate", 1.0),
            "probes": probe_out,
        }

    ext_res = eval74r1.evaluate_external_json_074r1(ckpt_path, external_json, device_str, recovery_steps) if external_json else None
    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0

    report = {
        "version": "NEXUS-074R3-EVAL",
        "checkpoint": str(ckpt_path),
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
        "component_contributions": contributions,
        "prior_competence_retention": retention_res,
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": report["elapsed_seconds"],
        "report_path": str(out_path),
    }, indent=2, ensure_ascii=False))
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-074R3 Local HRL Semantic Graph Recovery Evaluation")
    ap.add_argument("--ckpt", type=Path, required=True, help="Checkpoint to evaluate (074R3, 074R2, 073B, or 073BR3)")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--recovery-steps", type=int, default=3)
    ap.add_argument("--split", type=str, default="exam", choices=("dev", "exam", "transfer"))
    ap.add_argument("--check-retention", action="store_true", help="Also run 6-probe + R0 retention check")
    ap.add_argument("--external-json", type=Path, default=None, help="Optional external JSON prompts for blind eval")
    ap.add_argument("--out", type=Path, default=DEFAULT_EVAL_OUT)
    ap.add_argument("--seed", type=int, default=74101)
    args = ap.parse_args()
    run_local_evaluation_074r3(
        ckpt_path=args.ckpt,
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
