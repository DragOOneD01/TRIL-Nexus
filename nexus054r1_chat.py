"""NEXUS-054R1: Fixes Goal-Research Routing (`I want to build X. what do I need?`) + Open-WH-After-But Guard + Integrated Alien-Space Atoms.

Reuses NEXUS-054 without modifying any prior delivered files (zero foreign LLMs, zero hardcoded
answers, zero internet bytes persisted to disk):
  1. Prevents `EXTRACTIVE_QA_OFFLINE` from hijacking user-goal research questions (`I want to build
     <X>. what do I need / what domains do I need?`) by extracting `<X>` as a research goal and
     answering with BOTH grounded required domains/technologies (Brave + RAM Page Reader + GPU
     Neural Ranker) AND Top-2 `TRIL Alien-Space` Idea Atom combinations (high Coherence, low Cliché)
     using the same in-RAM passages (zero extra API calls!).
  2. Prevents `EPISTEMIC_HLR` (Yes/No verifier) from hijacking sentences that contain an open
     WH-question after 'but' (`I know ..., but what domains do I need?`).
  3. Adds general typo tolerance (`domein(s) -> domain(s)`) and `T26`/`T27` to the 27-test suite.
"""
from __future__ import annotations

import argparse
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
import nexus047r1_chat as base047r1
import nexus048r1_chat as base048r1
import nexus048r2_chat as base048r2
import nexus048r3_chat as base048r3
import nexus049r1_chat as base049r1
import nexus050_dag_planner as dag50
import nexus050r1_chat as base050r1
import nexus051_project_inspector as insp51
import nexus054_alien_sampler as alien54
import nexus054_chat as base054

ROOT = Path(__file__).resolve().parent

EXTRA_TYPOS_54R1 = (
    (r"\bdomeins\b", "domains"),
    (r"\bdomein\b", "domain"),
    (r"\bengien\b", "engine"),
    (r"\bfisics\b", "physics"),
)

GOAL_BUILD_RE = re.compile(
    r"\b(?:i\s+want\s+to|i\s+would\s+like\s+to|if\s+i\s+want\s+to)\s+"
    r"(?:build|create|make|develop|invent|construct)\s+(?:an\s+|a\s+|my\s+)?([^.?!,;]+)",
    re.I,
)
GOAL_NEED_Q_RE = re.compile(
    r"\b(?:what\s+(?:do\s+i\s+need|domains?|fields?|skills?|technologies?|science|physics|knowledge|steps?)|"
    r"which\s+(?:domains?|fields?|skills?|technologies?)|how\s+do\s+i\s+(?:start|begin))\b",
    re.I,
)
OPEN_WH_RE = re.compile(r"\b(?:what|which|how|where|why)\s+[a-z0-9\s,'-]{3,}\?", re.I)
CODE_EXCLUSION_RE = re.compile(r"\b(?:c\+\+|python|javascript|powershell|function|class|pseudo[\s-]?code|code)\b", re.I)


def _fix_typos_54r1(raw: str) -> str:
    s = base048r2.normalize_user_typos_general(raw.strip())
    for pat, rep in EXTRA_TYPOS_54R1:
        s = re.sub(pat, rep, s, flags=re.I)
    return s


