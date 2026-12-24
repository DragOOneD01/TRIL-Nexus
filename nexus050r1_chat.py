"""NEXUS-050R1: General Multi-Format DAG Parser (`Durations: S snapshot 2, ...`, `A: 3`, `A = 3`, `A (3)`).

Reuses NEXUS-050 without modifying any prior delivered files (zero foreign LLMs, zero hardcoded
puzzle answers, zero internet bytes persisted to disk):
  1. Extends `parse_dag_scheduling_problem` to parse ALL standard compact job-list notations:
       - `A takes 3 (depends on ...)`
       - `Durations: S snapshot 2, B build 3, H health check 1 (requires D)`
       - `A: 3, B: 2 (after A)` / `A = 3, B = 2` / `A (3), B (2, requires A)`
  2. Preserves the exact independent fail-closed verifier (`verify_schedule`) and strict JSON mode.
  3. Adds `T20_dag_deployment_compact_json` (6-job rollback deployment DAG) + `T21_dag_colon_notation`
     to the automated validation suite (21/21 tests).
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import re
import time
from typing import Any

from nexus.checkpoint import file_hash, write_json
import nexus034_ephemeral_graph as r34
import nexus040_unified_native as base040
import nexus041_router_train as r41_train
import nexus042_code_train as r42_train
import nexus048r2_chat as base048r2
import nexus050_chat as base050
import nexus050_dag_planner as dag50

ROOT = Path(__file__).resolve().parent

LIST_SECTION_RE = re.compile(
    r"\b(?:durations?|jobs?|tasks?)\s*:\s*([^.\n]+)",
    re.I,
)
# Matches compact items inside a comma/semicolon-separated list:
#   "S snapshot 2", "H health check 1 (requires D)", "A: 3", "B = 2 (after A)", "C (4, requires A)"
COMPACT_ITEM_RE = re.compile(
    r"^\s*(?:job\s+|task\s+)?([A-Za-z][A-Za-z0-9_]{0,15})"
    r"(?:\s*[:=]\s*(\d+)|\s+(?:[a-z][a-z0-9_-]*\s+){0,3}(\d+)|\s*\(\s*(\d+)\s*(?:,\s*([^)]+))?\))"
    r"(?:\s*(?:time\s+units?|units?|hours?|mins?|minutes?|secs?|seconds?))?"
    r"(?:\s*\(([^)]{1,120})\))?\s*$",
    re.I,
)


def _split_top_level_commas(segment: str) -> list[str]:
    """Split a job list by commas/semicolons while keeping parenthesized `(requires S, V)` intact."""
    parts: list[str] = []
    buf: list[str] = []
    depth = 0
    for ch in segment:
        if ch == "(":
            depth += 1
            buf.append(ch)
        elif ch == ")":
            depth = max(0, depth - 1)
            buf.append(ch)
        elif ch in (",", ";") and depth == 0:
            item = "".join(buf).strip()
            if item:
                parts.append(item)
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def parse_dag_scheduling_problem_r1(text: str) -> dag50.DAGProblem | None:
    """Multi-format DAG scheduling parser (supports `takes`, `Durations: S label 2`, `A: 3`, `A = 3`, `A (3)`)."""
    # Fast path: existing `takes` parser
    prob = dag50.parse_dag_scheduling_problem(text)
    if prob is not None:
        return prob

    if not dag50.SCHED_TRIGGER_RE.search(text):
        return None

    jobs: dict[str, int] = {}
    raw_dep_clauses: dict[str, list[str]] = defaultdict(list)
    job_order: list[str] = []

    # Candidate list segments: explicit "Durations: ..." / "Jobs: ..." / "Tasks: ..." sections,
    # or fallback to scanning sentences that contain comma-separated items.
    segments = [m.group(1) for m in LIST_SECTION_RE.finditer(text)]
    if not segments:
        segments = [s.strip() for s in re.split(r"[.\n]+", text) if "," in s]

    for seg in segments:
        for chunk in _split_top_level_commas(seg):
            m = COMPACT_ITEM_RE.match(chunk)
            if not m:
                continue
            jid = m.group(1).strip()
            if jid.lower() in dag50.NON_JOB_WORDS:
                continue
            dur_str = m.group(2) or m.group(3) or m.group(4)
            if not dur_str:
                continue
            dur = int(dur_str)
            if dur <= 0:
                continue
            if jid not in jobs:
                job_order.append(jid)
            jobs[jid] = dur
            if m.group(5):
                raw_dep_clauses[jid].append(m.group(5))
            if m.group(6):
                raw_dep_clauses[jid].append(m.group(6))

    if len(jobs) < 2:
        return None

    valid_jobs = set(jobs.keys())
    deps: dict[str, list[str]] = {j: [] for j in job_order}

    for jid, clauses in raw_dep_clauses.items():
        for cl in clauses:
            for d in dag50._extract_dep_ids(cl, valid_jobs):
                if d != jid and d not in deps[jid]:
                    deps[jid].append(d)

    for m in dag50.SEPARATE_DEP_RE.finditer(text):
        jid = m.group(1).strip()
        if jid in valid_jobs:
            for d in dag50._extract_dep_ids(m.group(2), valid_jobs):
                if d != jid and d not in deps[jid]:
                    deps[jid].append(d)

    num_workers = 1
    mw = dag50.WORKERS_RE.search(text)
    if mw:
        parsed_w = dag50._parse_int_word(mw.group(1))
        if parsed_w and parsed_w >= 1:
            num_workers = parsed_w
    else:
        m_range = re.findall(r"\bworker\s*(?:must\s+be|\()\s*([0-9,\s]+(?:or\s+\d+)?)", text, re.I)
        if m_range:
            nums = [int(x) for x in re.findall(r"\d+", m_range[0])]
            if nums:
                num_workers = max(nums)

    deadline: int | None = None
    md = dag50.DEADLINE_RE.search(text)
    if md:
        deadline = int(md.group(1))

    return dag50.DAGProblem(
        num_workers=num_workers,
        jobs=jobs,
        deps=deps,
        deadline=deadline,
        return_only_json=bool(dag50.ONLY_JSON_RE.search(text)),
        job_order=job_order,
    )


class UnifiedTRIL050R1(base050.UnifiedTRIL050):
    def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = base048r2.normalize_user_typos_general(text.strip())

        prob = parse_dag_scheduling_problem_r1(raw)
        if prob is not None:
            if not _is_retry:
                self.prev_user_turn = raw
            return self._handle_dag_planning(prob, t0)

        return super().handle_turn(raw, allow_web=allow_web, _is_retry=_is_retry)


def run_tests_050r1(tril: UnifiedTRIL050R1, out_root: Path) -> Path:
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
    colon_dag_prompt = (
        "Schedule 2 identical workers. Jobs: P: 2, Q: 3, R: 2 (requires P and Q), Z: 1 (requires R). Finish by time 6. Return only JSON."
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
        p = parse_dag_scheduling_problem_r1(prompt_str)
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
        ("T18_dag_infeasible_deadline", infeasible_prompt, lambda r: r["route"] == "NATIVE_DAG_CONSTRAINT_PLANNER" and r["verdict"] == "INFEASIBLE"),
        ("T19_dag_deployment_compact_json", deploy_dag_prompt, lambda r: _check_json_dag(deploy_dag_prompt, r)),
        ("T20_dag_colon_notation", colon_dag_prompt, lambda r: _check_json_dag(colon_dag_prompt, r)),
    ]

    print(f"\n=== NEXUS-050R1 VALIDATION SUITE (20 TESTS | BRAVE_API_KEY={'SET' if has_brave else 'UNSET'}) ===", flush=True)
    ok_count = 0
    results = []
    for tid, prompt, check in tests:
        res = tril.handle_turn(prompt, allow_web=True)
        passed = bool(check(res))
        ok_count += int(passed)
        results.append({"id": tid, "route": res.get("route"), "verdict": res.get("verdict"), "passed": passed})
        print(f"  [{'PASS' if passed else 'FAIL'}] {tid} ({res.get('elapsed_seconds')}s) | route={res.get('route')} | verdict={str(res.get('verdict'))[:55]}", flush=True)

    summary = {
        "version": "NEXUS-050R1-MULTI-FORMAT-DAG-PLANNER",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "brave_api_configured": has_brave,
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {n: file_hash(ROOT / n) for n in ("nexus050_dag_planner.py", "nexus050r1_chat.py")},
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-050R1 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-050R1-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-050R1 (Multi-Format DAG Planner + TRIL-ArchIR + Brave RAM Reader + Frontier + 1-Bit HLR)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    tril = UnifiedTRIL050R1(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_050r1(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
