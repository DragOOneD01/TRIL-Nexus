"""NEXUS-074R1: Local Evaluation, Per-Stage Audit & Ablation Suite (Section 5).

Independently measures:
  - Initial grounder performance (`step_0`), each recovery step (`step_1..K`), and final complete-graph accuracy.
  - Incorrect-to-correct recovery rate and correct-to-incorrect regression rate.
  - Clean inputs vs Corrupted inputs separately.
  - Every stage R0..R6 individually (`per_stage`), including R0 preservation and R6 transfer to unseen structures.
  - Mandatory component ablations:
      1. `full_hrl_controller`     (Full diagram: Contextual -> Typed Binding -> HRL -> {Memory, SoftFB, Verifier} -> Revised -> loop)
      2. `disabled_hrl_controller` (Genuine HRL cognitive control disabled — uniform fixed weights, no learned selection/halt)
      3. `no_typed_binding`        (Typed Semantic Binding contribution ablated)
      4. `no_soft_feedback`        (Soft Feedback contribution ablated)
      5. `no_memory`               (Associative Memory contribution ablated)
      6. `no_verifier`             (Semantic Graph Verifier contribution ablated)
      7. `unchanged_initial`       (No recovery — raw initial grounder output)
  - Prior competence retention (`--check-retention`: 6-probe 073A + R0 preservation) and external JSON eval.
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
import nexus074r1_curriculum as cur74r1
import nexus074r1_recovery_model as rec74r1

ROOT = Path(__file__).resolve().parent
DEFAULT_EVAL_OUT = ROOT / "runs" / "NEXUS-074R1-RECOVERY" / "eval_report_074r1.json"


@torch.no_grad()
def evaluate_recovery_arm_074r1(
    model: rec74r1.NativeHRLGraphRecovery074R1,
    docs: list[dict[str, Any]],
    seen_mask: torch.Tensor,
    device: torch.device,
    *,
    stage_name: str | None = None,
    recovery_steps: int = 3,
    use_hrl_controller: bool = True,
    use_typed_binding: bool = True,
    use_memory: bool = True,
    use_soft_feedback: bool = True,
    use_verifier: bool = True,
    inject_synthetic_corruption: bool = True,
    batch_size: int = 32,
    seed: int = 74199,
) -> dict[str, Any]:
    """Evaluate one arm across clean & corrupted subsets + per-step trajectory & HRL weights."""
    model.eval()
    rng = random.Random(seed)

    clean_docs = [d for d in docs if d.get("corruption_level", 0) == 0]
    corrupt_docs = [d for d in docs if d.get("corruption_level", 0) > 0]

    def _run_subset(sub_docs: list[dict[str, Any]], do_corrupt: bool) -> dict[str, Any]:
        if not sub_docs:
            return {"docs": 0}
        step_preds_all: dict[int, list[torch.Tensor]] = {}
        gold_all: list[torch.Tensor] = []
        init_all: list[torch.Tensor] = []
        steps_list: list[int] = []
        hrl_agg: dict[int, dict[str, list[float]]] = {}
        max_T = min(model.base.max_len, max(len(d["toks"]) for d in sub_docs))

        for i in range(0, len(sub_docs), batch_size):
            chunk = sub_docs[i:i + batch_size]
            b = r4._collate_docs(chunk, model.base.max_len, device)
            w_in = ac5._apply_unk_gating(b["w"], seen_mask, drop_prob=0.0)
            _, T = w_in.shape

            init_override = None
            if do_corrupt and inject_synthetic_corruption:
                cor_mat = b["y_rel"].clone()
                for bi, ex in enumerate(chunk):
                    st_n = stage_name or ex.get("stage_name", "R4_interacting_compositional")
                    if st_n == "R5_autonomous_real_errors":
                        continue  # R5 evaluates autonomous recovery of REAL grounder errors!
                    n = min(T, len(ex["toks"]))
                    cm, _ = cur74r1.apply_stage_corruption(b["y_rel"][bi, :n, :n], ex, st_n, rng)
                    cor_mat[bi, :n, :n] = cm
                # Only override if any non-R5 corruption was applied
                if any((stage_name or ex.get("stage_name", "")) != "R5_autonomous_real_errors" for ex in chunk):
                    init_override = rec74r1.matrix_to_soft_logits(cor_mat)

            out = model.forward_recovery(
                w_in, b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"],
                init_rel_override=init_override,
                max_steps=recovery_steps,
                use_hrl_controller=use_hrl_controller,
                use_typed_binding=use_typed_binding,
                use_memory=use_memory,
                use_soft_feedback=use_soft_feedback,
                use_verifier=use_verifier,
            )
            steps_list.append(int(out["steps_executed"]))
            for tr in out["hrl_trace"]:
                st_k = int(tr["step"])
                bucket = hrl_agg.setdefault(st_k, {"w_mem": [], "w_sf": [], "w_ver": [], "cont": [], "cons": []})
                bucket["w_mem"].append(float(tr["w_memory"]))
                bucket["w_sf"].append(float(tr["w_soft_feedback"]))
                bucket["w_ver"].append(float(tr["w_verifier"]))
                bucket["cont"].append(float(tr["continue_prob"]))
                bucket["cons"].append(float(tr["verifier_consistency"]))

            def _pad_mat(m: torch.Tensor) -> torch.Tensor:
                if m.size(1) == max_T:
                    return m
                out_m = torch.full((m.size(0), max_T, max_T), -100, dtype=m.dtype, device=m.device)
                out_m[:, :m.size(1), :m.size(2)] = m
                return out_m

            gold_all.append(_pad_mat(b["y_rel"]))
            init_all.append(_pad_mat(out["step_rels"][0].argmax(-1)))
            for s_idx, sr in enumerate(out["step_rels"]):
                step_preds_all.setdefault(s_idx, []).append(_pad_mat(sr.argmax(-1)))

        gold_cat = torch.cat(gold_all, dim=0)
        init_cat = torch.cat(init_all, dim=0)
        per_step: dict[str, Any] = {}
        final_key = max(step_preds_all.keys())
        for s_idx in sorted(step_preds_all.keys()):
            pred_cat = torch.cat(step_preds_all[s_idx], dim=0)
            per_step[f"step_{s_idx}"] = eval74._compute_graph_metrics(pred_cat, gold_cat, init_cat, sub_docs, max_T)

        hrl_summary = {
            f"step_{k}": {
                "w_memory": round(sum(v["w_mem"]) / max(1, len(v["w_mem"])), 4),
                "w_soft_feedback": round(sum(v["w_sf"]) / max(1, len(v["w_sf"])), 4),
                "w_verifier": round(sum(v["w_ver"]) / max(1, len(v["w_ver"])), 4),
                "continue_prob": round(sum(v["cont"]) / max(1, len(v["cont"])), 4),
                "verifier_consistency": round(sum(v["cons"]) / max(1, len(v["cons"])), 4),
            }
            for k, v in sorted(hrl_agg.items())
        }
        return {
            "docs": len(sub_docs),
            "avg_recovery_steps": round(sum(steps_list) / max(1, len(steps_list)), 3),
            "initial": per_step["step_0"],
            "per_step": per_step,
            "final": per_step[f"step_{final_key}"],
            "hrl_controller_trace": hrl_summary,
        }

    return {
        "clean_inputs": _run_subset(clean_docs, do_corrupt=False),
        "corrupted_inputs": _run_subset(corrupt_docs, do_corrupt=True),
    }


def evaluate_external_json_074r1(
    ckpt_path: Path,
    external_json: Path,
    device_str: str = "cuda",
    recovery_steps: int = 3,
) -> dict[str, Any]:
    raw = json.loads(external_json.read_text(encoding="utf-8"))
    items = raw["problems"] if isinstance(raw, dict) and "problems" in raw else raw
    if not isinstance(items, list):
        raise ValueError("External JSON must be a list of problem objects or `{\"problems\": [...]}`.")
    eng = eng73a.NativeCognitiveEngine073A(device=device_str, allow_online=False)
    eng.grounder = rec74r1.NeuralGraphRecoveryInterface074R1(
        ckpt_path=ckpt_path, device=device_str, recovery_steps=recovery_steps
    )
    results = []
    for idx, item in enumerate(items):
        pid = item.get("id", f"ext_{idx+1}") if isinstance(item, dict) else f"ext_{idx+1}"
        prompt = item.get("prompt", item.get("text", "")) if isinstance(item, dict) else str(item)
        res = eng.handle_turn(prompt, allow_web=False)
        results.append({
            "id": pid,
            "route": res.get("route", ""),
            "recovery_trace": eng.grounder.last_recovery_trace,
            "answer": res.get("answer", ""),
            "elapsed_seconds": res.get("elapsed_seconds", 0.0),
        })
    return {"source": str(external_json), "count": len(results), "results": results}


def run_local_evaluation_074r1(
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

    model, seen_set, _, _ = rec74r1.load_recovery_074r1_from_checkpoint(ckpt_path, device, grow_if_consolidated=False)
    seen_mask = ac5._build_seen_mask(seen_set, device)

    data = cur74r1.build_recovery_dataset_074r1(seed=seed, n_train=40, n_dev=80, n_exam=80, n_transfer=80)

    # 1. Per-stage independent evaluation (R0..R6)
    per_stage: dict[str, Any] = {}
    eval_docs: list[dict[str, Any]] = []
    for st_name in cur74r1.RECOVERY_STAGES_074R1:
        st_split = "transfer" if (st_name == "R6_unseen_structure_generalization" and split == "exam") else split
        st_docs = data[st_name][st_split]
        per_stage[st_name] = evaluate_recovery_arm_074r1(
            model, st_docs, seen_mask, device, stage_name=st_name, recovery_steps=recovery_steps,
            use_hrl_controller=True, use_typed_binding=True, use_memory=True, use_soft_feedback=True, use_verifier=True,
        )
        eval_docs.extend(st_docs)

    # 2. Full ablation matrix (HRL, Typed Binding, Soft Feedback, Memory, Verifier, Unchanged)
    arms = {
        "full_hrl_controller": evaluate_recovery_arm_074r1(
            model, eval_docs, seen_mask, device, recovery_steps=recovery_steps,
            use_hrl_controller=True, use_typed_binding=True, use_memory=True, use_soft_feedback=True, use_verifier=True,
        ),
        "disabled_hrl_controller": evaluate_recovery_arm_074r1(
            model, eval_docs, seen_mask, device, recovery_steps=recovery_steps,
            use_hrl_controller=False, use_typed_binding=True, use_memory=True, use_soft_feedback=True, use_verifier=True,
        ),
        "no_typed_binding": evaluate_recovery_arm_074r1(
            model, eval_docs, seen_mask, device, recovery_steps=recovery_steps,
            use_hrl_controller=True, use_typed_binding=False, use_memory=True, use_soft_feedback=True, use_verifier=True,
        ),
        "no_soft_feedback": evaluate_recovery_arm_074r1(
            model, eval_docs, seen_mask, device, recovery_steps=recovery_steps,
            use_hrl_controller=True, use_typed_binding=True, use_memory=True, use_soft_feedback=False, use_verifier=True,
        ),
        "no_memory": evaluate_recovery_arm_074r1(
            model, eval_docs, seen_mask, device, recovery_steps=recovery_steps,
            use_hrl_controller=True, use_typed_binding=True, use_memory=False, use_soft_feedback=True, use_verifier=True,
        ),
        "no_verifier": evaluate_recovery_arm_074r1(
            model, eval_docs, seen_mask, device, recovery_steps=recovery_steps,
            use_hrl_controller=True, use_typed_binding=True, use_memory=True, use_soft_feedback=True, use_verifier=False,
        ),
        "unchanged_initial": evaluate_recovery_arm_074r1(
            model, eval_docs, seen_mask, device, recovery_steps=0,
            use_hrl_controller=False, use_typed_binding=True, use_memory=False, use_soft_feedback=False, use_verifier=False,
        ),
    }

    # Explicit causal contribution deltas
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

    ext_res = evaluate_external_json_074r1(ckpt_path, external_json, device_str, recovery_steps) if external_json else None
    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0

    report = {
        "version": "NEXUS-074R1-EVAL",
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
    ap = argparse.ArgumentParser(description="NEXUS-074R1 Local HRL Semantic Graph Recovery Evaluation")
    ap.add_argument("--ckpt", type=Path, required=True, help="Checkpoint to evaluate (074R1, 073B, or 073BR3)")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--recovery-steps", type=int, default=3)
    ap.add_argument("--split", type=str, default="exam", choices=("dev", "exam", "transfer"))
    ap.add_argument("--check-retention", action="store_true", help="Also run 6-probe + R0 retention check")
    ap.add_argument("--external-json", type=Path, default=None, help="Optional external JSON prompts for blind eval")
    ap.add_argument("--out", type=Path, default=DEFAULT_EVAL_OUT)
    ap.add_argument("--seed", type=int, default=74101)
    args = ap.parse_args()
    run_local_evaluation_074r1(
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
