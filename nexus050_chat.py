"""NEXUS-050: Unified 100% Native TRIL-Nexus + General Multi-Worker DAG Constraint Planner & Verifier.

Reuses NEXUS-049R1 without modifying any prior delivered files (zero foreign LLMs, zero hardcoded
puzzle answers, zero internet bytes persisted to disk):
  1. Detects general multi-worker DAG / precedence-constrained scheduling problems (any worker count,
     any job names & integer durations, arbitrary dependencies, optional deadlines, optional strict
     JSON output).
  2. Plans via Critical-Path Priority Scheduling + bounded symmetry-broken Branch-and-Bound, and
     independently verifies every constraint (worker range, non-negative starts, non-overlap,
     precedence, deadline) fail-closed before answering.
  3. Returns pure verified JSON when requested (`Return only JSON`), or a full verified schedule
     timeline, or an honest mathematical infeasibility proof when no schedule can meet the deadline.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import time
from typing import Any

from nexus.checkpoint import file_hash, write_json
import nexus034_ephemeral_graph as r34
import nexus040_unified_native as base040
import nexus041_router_train as r41_train
import nexus042_code_train as r42_train
import nexus048r2_chat as base048r2
import nexus049r1_chat as base049r1
import nexus050_dag_planner as dag50

ROOT = Path(__file__).resolve().parent


class UnifiedTRIL050(base049r1.UnifiedTRIL049R1):
    def _handle_dag_planning(self, prob: dag50.DAGProblem, t0: float) -> dict[str, Any]:
        sol = dag50.solve_dag_problem(prob)
        if sol["feasible"]:
            if prob.return_only_json:
                ans = sol["json_compact"]
            else:
                lines = [
                    f"Verified feasible schedule (makespan={sol['makespan']}, critical_path={sol['critical_path']}, workers={prob.num_workers}):"
                ]
                for j in prob.job_order:
                    info = sol["schedule"][j]
                    s = info["start"]
                    e = s + prob.jobs[j]
                    lines.append(f"  - {j}: worker {info['worker']}, start {s}..{e} (duration {prob.jobs[j]})")
                lines.append(f"JSON: {sol['json_compact']}")
                ans = "\n".join(lines)
            verdict = f"FEASIBLE_MAKESPAN_{sol['makespan']}"
        else:
            ans = f"INFEASIBLE: {sol['reason']}"
            verdict = "INFEASIBLE"

        return {
            "route": "NATIVE_DAG_CONSTRAINT_PLANNER",
            "verdict": verdict,
            "feasible": sol["feasible"],
            "verified": sol["verified"],
            "makespan": sol.get("makespan"),
            "critical_path": sol.get("critical_path"),
            "schedule": sol.get("schedule"),
            "elapsed_seconds": round(time.perf_counter() - t0, 4),
            "answer": ans,
        }

    def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = base048r2.normalize_user_typos_general(text.strip())

        # Check general multi-worker DAG scheduling / constraint planning FIRST (before web or code design!)
        prob = dag50.parse_dag_scheduling_problem(raw)
        if prob is not None:
            if not _is_retry:
                self.prev_user_turn = raw
            return self._handle_dag_planning(prob, t0)

        return super().handle_turn(raw, allow_web=allow_web, _is_retry=_is_retry)


def run_tests_050(tril: UnifiedTRIL050, out_root: Path) -> Path:
    t0 = time.perf_counter()
    out_dir = out_root / str(time.time_ns())
    out_dir.mkdir(parents=True, exist_ok=True)
    has_brave = bool(os.environ.get("BRAVE_API_KEY", "").strip())

    owner_dag_prompt = (
        "Plan a build pipeline with two identical workers. Jobs take integer time units and cannot be preempted. "
        "A takes 3, B takes 2, C takes 4 (depends on A), D takes 2 (depends on A and B), E takes 1 (depends on C and D). "
        "Starts are nonnegative integers. Workers cannot overlap jobs assigned to them. Finish all jobs by time 8. "
        'Give a feasible schedule, not code. Return only JSON: {"A":{"worker":1,"start":0},"B":...,"C":...,"D":...,"E":...}. Worker must be 1 or 2'
    )
    unseen_3w_prompt = (
        "Schedule a pipeline with 3 identical workers. "
        "T1 takes 2, T2 takes 3, T3 takes 4, T4 takes 2 (depends on T1 and T2), T5 takes 3 (depends on T2 and T3), T6 takes 1 (depends on T4 and T5). "
        "Finish all jobs by time 8. Return only JSON."
    )
    infeasible_prompt = (
        "Plan a build pipeline with two identical workers. "
        "A takes 3, B takes 2, C takes 4 (depends on A), D takes 2 (depends on A and B), E takes 1 (depends on C and D). "
        "Finish all jobs by time 7."
    )

    def _check_json_dag(prompt_str: str, r: dict[str, Any]) -> bool:
        if r.get("route") != "NATIVE_DAG_CONSTRAINT_PLANNER" or not r.get("feasible") or not r.get("verified"):
            return False
        try:
            parsed = json.loads(r["answer"])
        except Exception:
            return False
        p = dag50.parse_dag_scheduling_problem(prompt_str)
        if p is None:
            return False
        ok, _, _ = dag50.verify_schedule(p, parsed)
        return ok

    tests = [
        ("T1_hi_intro", "Hi! I am Dragos, your creator", lambda r: "Dragos" in str(r["verdict"])),
        ("T2_who_am_i", "who am I?", lambda r: "Dragos" in str(r["verdict"])),
        ("T3_future_2036_temporal", "in year 2036 robots invaded the Earth. is a fact or a lie?", lambda r: r["verdict"] == "FALSE_FUTURE_CLAIM"),
        ("T4_company_romania_brave", "hi! I want to enstablish a company in Romania. What papers do I need? can you enumerate them for me?", lambda r: r["route"] == "EPISTEMIC_WEB_ESCALATION" and (("brave_web" in r.get("providers_used", [])) if has_brave else len(r.get("providers_used", [])) >= 1)),
        ("T5_owner_cars", "a car is blue and another is red. I have 100 cars blue but none red. how many cars I have?", lambda r: r["verdict"] == ["100"]),
        ("T6_owner_third_ai", "one AI is fast but give bad answers, the second is slow but give good ansers. The third is between them. what does the third?", lambda r: len(r["verdict"]) == 1 and "medium" in r["verdict"][0].lower()),
        ("T7_code_python_loop", "I have for each in n: is this code and if it is in what programming language it is?", lambda r: r["verdict"] == "PYTHON" and r.get("construct") == "LOOP"),
        ("T8_code_4langs_sandbox", "write code to filter positive numbers, square them, and compute their sum", lambda r: r["route"] == "HRL_FRONTIER_ALGOIR_CODE" and r["sandbox"]["pass"]),
        ("T9_everest_disjunction", "so do I need python to reach on top of the Everest?", lambda r: r["verdict"] in ("NO", ["NO"])),
        ("T10_cpp_sdk_monetize_brave", "I have a CPP sdk library. I can gain money if I put it on internet and where do I need to upload it for this?", lambda r: r["route"] == "EPISTEMIC_WEB_ESCALATION" and "honeygain" not in r.get("answer", "").lower()),
        ("T11_vst3_monetize_general", "I designed a VST3. whitch online shops alow me to monetize it?", lambda r: r["route"] == "EPISTEMIC_WEB_ESCALATION" and "vst3" in r.get("search_query", "").lower()),
        ("T12_game_publish_general", "I have built a game. which platforms alow me to sell it?", lambda r: r["route"] == "EPISTEMIC_WEB_ESCALATION" and any(p in r.get("answer", "").lower() for p in ("steam", "epic", "itch.io", "gog"))),
        ("T13_cpp_resource_manager_design", "can you please design me pseudo code in C++ for a resorce manager?", lambda r: r["route"] == "TRIL_ARCH_IR_CODE_DESIGN" and r.get("language") == "cpp" and "class ResourceManager" in r.get("answer", "")),
        ("T14_python_event_bus_design", "can you design an event bus class in Python?", lambda r: r["route"] == "TRIL_ARCH_IR_CODE_DESIGN" and r.get("language") == "python" and "class EventBus" in r.get("answer", "")),
        ("T15_learn_this_tech", "learn this: Project Wall-E runs natively on a GTX 1060 6GB GPU.", lambda r: r["route"] == "ACADEMY_LEARN_THIS" and r["verdict"] == "LEARNED"),
        ("T16_recall_tech_academy", "Does Project Wall-E run on a GTX 1060?", lambda r: r["route"] == "ACADEMY_MEMORY_HLR" and r["verdict"] in ("YES", ["YES"])),
        ("T17_dag_pipeline_json_owner", owner_dag_prompt, lambda r: _check_json_dag(owner_dag_prompt, r)),
        ("T18_dag_3worker_unseen", unseen_3w_prompt, lambda r: _check_json_dag(unseen_3w_prompt, r)),
        ("T19_dag_infeasible_deadline", infeasible_prompt, lambda r: r["route"] == "NATIVE_DAG_CONSTRAINT_PLANNER" and r["verdict"] == "INFEASIBLE"),
    ]

    print(f"\n=== NEXUS-050 VALIDATION SUITE (19 TESTS | BRAVE_API_KEY={'SET' if has_brave else 'UNSET'}) ===", flush=True)
    ok_count = 0
    results = []
    for tid, prompt, check in tests:
        res = tril.handle_turn(prompt, allow_web=True)
        passed = bool(check(res))
        ok_count += int(passed)
        results.append({"id": tid, "route": res.get("route"), "verdict": res.get("verdict"), "passed": passed})
        print(f"  [{'PASS' if passed else 'FAIL'}] {tid} ({res.get('elapsed_seconds')}s) | route={res.get('route')} | verdict={str(res.get('verdict'))[:55]}", flush=True)

    summary = {
        "version": "NEXUS-050-DAG-CONSTRAINT-PLANNER-UNIFIED",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "brave_api_configured": has_brave,
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {n: file_hash(ROOT / n) for n in ("nexus050_dag_planner.py", "nexus050_chat.py")},
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-050 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
    print(f"Summary saved: {summary_path}", flush=True)
    return summary_path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--hlr-ckpt", type=Path, default=r34.DEFAULT_HLR_CKPT)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-050-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-050 (DAG Constraint Planner + TRIL-ArchIR + Brave RAM Reader + Frontier + 1-Bit HLR)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    tril = UnifiedTRIL050(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_050(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
