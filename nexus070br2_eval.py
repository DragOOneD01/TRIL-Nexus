"""NEXUS-070BR2 — External Blind Native Problem Evaluation Interface.

Provides an independent, frozen evaluation entry point over `nexus070br1_composition.IntegratedNativeComposer`
(actual `nexus021.Runtime` + `nexus021r1.Composer` + 11 native contracts; zero modifications to
NEXUS-070BR1, zero new cognitive modules, zero training, zero natural-language parsing):
  - Accepts externally authored native structured problem suites via `--input <problems.json>`.
  - Strictly strips any optional oracle/expected fields BEFORE cognitive execution so the
    cognitive mechanism NEVER sees expected answers, expected statuses, or expected paths.
  - Emits complete per-cycle execution traces (ready pool, graph size, HRL Frontier distance
    predictions, selected contract, blocked/produced state, 5-state Phase D objective status,
    controller calls, VRAM peak, and weight-integrity check).
  - Supports running a single arm (`--arm frozen_hrl`) or all 5 ablation arms (`--arm all`).
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import time
from types import SimpleNamespace
from typing import Any

import torch

import nexus021 as base21
import nexus069_general_causal as scm69
import nexus070br1_composition as br1

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "runs" / "NEXUS-070BR2-EXTERNAL-EVAL"
SCHEMA_PATH = ROOT / "agent_handoff" / "NEXUS_070BR2_INPUT_SCHEMA_v1.json"
ALL_ARMS = ("frozen_hrl", "deterministic", "random", "permuted_hrl", "disabled_hrl")


def _file_sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _parse_external_scm(raw_scm: dict[str, Any]) -> dict[str, Any]:
    """Convert external JSON `scm_spec` into native `scm69.SCMRule` objects (strictly schema-driven)."""
    rules = [
        scm69.SCMRule(
            antecedents=tuple(str(a) for a in r["antecedents"]),
            op=str(r.get("op", "SINGLE")).upper(),
            consequent=str(r["consequent"]),
        )
        for r in raw_scm["rules"]
    ]
    k_min = int(raw_scm.get("k_min", 1))
    k_max = int(raw_scm.get("k_max", k_min))
    return {
        "entities": [str(e) for e in raw_scm["entities"]],
        "scm_rules": rules,
        "observations": {str(k): bool(v) for k, v in raw_scm["observations"].items()},
        "k_min": k_min,
        "k_max": k_max,
        "cardinality_label": f"{k_min}..{k_max}",
        "has_multi_cause": any(len(r.antecedents) >= 2 for r in rules),
        "self_report_optional": bool(raw_scm.get("self_report_optional", True)),
        "external_interference": bool(raw_scm.get("external_interference", False)),
    }


def _build_blind_state(prob: dict[str, Any], rows: list[dict[str, Any]]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build strictly public initial_state for cognitive execution (strips any oracle/expected fields!)."""
    idx = int(prob.get("memory_case_index", 0)) % len(rows)
    row = rows[idx]
    p = row["public"]
    missing_key = bool(prob.get("missing_key", False))
    inputs = prob.get("state_inputs", {})

    state: dict[str, Any] = {}

    # Include native 021R1 world fields when enabled (default True so multiple capabilities are ready)
    if prob.get("include_native_world", True):
        state["key"] = tuple(-x for x in p["key"]) if missing_key else p["key"]
        state["prefix_input"] = True
        state["demos"] = True
        state["route_goal"] = p["goal"]
        state["rate"] = int(inputs.get("rate", p["rate"]))

    if "expression" in inputs and inputs["expression"] is not None:
        state["expression"] = str(inputs["expression"])
    if "scm_spec" in inputs and inputs["scm_spec"] is not None:
        state["scm_spec"] = _parse_external_scm(inputs["scm_spec"])
    if "verify_target" in inputs and inputs["verify_target"] is not None:
        state["verify_target"] = {
            "entity": str(inputs["verify_target"]["entity"]),
            "claim": str(inputs["verify_target"]["claim"]),
        }
    if "action_model" in inputs and inputs["action_model"] is not None:
        state["action_model"] = dict(inputs["action_model"])

    return p, state


def _json_safe(obj: Any) -> Any:
    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    if isinstance(obj, dict):
        return {str(k): _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set, frozenset)):
        return [_json_safe(x) for x in obj]
    return str(obj)


