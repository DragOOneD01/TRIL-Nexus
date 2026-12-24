"""NEXUS-074C: Local Evaluation & Ablation Suite (Phase E).

Evaluates a NEXUS-074 recovery checkpoint (or 073B/073BR3 baseline) across:
  - Initial candidate graph (step 0), each refinement step (1..K), and final recovered graph.
  - Clean inputs vs Corrupted inputs reported SEPARATELY.
  - Mandatory ablations:
      1. `learned_recovery_hrl_softfb` (Frozen HRL stability gate + 005R6 Soft Feedback)
      2. `disabled_hrl_gate`           (Soft Feedback without HRL termination gate)
      3. `no_soft_feedback`            (Disabled recurrent Soft Feedback)
      4. `unchanged_initial`           (No recovery — raw initial candidate graph)
  - Independent external JSON evaluation inputs (`--external-json <path.json>`) without exposing
    ground truth to inference.
  - All required metrics: rel_f1, complete_graph_exact, incorrect_to_correct_recovery_rate,
    correct_to_incorrect_regression_rate, missing_count, spurious_count, cf_identity_errors,
    avg_recovery_steps, retention_6probe (optional), peak_vram_mb.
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
import nexus074_corruption_curriculum as corr74
import nexus074_recovery_model as rec74

ROOT = Path(__file__).resolve().parent
DEFAULT_EVAL_OUT = ROOT / "runs" / "NEXUS-074-RECOVERY" / "eval_report_074.json"


def _compute_graph_metrics(
    pred_mat: torch.Tensor,
    gold_mat: torch.Tensor,
    init_mat: torch.Tensor,
    docs: list[dict[str, Any]],
    max_len: int,
) -> dict[str, Any]:
    rel_tp = rel_fp = rel_fn = 0
    doc_exact = 0
    inc_tot = inc_to_cor = 0
    cor_tot = cor_to_inc = 0
    cf_tot = cf_err = 0

    for bi, ex in enumerate(docs):
        n = min(max_len, len(ex["toks"]))
        g = gold_mat[bi, :n, :n]
        p = pred_mat[bi, :n, :n]
        ini = init_mat[bi, :n, :n]

        tp = int(((p == g) & (g > 0)).sum().item())
        fp = int(((p > 0) & (p != g)).sum().item())
        fn = int(((g > 0) & (p != g)).sum().item())
        rel_tp += tp
        rel_fp += fp
        rel_fn += fn
        if fp == 0 and fn == 0:
            doc_exact += 1

        was_wrong = ini != g
        was_right = ini == g
        inc_tot += int(was_wrong.sum().item())
        inc_to_cor += int((was_wrong & (p == g)).sum().item())
        cor_tot += int(was_right.sum().item())
        cor_to_inc += int((was_right & (p != g)).sum().item())

        for hi, di in ex.get("cf_neg", []):
            if hi < n and di < n:
                cf_tot += 1
                if int(p[hi, di].item()) != 0:
                    cf_err += 1

    denom = 2 * rel_tp + rel_fp + rel_fn
    rel_f1 = round((2.0 * rel_tp / denom) if denom > 0 else 0.0, 4)
    return {
        "docs": len(docs),
        "rel_f1": rel_f1,
        "complete_graph_exact": round(doc_exact / max(1, len(docs)), 4),
        "incorrect_to_correct_recovery_rate": round(inc_to_cor / max(1, inc_tot), 4),
        "correct_to_incorrect_regression_rate": round(cor_to_inc / max(1, cor_tot), 6),
        "missing_count": rel_fn,
        "spurious_count": rel_fp,
        "cf_identity_errors": cf_err,
        "cf_error_rate": round(cf_err / max(1, cf_tot), 4),
    }


@torch.no_grad()
def evaluate_recovery_arm(
    model: rec74.NativeRecurrentGraphRecovery074,
    docs: list[dict[str, Any]],
    seen_mask: torch.Tensor,
    device: torch.device,
    *,
    recovery_steps: int = 3,
    use_soft_feedback: bool = True,
    use_hrl_gate: bool = True,
    inject_synthetic_corruption: bool = True,
    batch_size: int = 32,
    seed: int = 74099,
) -> dict[str, Any]:
    """Evaluate one arm across clean & corrupted subsets + per-step trajectory (step 0..K)."""
    model.eval()
    rng = random.Random(seed)

    # Split clean vs corrupted documents explicitly
    clean_docs = [d for d in docs if d.get("corruption_level", 0) == 0]
    corrupt_docs = [d for d in docs if d.get("corruption_level", 0) > 0]

    def _run_subset(sub_docs: list[dict[str, Any]], do_corrupt: bool) -> dict[str, Any]:
        if not sub_docs:
            return {"docs": 0}
        step_preds_all: dict[int, list[torch.Tensor]] = {}
        gold_all: list[torch.Tensor] = []
        init_all: list[torch.Tensor] = []
        steps_list: list[int] = []
        max_T = min(model.base.max_len, max(len(d["toks"]) for d in sub_docs))

        for i in range(0, len(sub_docs), batch_size):
            chunk = sub_docs[i:i + batch_size]
            b = r4._collate_docs(chunk, model.base.max_len, device)
            w_in = ac5._apply_unk_gating(b["w"], seen_mask, drop_prob=0.0)
            B, T = w_in.shape

            init_override = None
            if do_corrupt and inject_synthetic_corruption:
                cor_mat = b["y_rel"].clone()
                for bi, ex in enumerate(chunk):
                    n = min(T, len(ex["toks"]))
                    cm, _ = corr74.apply_controlled_corruption(
                        b["y_rel"][bi, :n, :n], ex, rng, num_corruptions=int(ex.get("corruption_level", 1))
                    )
                    cor_mat[bi, :n, :n] = cm
                init_override = rec74.matrix_to_soft_logits(cor_mat)

            out = model.forward_recovery(
                w_in, b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"],
                init_rel_override=init_override,
                max_steps=recovery_steps,
                use_soft_feedback=use_soft_feedback,
                use_hrl_gate=use_hrl_gate,
            )
            steps_list.append(int(out["steps_executed"]))

            # Pad matrices to max_T for unified metric aggregation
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
        max_s_idx = max(step_preds_all.keys())
        for s_idx in sorted(step_preds_all.keys()):
            # Pad any shorter batch lists with final prediction if early-stopped
            if len(step_preds_all[s_idx]) == len(gold_all):
                pred_cat = torch.cat(step_preds_all[s_idx], dim=0)
                per_step[f"step_{s_idx}"] = _compute_graph_metrics(pred_cat, gold_cat, init_cat, sub_docs, model.base.max_len)

        final_pred = torch.cat(step_preds_all[max_s_idx], dim=0)
        return {
            "initial": _compute_graph_metrics(init_cat, gold_cat, init_cat, sub_docs, model.base.max_len),
            "final": _compute_graph_metrics(final_pred, gold_cat, init_cat, sub_docs, model.base.max_len),
            "per_step": per_step,
            "avg_recovery_steps": round(sum(steps_list) / max(1, len(steps_list)), 2),
        }

    return {
        "clean_inputs": _run_subset(clean_docs, do_corrupt=False),
        "corrupted_inputs": _run_subset(corrupt_docs, do_corrupt=True),
    }


def evaluate_external_json(
    ckpt_path: Path,
    external_json: Path,
    device_str: str,
    recovery_steps: int,
) -> dict[str, Any]:
    """Run blind inference on independent external JSON prompts (no ground truth exposed to inference)."""
    payload = json.loads(external_json.read_text(encoding="utf-8"))
    items = payload["problems"] if isinstance(payload, dict) and "problems" in payload else payload
    iface = rec74.NeuralGraphRecoveryInterface074(
        ckpt_path=ckpt_path, device=device_str, recovery_steps=recovery_steps,
    )
    rows = []
    for idx, it in enumerate(items):
        prompt = it["prompt"] if isinstance(it, dict) else str(it)
        sents = [s.strip() for s in prompt.split(".") if s.strip()]
        doc = iface.ground_document(sents)
        rows.append({
            "id": it.get("id", f"ext_{idx}") if isinstance(it, dict) else f"ext_{idx}",
            "edges_count": len(doc.edges),
            "recovery_trace": iface.last_recovery_trace,
            "graph": doc.to_summary(),
        })
    return {"external_file": str(external_json), "count": len(rows), "results": rows}


def run_local_evaluation(
    ckpt_path: Path,
    device_str: str = "cuda",
    recovery_steps: int = 3,
    split: str = "exam",
    check_retention: bool = False,
    external_json: Path | None = None,
    out_path: Path = DEFAULT_EVAL_OUT,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    device = torch.device(device_str if (device_str == "cpu" or torch.cuda.is_available()) else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    model, seen_set, ckpt, _ = rec74.load_recovery_model_from_checkpoint(ckpt_path, device, grow_if_consolidated=False)
    seen_mask = torch.zeros(r4.HASH_BUCKETS, dtype=torch.bool, device=device)
    for hw in seen_set:
        seen_mask[hw] = True

    data = corr74.build_recovery_dataset(seed=74001, n_train=32, n_dev=80, n_exam=80, n_transfer=80)
    eval_docs = [d for st in corr74.RECOVERY_STAGES for d in data[st][split]]

    arms = {
        "learned_recovery_hrl_softfb": evaluate_recovery_arm(
            model, eval_docs, seen_mask, device, recovery_steps=recovery_steps, use_soft_feedback=True, use_hrl_gate=True,
        ),
        "disabled_hrl_gate": evaluate_recovery_arm(
            model, eval_docs, seen_mask, device, recovery_steps=recovery_steps, use_soft_feedback=True, use_hrl_gate=False,
        ),
        "no_soft_feedback": evaluate_recovery_arm(
            model, eval_docs, seen_mask, device, recovery_steps=recovery_steps, use_soft_feedback=False, use_hrl_gate=False,
        ),
        "unchanged_initial": evaluate_recovery_arm(
            model, eval_docs, seen_mask, device, recovery_steps=0, use_soft_feedback=False, use_hrl_gate=False,
        ),
    }

    retention_res = None
    if check_retention:
        eng = eng73a.NativeCognitiveEngine073A(device=device_str, allow_online=False)
        eng.grounder = rec74.NeuralGraphRecoveryInterface074(ckpt_path=ckpt_path, device=device_str, recovery_steps=recovery_steps)
        passed = 0
        probe_out = {}
        for pid, prompt, exp in bench72.PROBES:
            r = eng.handle_turn(prompt, allow_web=False)
            ok = bench72._check_hit(str(r.get("answer", "")), exp, pid)
            passed += int(ok)
            probe_out[pid] = {"pass": ok, "route": r.get("route", "")}
        retention_res = {"score": f"{passed}/{len(bench72.PROBES)}", "probes": probe_out}

    ext_res = evaluate_external_json(ckpt_path, external_json, device_str, recovery_steps) if external_json else None
    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0

    report = {
        "version": "NEXUS-074-EVAL",
        "checkpoint": str(ckpt_path),
        "split": split,
        "recovery_steps_budget": recovery_steps,
        "topology": model.topology(),
        "arms": arms,
        "prior_competence_retention": retention_res,
        "external_evaluation": ext_res,
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "external_evaluation"}, indent=2, ensure_ascii=False))
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-074 Local Semantic Graph Recovery Evaluation & Ablations")
    ap.add_argument("--ckpt", type=Path, required=True, help="Checkpoint to evaluate (074, 073B, or 073BR3)")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--recovery-steps", type=int, default=3)
    ap.add_argument("--split", type=str, default="exam", choices=("dev", "exam", "transfer"))
    ap.add_argument("--check-retention", action="store_true", help="Also run 6-probe competence retention check")
    ap.add_argument("--external-json", type=Path, default=None, help="Optional external JSON prompts for blind eval")
    ap.add_argument("--out", type=Path, default=DEFAULT_EVAL_OUT)
    args = ap.parse_args()
    run_local_evaluation(
        ckpt_path=args.ckpt,
        device_str=args.device,
        recovery_steps=args.recovery_steps,
        split=args.split,
        check_retention=args.check_retention,
        external_json=args.external_json,
        out_path=args.out,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