class UnifiedTRIL054R1(base054.UnifiedTRIL054):
    def _handle_goal_research_with_alien(self, raw: str, goal_topic: str, t0: float, use_web: bool) -> dict[str, Any]:
        search_q = f"{goal_topic} required scientific domains engineering technologies"
        if not use_web:
            return {
                "route": "GOAL_RESEARCH_ALIEN_SPACE",
                "verdict": "OFFLINE",
                "search_query": search_q,
                "elapsed_seconds": round(time.perf_counter() - t0, 2),
                "answer": f"Offline mode is active — cannot research required domains for '{goal_topic}' right now.",
            }

        web_items, _ = self._safe_parallel_fetch_brave([search_q])
        providers_used = sorted({it["provider"] for it in web_items})
        brave_items = [it for it in web_items if it.get("provider") == "brave_web" and it.get("text")]
        chosen = brave_items if len(brave_items) >= 3 else web_items

        top_urls = [it.get("url", "") for it in chosen if it.get("url")]
        page_docs = base048r3.fetch_safe_pages_parallel_r3(top_urls, max_pages=4, timeout_sec=2.6)
        pages_read = len({p["domain"] for p in page_docs})

        candidates: list[dict[str, Any]] = list(page_docs)
        for it in chosen[:8]:
            txt = (it.get("text") or "").strip()
            title = (it.get("title") or "").strip()
            if title and txt.lower().startswith(title.lower()):
                txt = txt[len(title):].lstrip(" .:-—")
            if len(txt) >= 35:
                candidates.append({
                    "text": txt[:310],
                    "domain": base047r1._domain_of(it.get("url", "")) or it.get("provider", "web"),
                    "url": it.get("url", ""),
                    "structured": False,
                    "from_page": False,
                })

        bullets, sources = self._rank_passages_neural_r3(search_q, candidates, max_bullets=4)

        # Reuse the exact same RAM passages to compute Top-2 TRIL Alien-Space combinations (0 extra API calls!)
        atoms = alien54._extract_idea_atoms(candidates, max_atoms=12)
        alien_lines: list[str] = []
        if len(atoms) >= 2:
            pairs = []
            for i in range(len(atoms)):
                for j in range(i + 1, len(atoms)):
                    a, b = atoms[i], atoms[j]
                    avail = min(1.0, (0.55 if a["domain"] == b["domain"] else 0.0) + 0.85 * base048r1._jaccard_tokens(a["text"], b["text"]))
                    pairs.append((a, b, avail))
            pairs.sort(key=lambda x: x[2])
            cand_pairs = pairs[:20]
            premises = [f"Atom A: {a['text']} Atom B: {b['text']}" for a, b, _ in cand_pairs]
            hyp = f"Combining Atom A and Atom B suggests a coherent research direction for {goal_topic}."
            nli_sc = self.cognitive.nli_verifier.score_nli(premises, hyp)
            scored = []
            for (a, b, avail), sc in zip(cand_pairs, nli_sc):
                coh = round(max(0.0, float(sc["entailment"]) + 0.35 * float(sc["neutral"]) - 0.85 * float(sc["contradiction"])), 3)
                al = round(coh - 0.65 * avail, 3)
                scored.append((al, coh, round(avail, 3), a, b))
            scored.sort(key=lambda x: x[0], reverse=True)
            for idx, (al, coh, av, a, b) in enumerate(scored[:2], 1):
                alien_lines.append(
                    f"  {idx}. [Alien={al:+.2f} | Coherence={coh:.2f} | Cliché={av:.2f}]\n"
                    f"     • [{a['domain']}]: {a['text']}\n"
                    f"     • [{b['domain']}]: {b['text']}"
                )

        bullet_str = "\n".join(f"  • {sent} [{dom}]" for sent, dom in bullets) if bullets else "  • (No clear public breakdown retrieved.)"
        src_str = "\n".join(f"  [{i}] {s}" for i, s in enumerate(sources[:4], 1))
        alien_block = (
            "\nTRIL Alien-Space (Coherent, Low-Cliché Cross-Domain Combinations):\n" + "\n".join(alien_lines)
            if alien_lines else ""
        )

        ans = (
            f"[Goal Research + TRIL Alien-Space | query=\"{search_q}\" | pages read in RAM: {pages_read}]\n"
            f"Required domains & engineering reality (0 bytes saved to disk):\n{bullet_str}"
            f"{alien_block}\n"
            f"Sources:\n{src_str}"
        )
        return {
            "route": "GOAL_RESEARCH_ALIEN_SPACE",
            "verdict": f"RESEARCHED_{goal_topic[:30].upper()}",
            "search_query": search_q,
            "pages_read_in_ram": pages_read,
            "providers_used": providers_used,
            "ephemeral_memory_cleared": True,
            "elapsed_seconds": round(time.perf_counter() - t0, 2),
            "answer": ans,
        }

    def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = _fix_typos_54r1(text)
        use_web = self.allow_online if allow_web is None else allow_web

        # 1. User-Goal Research ('I want to build an anti gravity engine. what do I need for this?')
        # Must NEVER be hijacked by EXTRACTIVE_QA_OFFLINE highlighting the user's own first sentence!
        m_goal = GOAL_BUILD_RE.search(raw)
        if m_goal and GOAL_NEED_Q_RE.search(raw) and not CODE_EXCLUSION_RE.search(raw):
            goal_topic = m_goal.group(1).strip(" .?!,;")
            if len(goal_topic) >= 3:
                if not _is_retry:
                    self.prev_user_turn = raw
                return self._handle_goal_research_with_alien(raw, goal_topic, t0, use_web=use_web)

        res = super().handle_turn(raw, allow_web=use_web, _is_retry=_is_retry)

        # 2. Guard: NEVER let EXTRACTIVE_QA_OFFLINE or EPISTEMIC_HLR (Yes/No) hijack an open WH-question!
        # Example: "I know I need an anti gravity engine but what domains do I need?"
        if use_web and res.get("route") in ("EXTRACTIVE_QA_OFFLINE", "EPISTEMIC_HLR") and OPEN_WH_RE.search(raw):
            # Strip leading "I know I need ... but" so Brave gets a crisp query!
            cleaned_q = re.sub(r"^\s*i\s+know\s+[^?.!]+?\bbut\s+", "", raw, flags=re.I)
            if len(cleaned_q.split()) < 6 and self.prev_user_turn:
                cleaned_q = f"{self.prev_user_turn} {cleaned_q}"
            return self._escalate_to_public_web(cleaned_q, t0)

        return res