def evaluate_external_suite(
    problems: list[dict[str, Any]],
    arms: tuple[str, ...],
    device: str = "cuda",
    budget: int = 9,
    base_seed: int = 702201,
    world_count: int = 8,
) -> dict[str, Any]:
    """Execute externally supplied structured problems blindly across requested arms."""
    t0 = time.perf_counter()
    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()

    run_dir = OUT_DIR / f"eval_{time.time_ns()}"
    run_dir.mkdir(parents=True, exist_ok=True)
    args = SimpleNamespace(
        device=device if (device == "cpu" or torch.cuda.is_available()) else "cpu",
        checkpoints=ROOT / "runs",
        formal_memory=None,
        run=run_dir,
        count=world_count,
        batch=8,
        seed=base_seed,
        smoke=False,
    )
    rt_report: dict[str, Any] = {}
    rt = base21.Runtime(args, rt_report)
    rows = base21.cases(rt.c, rt.r9, world_count, base_seed)
    rt.store(rows)
    integrated = br1.IntegratedNativeComposer(rt)

    per_arm_results: dict[str, Any] = {}
    for arm in arms:
        t_arm = time.perf_counter()
        prob_traces: list[dict[str, Any]] = []
        tot_rel = 0
        tot_unnec = 0
        tot_calls = 0
        status_dist: dict[str, int] = {s.value: 0 for s in br1.ObjStatus}

        for pi, prob in enumerate(problems):
            # Strictly blind: extract ONLY public problem specification; NEVER touch any oracle/expected fields!
            pid = str(prob.get("id", f"EXT_{pi + 1:02d}"))
            corrupt = bool(prob.get("corrupt", False))
            p_seed = int(prob.get("seed", base_seed + pi * 1009))
            p_pub, init_state = _build_blind_state(prob, rows)
            objectives = prob.get("objectives", [])

            obj_traces: list[dict[str, Any]] = []
            for oi, obj in enumerate(objectives):
                oid = str(obj.get("id", f"OBJ_{oi + 1}"))
                goal = str(obj["goal"])
                res = integrated.run_single_objective(
                    p=p_pub,
                    initial_state=init_state,
                    goal=goal,
                    corrupt=corrupt,
                    arm=arm,
                    seed=p_seed + oi * 37,
                    budget=budget,
                )
                st = res["objective_status"]
                status_dist[st] = status_dist.get(st, 0) + 1
                tot_rel += res["relevant_ops"]
                tot_unnec += res["unnecessary_ops"]
                tot_calls += res["controller_calls"]
                obj_traces.append({
                    "objective_id": oid,
                    "goal": goal,
                    "status": res["status"],
                    "objective_status": st,
                    "result": _json_safe(res["result"]),
                    "relevant_ops": res["relevant_ops"],
                    "unnecessary_ops": res["unnecessary_ops"],
                    "controller_calls": res["controller_calls"],
                    "events": _json_safe(res["events"]),
                })

            prob_traces.append({
                "problem_id": pid,
                "corrupt": corrupt,
                "initial_state_keys": sorted(init_state.keys()),
                "objectives": obj_traces,
            })

        tot_ops = tot_rel + tot_unnec
        per_arm_results[arm] = {
            "problems_evaluated": len(problems),
            "objectives_evaluated": sum(len(pt["objectives"]) for pt in prob_traces),
            "relevant_ops": tot_rel,
            "unnecessary_ops": tot_unnec,
            "relevance_ratio": round(tot_rel / max(1, tot_ops), 3),
            "status_distribution": status_dist,
            "controller_calls": tot_calls,
            "elapsed_seconds": round(time.perf_counter() - t_arm, 3),
            "problem_traces": prob_traces,
        }

    rt.finish()
    weights_unchanged = all(rt_report.get("weights_unchanged", {}).values())
    vram_peak_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0

    return {
        "version": "NEXUS-070BR2",
        "eval_script_sha256": _file_sha256(Path(__file__)),
        "br1_module_sha256": _file_sha256(Path(br1.__file__)),
        "device": str(rt.d),
        "weights_unchanged": weights_unchanged,
        "vram_peak_mb": vram_peak_mb,
        "catalog_size": len(br1.INTEGRATED_CATALOG),
        "catalog_contracts": [{"name": n, "requires": list(req), "produces": out} for n, req, out in br1.INTEGRATED_CATALOG],
        "budget_per_objective": budget,
        "total_elapsed_seconds": round(time.perf_counter() - t0, 2),
        "arms": per_arm_results,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="NEXUS-070BR2 External Blind Native Problem Evaluation Interface")
    ap.add_argument("--input", type=Path, default=None, help="Path to external JSON problem suite file.")
    ap.add_argument("--arm", choices=ALL_ARMS + ("all",), default="all", help="Evaluation arm(s) to run (default: all).")
    ap.add_argument("--device", choices=("cuda", "cpu"), default="cuda")
    ap.add_argument("--budget", type=int, default=9, help="Max Composer cycles per objective (default: 9).")
    ap.add_argument("--seed", type=int, default=702201)
    ap.add_argument("--out", type=Path, default=None, help="Optional explicit output JSON path.")
    ap.add_argument("--schema", action="store_true", help="Print input schema path and exit.")
    ap.add_argument("--self-test", action="store_true", help="Minimal 1-case wiring check (not an acceptance benchmark).")
    args = ap.parse_args()

    if args.schema:
        print(SCHEMA_PATH.read_text(encoding="utf-8"))
        return

    if args.self_test:
        # Minimal structural wiring check only (NOT final acceptance problems!)
        wiring_prob = [{
            "id": "WIRING_SMOKE_01",
            "memory_case_index": 0,
            "include_native_world": True,
            "state_inputs": {"expression": "2*3"},
            "objectives": [{"id": "OBJ_1", "goal": "formal_answer"}],
        }]
        rep = evaluate_external_suite(wiring_prob, arms=("frozen_hrl",), device=args.device, budget=args.budget, base_seed=args.seed)
        arm_r = rep["arms"]["frozen_hrl"]
        obj_r = arm_r["problem_traces"][0]["objectives"][0]
        print(json.dumps({
            "self_test": "WIRING_OK" if (obj_r["objective_status"] == "VERIFIED_RESOLUTION" and rep["weights_unchanged"]) else "WIRING_FAIL",
            "weights_unchanged": rep["weights_unchanged"],
            "vram_peak_mb": rep["vram_peak_mb"],
            "objective_status": obj_r["objective_status"],
            "result": obj_r["result"],
            "eval_script_sha256": rep["eval_script_sha256"],
        }, indent=2, ensure_ascii=False))
        return

    if args.input is None or not args.input.exists():
        raise SystemExit("ERROR: Provide a valid external JSON problem suite via `--input <path.json>` (or `--schema` / `--self-test`).")

    raw_data = json.loads(args.input.read_text(encoding="utf-8-sig"))
    problems = raw_data["problems"] if isinstance(raw_data, dict) and "problems" in raw_data else raw_data
    if not isinstance(problems, list) or not problems:
        raise SystemExit("ERROR: Input JSON must be a non-empty list of problem objects or `{\"problems\": [...]}`.")

    arms_to_run = ALL_ARMS if args.arm == "all" else (args.arm,)
    report = evaluate_external_suite(
        problems=problems,
        arms=arms_to_run,
        device=args.device,
        budget=args.budget,
        base_seed=args.seed,
    )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = args.out or (OUT_DIR / f"external_eval_{args.input.stem}_{time.time_ns()}.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    # Compact console summary + full JSON saved to `out_path`
    summary = {
        "version": report["version"],
        "input_file": str(args.input.resolve()),
        "input_sha256": _file_sha256(args.input),
        "eval_script_sha256": report["eval_script_sha256"],
        "weights_unchanged": report["weights_unchanged"],
        "vram_peak_mb": report["vram_peak_mb"],
        "total_elapsed_seconds": report["total_elapsed_seconds"],
        "arm_summary": {
            k: {
                "objectives": v["objectives_evaluated"],
                "relevant_ops": v["relevant_ops"],
                "unnecessary_ops": v["unnecessary_ops"],
                "relevance_ratio": v["relevance_ratio"],
                "status_distribution": v["status_distribution"],
                "controller_calls": v["controller_calls"],
                "elapsed_seconds": v["elapsed_seconds"],
            }
            for k, v in report["arms"].items()
        },
        "saved_full_trace": str(out_path),
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
