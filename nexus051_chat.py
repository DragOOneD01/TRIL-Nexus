"""NEXUS-051: Unified 100% Native TRIL-Nexus + Local Project Inspector (C++/VST3/Game/SDK) + Project Profiles + C++17 Algo Header Composer.

Reuses NEXUS-050R1 without modifying any prior delivered files (zero foreign LLMs, zero edits to
user source files, zero internet bytes persisted to disk):
  1. Read-only Local File & Folder Inspector (`inspect file <path>`, `analyze project <dir>`) with
     real C++/VST3/Game/SDK/Python static diagnostics (header guards, audio-thread RT hazards,
     DLL ABI STL exposure, virtual destructors, Python AST checks).
  2. Persistent Project Profiles (`project set <name>: <notes>`, `project show <name>`, `project list`)
     saved cleanly in an isolated versioned JSONL journal.
  3. ODR-Safe, Overflow-Safe C++17 Algorithmic Header Composer (`merge_intervals` with `INT_MIN`/
     `INT_MAX` safety, `#pragma once`, `inline`, standard library only, strict fenced cpp output).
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

ROOT = Path(__file__).resolve().parent


class UnifiedTRIL051(base050r1.UnifiedTRIL050R1):
    def __init__(self, *args, profile_path: Path | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.profile_store = insp51.ProjectProfileStore(
            profile_path or (ROOT / "runs" / "NEXUS-051-UNIFIED-NATIVE" / "project_profiles.jsonl")
        )

    def _format_inspection(self, rep: dict[str, Any]) -> str:
        if not rep.get("ok"):
            return f"Inspection error: {rep.get('error', 'unknown')}"
        if rep.get("mode") == "file":
            r = rep["report"]
            lines = [f"Read-only audit of `{r['path']}` ({r['lines']} lines):"]
            if r.get("includes"):
                lines.append(f"  Includes ({len(r['includes'])}): {', '.join(r['includes'][:10])}")
            if r.get("symbols"):
                lines.append(f"  Symbols: {', '.join(r['symbols'][:12])}")
            if r.get("findings"):
                lines.append("  Diagnostics:")
                for fn in r["findings"]:
                    lines.append(f"    • {fn}")
            else:
                lines.append("  Diagnostics: 0 static issues detected.")
            return "\n".join(lines)

        lines = [
            f"Read-only project scan of `{rep['root']}` ({rep['files_scanned']} files, {rep['total_lines']} lines):"
        ]
        if rep.get("findings"):
            lines.append("  Top diagnostics:")
            for fn in rep["findings"][:15]:
                lines.append(f"    • {fn}")
        else:
            lines.append("  Diagnostics: 0 static issues detected across scanned files.")
        return "\n".join(lines)

    def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = base048r2.normalize_user_typos_general(text.strip())

        # 1. Persistent Project Profiles ('project set vst3: JUCE + C++17', 'project show vst3', 'project list')
        m_pset = insp51.PROJECT_SET_RE.match(raw)
        if m_pset:
            rec = self.profile_store.set_profile(m_pset.group(1), m_pset.group(2))
            return {
                "route": "PROJECT_PROFILE_MEMORY",
                "verdict": f"SAVED_{rec['name'].upper()}",
                "elapsed_seconds": round(time.perf_counter() - t0, 4),
                "answer": f"Saved project profile `{rec['name']}`: {rec['notes']}",
            }

        m_pshow = insp51.PROJECT_SHOW_RE.match(raw)
        if m_pshow:
            rec = self.profile_store.get_profile(m_pshow.group(1))
            if rec:
                ans = f"Project `{rec['name']}`: {rec['notes']}"
                verdict = rec["name"]
            else:
                ans = f"No project profile saved under `{m_pshow.group(1)}` yet. Use `project set <name>: <details>`."
                verdict = "NOT_FOUND"
            return {
                "route": "PROJECT_PROFILE_MEMORY",
                "verdict": verdict,
                "elapsed_seconds": round(time.perf_counter() - t0, 4),
                "answer": ans,
            }

        if insp51.PROJECT_LIST_RE.match(raw):
            profs = self.profile_store.list_profiles()
            if profs:
                ans = "Saved project profiles:\n" + "\n".join(f"  - {p['name']}: {p['notes']}" for p in profs)
            else:
                ans = "No project profiles saved yet. Example: `project set vst3: C++17 JUCE synth targeting Windows VST3`."
            return {
                "route": "PROJECT_PROFILE_MEMORY",
                "verdict": f"COUNT_{len(profs)}",
                "elapsed_seconds": round(time.perf_counter() - t0, 4),
                "answer": ans,
            }

        # 2. Safe Read-Only Local File / Project Inspector ('inspect file path/to/file.hpp')
        m_insp = insp51.INSPECT_CMD_RE.match(raw)
        if m_insp:
            rep = insp51.inspect_local_target(m_insp.group(1))
            return {
                "route": "LOCAL_PROJECT_INSPECTOR",
                "verdict": "INSPECTED" if rep.get("ok") else "NOT_FOUND",
                "report": rep,
                "elapsed_seconds": round(time.perf_counter() - t0, 4),
                "answer": self._format_inspection(rep),
            }

        # 3. ODR-Safe C++17 Algorithmic Function Header Composer
        cpp_res = insp51.try_compose_cpp17_algo_header(raw)
        if cpp_res is not None:
            if not _is_retry:
                self.prev_user_turn = raw
            cpp_res["elapsed_seconds"] = round(time.perf_counter() - t0, 4)
            return cpp_res

        return super().handle_turn(raw, allow_web=allow_web, _is_retry=_is_retry)


def run_tests_051(tril: UnifiedTRIL051, out_root: Path) -> Path:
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
    cpp17_merge_prompt = (
        "Implement a C++17 header defining `std::vector<std::pair<int,int>> merge_intervals(std::vector<std::pair<int,int>> v)`. "
        "Input closed integer intervals with first<=second, unsorted. Return sorted intervals merging overlapping or directly adjacent intervals. "
        "Support INT_MIN and INT_MAX without signed overflow. Empty input returns empty. Standard library only. Include needed headers. "
        "No main, no explanation. Return one fenced cpp code block"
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
        (
            "T19_cpp17_merge_intervals_header",
            cpp17_merge_prompt,
            lambda r: (
                r["route"] == "TRIL_CPP17_ALGO_HEADER"
                and r["answer"].startswith("```cpp\n")
                and r["answer"].endswith("```")
                and "merge_intervals" in r["answer"]
                and "numeric_limits<int>::max()" in r["answer"]
                and "int main" not in r["answer"]
            ),
        ),
        ("T20_project_profile_set", "project set vst3: C++17 JUCE audio plugin targeting Windows VST3", lambda r: r["route"] == "PROJECT_PROFILE_MEMORY" and r["verdict"] == "SAVED_VST3"),
        ("T21_project_profile_show", "project show vst3", lambda r: r["route"] == "PROJECT_PROFILE_MEMORY" and "JUCE" in r["answer"]),
        ("T22_local_file_inspector", "inspect file nexus051_project_inspector.py", lambda r: r["route"] == "LOCAL_PROJECT_INSPECTOR" and r["verdict"] == "INSPECTED"),
    ]

    print(f"\n=== NEXUS-051 VALIDATION SUITE (22 TESTS | BRAVE_API_KEY={'SET' if has_brave else 'UNSET'}) ===", flush=True)
    ok_count = 0
    results = []
    for tid, prompt, check in tests:
        res = tril.handle_turn(prompt, allow_web=True)
        passed = bool(check(res))
        ok_count += int(passed)
        results.append({"id": tid, "route": res.get("route"), "verdict": res.get("verdict"), "passed": passed})
        print(f"  [{'PASS' if passed else 'FAIL'}] {tid} ({res.get('elapsed_seconds')}s) | route={res.get('route')} | verdict={str(res.get('verdict'))[:55]}", flush=True)

    summary = {
        "version": "NEXUS-051-PROJECT-INSPECTOR-AND-CPP17-HEADER",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "brave_api_configured": has_brave,
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {n: file_hash(ROOT / n) for n in ("nexus051_project_inspector.py", "nexus051_chat.py")},
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-051 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-051-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-051 (Local Project Inspector + C++17 Header Composer + DAG Planner + TRIL-ArchIR + 1-Bit HLR)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"
    tril = UnifiedTRIL051(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        profile_path=test_profiles if args.test else live_profiles,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_051(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        tril.profile_store = insp51.ProjectProfileStore(live_profiles)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
