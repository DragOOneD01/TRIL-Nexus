"""NEXUS-055: Unified 100% Native TRIL-Nexus + Structured Data, Working-Memory & Constraint Binder.

Reuses NEXUS-054R2 without modifying any prior delivered files (zero foreign LLMs, zero hardcoded
answers, zero internet bytes persisted to disk):
  1. Multi-Turn Working-Memory Parameter & Unit Store (`Suppose my VST3 synth has a 128-sample
     buffer at 48000 Hz...` -> follow-up latency & counterfactual scaling calculation).
  2. Part-Whole & Action-Delta Quantitative Reasoner (distinguishes total vs subsets `the rest`,
     fractions `half`/`quarter`/`all`/`none`, and removals `ship`/`remove`/`sell` — never sums 40+12+18=70).
  3. Natural-Language Multi-Word DAG Extractor (`3 build agents`, multi-word jobs, inline `after X and Y finish`).
  4. Capacity/Batching Code Atom in `TRIL-ProgIR` (`at most K per trip` -> verified trip count + C++17 loop).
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
import nexus050_dag_planner as dag50
import nexus050r1_chat as base050r1
import nexus051_project_inspector as insp51
import nexus054r1_chat as base054r1
import nexus054r2_chat as base054r2
import nexus055_data_binder as bind55

ROOT = Path(__file__).resolve().parent


class UnifiedTRIL055(base054r2.UnifiedTRIL054R2):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.working_memory = bind55.WorkingMemoryStore()

    def reset_dialog_state(self, new_journal_path: Path | None = None) -> None:
        super().reset_dialog_state(new_journal_path)
        if hasattr(self, "working_memory"):
            self.working_memory.clear()

    def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = base054r1._fix_typos_54r1(text)

        # 1. Working-Memory Premise Storage ('Suppose my VST3 synth has a 128-sample buffer at 48000 Hz...')
        wm_ingest = self.working_memory.ingest_if_premise(raw)
        if wm_ingest is not None:
            if not _is_retry:
                self.prev_user_turn = raw
            wm_ingest["elapsed_seconds"] = round(time.perf_counter() - t0, 4)
            return wm_ingest

        # 2. Working-Memory Formula & Counterfactual Follow-up ('What is the latency in ms, and if I double...')
        wm_ans = self.working_memory.try_answer_followup(raw)
        if wm_ans is not None:
            if not _is_retry:
                self.prev_user_turn = raw
            wm_ans["elapsed_seconds"] = round(time.perf_counter() - t0, 4)
            return wm_ans

        # 3. Part-Whole & Action-Delta Quantitative Reasoner (40 boxes: 12 red, 18 blue, rest green...)
        pw_res = bind55.solve_part_whole_quantitative(raw)
        if pw_res is not None:
            if not _is_retry:
                self.prev_user_turn = raw
            pw_res["elapsed_seconds"] = round(time.perf_counter() - t0, 4)
            return pw_res

        # 4. TRIL-ProgIR Capacity/Batching Code Atom (checked BEFORE generic TRIL-ProgIR!)
        cap_res = bind55.synthesize_capacity_batch_program(raw)
        if cap_res is not None:
            if not _is_retry:
                self.prev_user_turn = raw
            cap_res["elapsed_seconds"] = round(time.perf_counter() - t0, 4)
            return cap_res

        # 5. Natural-Language Multi-Word DAG Scheduling ('3 build agents... needs 2 minutes after X and Y finish')
        nl_prob = bind55.parse_dag_natural_language(raw)
        if nl_prob is not None:
            if not _is_retry:
                self.prev_user_turn = raw
            return self._handle_dag_planning(nl_prob, t0)

        return super().handle_turn(raw, allow_web=allow_web, _is_retry=_is_retry)


def run_tests_055(tril: UnifiedTRIL055, out_root: Path) -> Path:
    t0 = time.perf_counter()
    out_dir = out_root / str(time.time_ns())
    out_dir.mkdir(parents=True, exist_ok=True)
    has_brave = bool(os.environ.get("BRAVE_API_KEY", "").strip())

    nl_dag_prompt = (
        "We have 3 build agents working in parallel. Compiling core needs 4 minutes, UI needs 3 minutes, "
        "audio DSP needs 5 minutes, linking needs 2 minutes after core and audio DSP both finish, "
        "and packaging needs 1 minute after linking and UI finish. Can everything finish within 8 minutes? Return only JSON."
    )

    def _check_nl_dag(r: dict[str, Any]) -> bool:
        if r.get("route") != "NATIVE_DAG_CONSTRAINT_PLANNER" or not r.get("feasible") or not r.get("verified"):
            return False
        try:
            parsed = json.loads(r["answer"])
        except Exception:
            return False
        p = bind55.parse_dag_natural_language(nl_dag_prompt)
        return p is not None and dag50.verify_schedule(p, parsed)[0]

    tests = [
        ("T1_part_whole_warehouse_19", "A warehouse has 40 boxes: 12 are red, 18 are blue, and the rest are green. I ship half of the blue boxes and all of the red boxes, but none of the green ones. How many boxes remain in the warehouse?", lambda r: r["route"] == "PART_WHOLE_QUANTITATIVE_REASONER" and r["verdict"] == ["19"]),
        ("T2_dag_nl_3_build_agents", nl_dag_prompt, _check_nl_dag),
        ("T3_wm_vst3_premise", "Suppose my VST3 synth has a 128-sample buffer at 48000 Hz sample rate.", lambda r: r["route"] == "WORKING_MEMORY_BINDING" and r["verdict"] == "PREMISE_STORED"),
        ("T4_wm_vst3_latency_counterfactual", "What is the latency in milliseconds, and if I double the buffer size, does the latency halve or double?", lambda r: r["route"] == "WORKING_MEMORY_FORMULA_REASONER" and abs(r.get("latency_ms", 0) - 2.6667) < 0.02 and "DOUBLES" in r.get("verdict", [])),
        ("T5_prog_ir_15_boxes_cap_4", "Write a C++ function that moves 15 boxes from A to B using a truck that can carry at most 4 boxes per trip. How many trips are needed, and show the C++ loop", lambda r: r["route"] == "TRIL_PROG_IR_BATCH_CAPACITY" and r.get("trips") == 4 and r.get("verified") is True and "struct Box " in r.get("answer", "")),
        ("T6_owner_cars_regression", "a car is blue and another is red. I have 100 cars blue but none red. how many cars I have?", lambda r: r["verdict"] == ["100"]),
        ("T7_prog_ir_10_objects_obstacle_regression", "design and write me a C++ code  which takes 10 objects from A to B cosidering that is an obstacle between A and B which can be passed", lambda r: r["route"] == "TRIL_PROG_IR_CODE_ATOMS" and r.get("verified") is True),
        ("T8_learn_this_regression", "learn this: Project Wall-E runs natively on a GTX 1060 6GB GPU.", lambda r: r["route"] == "ACADEMY_LEARN_THIS" and r["verdict"] == "LEARNED"),
        ("T9_recall_regression", "Does Project Wall-E run on a GTX 1060?", lambda r: r["route"] == "ACADEMY_MEMORY_HLR" and r["verdict"] in ("YES", ["YES"])),
        ("T10_goal_research_antigravity", "I want to build an anti gravity engine. what do I need for this?", lambda r: r["route"] == "GOAL_RESEARCH_ALIEN_SPACE" and (("brave_web" in r.get("providers_used", [])) if has_brave else True)),
    ]

    print(f"\n=== NEXUS-055 FOCUSED STRESS & REGRESSION SUITE (10 TESTS | BRAVE_API_KEY={'SET' if has_brave else 'UNSET'}) ===", flush=True)
    ok_count = 0
    results = []
    for tid, prompt, check in tests:
        res = tril.handle_turn(prompt, allow_web=True)
        passed = bool(check(res))
        ok_count += int(passed)
        results.append({"id": tid, "route": res.get("route"), "verdict": res.get("verdict"), "passed": passed})
        print(f"  [{'PASS' if passed else 'FAIL'}] {tid} ({res.get('elapsed_seconds')}s) | route={res.get('route')} | verdict={str(res.get('verdict'))[:55]}", flush=True)

    summary = {
        "version": "NEXUS-055-STRUCTURED-DATA-AND-WORKING-MEMORY",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "brave_api_configured": has_brave,
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {n: file_hash(ROOT / n) for n in ("nexus055_data_binder.py", "nexus055_chat.py")},
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-055 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-055-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-055 (Structured Data + Working Memory + NL DAG + Capacity ProgIR + Alien-Space + 1-Bit HLR)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"
    tril = UnifiedTRIL055(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        profile_path=test_profiles if args.test else live_profiles,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_055(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        tril.profile_store = insp51.ProjectProfileStore(live_profiles)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
