"""NEXUS-054: Unified 100% Native TRIL-Nexus + TRIL-ProgIR (Code Atoms + Sandbox) + Alien-Space Idea Sampler.

Reuses NEXUS-053 without modifying any prior delivered files (zero foreign LLMs, zero hardcoded
answers, zero internet bytes persisted to disk):
  1. `TRIL-ProgIR` (`nexus054_prog_ir.py`): HRL Frontier Code-Atom compositional planner + LIVE
     sandbox execution verifier before emitting idiomatic C++17 / Python code (handles arbitrary
     object counts, locations, waypoints, passable vs impassable obstacles, and fail-closed detours).
  2. `TRIL Alien-Space Sampler` (`nexus054_alien_sampler.py`, inspired by alejandrohdez00/alien-space-of-science):
     extracts Idea Atoms from live ephemeral public pages, scores Coherence on GPU (`nli-deberta-v3-small`)
     vs Availability/Cliché, and samples high-Coherence, low-Cliché novel combinations for Philosophy,
     Game Design, VST3 audio plugins, or C++ SDKs.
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
import nexus050_dag_planner as dag50
import nexus050r1_chat as base050r1
import nexus051_project_inspector as insp51
import nexus053_chat as base053
import nexus054_alien_sampler as alien54
import nexus054_prog_ir as prog54

ROOT = Path(__file__).resolve().parent


class UnifiedTRIL054(base053.UnifiedTRIL053):
    def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = base048r2.normalize_user_typos_general(text.strip())
        use_web = self.allow_online if allow_web is None else allow_web

        # 1. TRIL-ProgIR: HRL Frontier Code-Atom Compositional Program Synthesis + Live Sandbox Verification
        prog_res = prog54.synthesize_procedural_program(raw)
        if prog_res is not None:
            if not _is_retry:
                self.prev_user_turn = raw
            prog_res["elapsed_seconds"] = round(time.perf_counter() - t0, 4)
            return prog_res

        # 2. TRIL Alien-Space Idea Atom Sampler (high Coherence, low Cliché/Availability)
        if alien54.is_alien_ideation_request(raw):
            if not _is_retry:
                self.prev_user_turn = raw
            return alien54.run_alien_space_sampling(self, raw, t0, use_web=use_web)

        return super().handle_turn(raw, allow_web=use_web, _is_retry=_is_retry)


def run_tests_054(tril: UnifiedTRIL054, out_root: Path) -> Path:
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
    deploy_dag_prompt = (
        "Plan a deployment with a rollback snapshot. Two identical workers; jobs cannot overlap on the same worker or be preempted. "
        "Durations: S snapshot 2, B build 3, V validate 2 (requires B), M migrate 2 (requires S and V), D deploy 2 (requires M), H health check 1 (requires D). "
        "Finish by time 10. Starts are nonnegative integers. Give a feasible schedule, not code. "
        "Return only JSON mapping S,B,V,M,D,H to objects with integer worker (1 or 2) and start."
    )

    def _check_json_dag(prompt_str: str, r: dict[str, Any]) -> bool:
        if r.get("route") != "NATIVE_DAG_CONSTRAINT_PLANNER" or not r.get("feasible") or not r.get("verified"):
            return False
        try:
            parsed = json.loads(r["answer"])
        except Exception:
            return False
        p = base050r1.parse_dag_scheduling_problem_r1(prompt_str)
        return p is not None and dag50.verify_schedule(p, parsed)[0]

    def _check_phil(r: dict[str, Any]) -> bool:
        ans = r.get("answer", "")
        return r.get("route") == "HRL_FRONTIER_DIALECTICAL_PHILOSOPHY" and all(k in ans for k in ("Thesis", "Antithesis", "Counterfactual Check", "Synthesis"))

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
        ("T18_dag_deployment_compact_json", deploy_dag_prompt, lambda r: _check_json_dag(deploy_dag_prompt, r)),
        ("T19_project_profile_set", "project set vst3: C++17 JUCE audio plugin targeting Windows VST3", lambda r: r["route"] == "PROJECT_PROFILE_MEMORY" and r["verdict"] == "SAVED_VST3"),
        ("T20_project_profile_show", "project show vst3", lambda r: r["route"] == "PROJECT_PROFILE_MEMORY" and "JUCE" in r["answer"]),
        ("T21_local_file_inspector", "inspect file nexus054_prog_ir.py", lambda r: r["route"] == "LOCAL_PROJECT_INSPECTOR" and r["verdict"] == "INSPECTED"),
        ("T22_philosophy_free_will", "Does free will exist in a deterministic universe?", _check_phil),
        (
            "T23_prog_ir_owner_10_objects_obstacle",
            "write a function in C++ which take 10 objects from A to B. Between A and B is and obstacle which can pe passed so must pass this obstacle",
            lambda r: (
                r["route"] == "TRIL_PROG_IR_CODE_ATOMS"
                and r.get("verified") is True
                and "PASS_OVER" in r.get("answer", "")
                and "```cpp" in r.get("answer", "")
            ),
        ),
        (
            "T24_prog_ir_unseen_drones_impassable_detour",
            "write a C++ function to move 25 drones from Base to Target where the obstacle cannot be passed and must go around",
            lambda r: (
                r["route"] == "TRIL_PROG_IR_CODE_ATOMS"
                and r.get("verified") is True
                and "DETOUR_AROUND" in r.get("answer", "")
                and "25" in r.get("answer", "")
            ),
        ),
        (
            "T25_alien_space_vst3_ideation",
            "alien ideas for VST3 audio synthesis plugin",
            lambda r: (
                r["route"] == "TRIL_ALIEN_SPACE_SAMPLER"
                and "SAMPLED_" in str(r.get("verdict", ""))
                and "Alien=" in r.get("answer", "")
            ),
        ),
    ]

    print(f"\n=== NEXUS-054 VALIDATION SUITE (25 TESTS | BRAVE_API_KEY={'SET' if has_brave else 'UNSET'}) ===", flush=True)
    ok_count = 0
    results = []
    for tid, prompt, check in tests:
        res = tril.handle_turn(prompt, allow_web=True)
        passed = bool(check(res))
        ok_count += int(passed)
        results.append({"id": tid, "route": res.get("route"), "verdict": res.get("verdict"), "passed": passed})
        print(f"  [{'PASS' if passed else 'FAIL'}] {tid} ({res.get('elapsed_seconds')}s) | route={res.get('route')} | verdict={str(res.get('verdict'))[:55]}", flush=True)

    summary = {
        "version": "NEXUS-054-PROG-IR-AND-ALIEN-SPACE",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "brave_api_configured": has_brave,
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {n: file_hash(ROOT / n) for n in ("nexus054_prog_ir.py", "nexus054_alien_sampler.py", "nexus054_chat.py")},
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-054 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-054-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-054 (TRIL-ProgIR Code Atoms + Alien-Space Sampler + Dialectical Philosophy + DAG + 1-Bit HLR)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"
    tril = UnifiedTRIL054(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        profile_path=test_profiles if args.test else live_profiles,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_054(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        tril.profile_store = insp51.ProjectProfileStore(live_profiles)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