def run_tests_054r1(tril: UnifiedTRIL054R1, out_root: Path) -> Path:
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
        ("T23_prog_ir_owner_10_objects_obstacle", "write a function in C++ which take 10 objects from A to B. Between A and B is and obstacle which can pe passed so must pass this obstacle", lambda r: r["route"] == "TRIL_PROG_IR_CODE_ATOMS" and r.get("verified") is True and "PASS_OVER" in r.get("answer", "")),
        ("T24_prog_ir_unseen_drones_impassable_detour", "write a C++ function to move 25 drones from Base to Target where the obstacle cannot be passed and must go around", lambda r: r["route"] == "TRIL_PROG_IR_CODE_ATOMS" and r.get("verified") is True and "DETOUR_AROUND" in r.get("answer", "")),
        ("T25_alien_space_vst3_ideation", "alien ideas for VST3 audio synthesis plugin", lambda r: r["route"] == "TRIL_ALIEN_SPACE_SAMPLER" and "SAMPLED_" in str(r.get("verdict", ""))),
        (
            "T26_goal_research_antigravity",
            "I want to build an anti gravity engine. what do I need for this?",
            lambda r: r["route"] == "GOAL_RESEARCH_ALIEN_SPACE" and "anti gravity engine" in r.get("search_query", "").lower(),
        ),
        (
            "T27_open_wh_after_but",
            "I know I need an anti gravity engine but what domeins do I need?",
            lambda r: r["route"] == "EPISTEMIC_WEB_ESCALATION" and "domains" in r.get("search_query", "").lower(),
        ),
    ]

    print(f"\n=== NEXUS-054R1 VALIDATION SUITE (27 TESTS | BRAVE_API_KEY={'SET' if has_brave else 'UNSET'}) ===", flush=True)
    ok_count = 0
    results = []
    for tid, prompt, check in tests:
        res = tril.handle_turn(prompt, allow_web=True)
        passed = bool(check(res))
        ok_count += int(passed)
        results.append({"id": tid, "route": res.get("route"), "verdict": res.get("verdict"), "passed": passed})
        print(f"  [{'PASS' if passed else 'FAIL'}] {tid} ({res.get('elapsed_seconds')}s) | route={res.get('route')} | verdict={str(res.get('verdict'))[:55]}", flush=True)

    summary = {
        "version": "NEXUS-054R1-GOAL-RESEARCH-AND-ALIEN-SPACE",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "brave_api_configured": has_brave,
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {n: file_hash(ROOT / n) for n in ("nexus054_chat.py", "nexus054r1_chat.py")},
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-054R1 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-054R1-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-054R1 (Goal-Research + Alien-Space + TRIL-ProgIR + Dialectical Philosophy + DAG + 1-Bit HLR)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"
    tril = UnifiedTRIL054R1(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        profile_path=test_profiles if args.test else live_profiles,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_054r1(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        tril.profile_store = insp51.ProjectProfileStore(live_profiles)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
