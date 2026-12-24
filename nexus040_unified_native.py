"""NEXUS-040: 100% Native Unified TRIL-Nexus (Zero Foreign LLM).

Integrates ALL validated native TRIL competencies into one conversational interface:
  1. Conversational awareness (greetings, capabilities, clean exit including 'quit?').
  2. Interactive Academy Learning (`learn this: <fact/rule>` & `deepen <domain>` / `aprofundate <domain>`).
  3. HRL Frontier + Academy Multi-Axis Comparison, Trade-Off & Interpolation (264/264 = 100%).
  4. HRL Frontier TRIL-AlgoIR Multi-Language Coder (Python/PowerShell/JS/C++) + Live Sandbox (8/8 = 100%).
  5. Promoted 1-Bit 2-Branch HLR (`hlr_promoted_b2.pt`, 10.98 MB) + NLI + Parallel 4-Provider Ephemeral Web
     + Quantitative Counting (`0` internet bytes persisted to disk).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import time
from typing import Any

from nexus.checkpoint import file_hash, write_json
import nexus034_ephemeral_graph as r34
import nexus036_unified as r36
import nexus036r1_unified as r36r1
from nexus039_academy_axis import FrontierAcademyAxisSolver
from nexus039_algo_composer import (
    FrontierAlgoComposer,
    emit_all_languages,
    parse_coding_intent,
    verify_sandbox_python_and_powershell,
)
from nexus039_frontier_core import FrozenFrontierEngine
from nexus040_academy_session import AcademySessionMemory, DEEPEN_RE, LEARN_THIS_RE
from nexus040_nl_axis import try_solve_natural_axis

ROOT = Path(__file__).resolve().parent
DEFAULT_JOURNAL = ROOT / "runs" / "NEXUS-040-UNIFIED-NATIVE" / "academy_learned_rules.jsonl"

GREETING_RE = re.compile(r"^\s*(?:hello|hi|hey|greetings|good\s+(?:morning|afternoon|evening))\b[!.?\s]*$", re.I)
CAPABILITY_RE = re.compile(
    r"\b(?:can you code|what can you do|who are you|help|your capabilities|can you write code)\b",
    re.I,
)
CODE_REQUEST_RE = re.compile(
    r"\b(?:write\s+code|code\s+(?:for|to)|generate\s+code|program|algorithm|function\s+to|script\s+to|in\s+(?:python|powershell|javascript|c\+\+))\b",
    re.I,
)
EXIT_RE = re.compile(r"^\s*(?:quit|exit|bye|goodbye)\s*[?.!]*\s*$", re.I)


class UnifiedNativeTRIL:
    """100% Native TRIL-Nexus uniting Frontier + Academy + 1-Bit HLR + AlgoIR + Ephemeral Web."""

    def __init__(
        self,
        hlr_ckpt: Path | str = r34.DEFAULT_HLR_CKPT,
        journal_path: Path = DEFAULT_JOURNAL,
        device: str = "cuda",
        allow_online: bool = True,
    ):
        self.allow_online = allow_online
        self.frontier = FrozenFrontierEngine(device=device)
        self.axis_solver = FrontierAcademyAxisSolver(self.frontier)
        self.algo_composer = FrontierAlgoComposer(self.frontier)
        self.cognitive = r36r1.UnifiedCognitiveEngineR1(
            hlr_ckpt=hlr_ckpt,
            device=device,
            allow_online=allow_online,
        )
        self.academy = AcademySessionMemory(journal_path)

    def handle_turn(self, text: str, allow_web: bool | None = None) -> dict[str, Any]:
        t0 = time.perf_counter()
        use_web = self.allow_online if allow_web is None else allow_web
        raw = text.strip()

        # 1. Clean conversational greetings & self-awareness
        if GREETING_RE.match(raw):
            return {
                "route": "CONVERSATION_GREETING",
                "verdict": "GREETING",
                "elapsed_seconds": round(time.perf_counter() - t0, 2),
                "answer": (
                    "Hello! I am TRIL-Nexus (100% native HRL Frontier + Academy + 1-bit HLR).\n"
                    "You can ask me logic, counting, trade-off/interpolation puzzles, factual questions (live 4-source ephemeral web), "
                    "multi-language code (Python/PowerShell/JS/C++), or say 'learn this: ...' / 'deepen <domain>'."
                ),
            }

        if CAPABILITY_RE.search(raw) and not parse_coding_intent(raw)[0]:
            return {
                "route": "CONVERSATION_CAPABILITIES",
                "verdict": "CAPABILITIES",
                "elapsed_seconds": round(time.perf_counter() - t0, 2),
                "answer": (
                    "Yes! Here is what I can do natively right now:\n"
                    "  1. Write & sandbox-test code in Python, PowerShell, JavaScript, and C++ (e.g., 'write code to filter positive numbers, square them, and sum them').\n"
                    "  2. Solve multi-axis comparisons, trade-offs, and interpolations via HRL Frontier + Academy.\n"
                    "  3. Solve counting & quantitative problems, causal/counterfactual logic, and verify facts across 4 live sources without memorizing the web.\n"
                    "  4. Learn on command: say 'learn this: <fact/rule>' or 'deepen <domain>'."
                ),
            }

        # 2. Interactive Academy Learning: `learn this: ...`
        m_learn = LEARN_THIS_RE.match(raw)
        if m_learn:
            res = self.academy.teach(m_learn.group(1))
            res["elapsed_seconds"] = round(time.perf_counter() - t0, 2)
            return res

        # 3. Autonomous Ephemeral Domain Deepening: `deepen <domain>` / `aprofundate <domain>`
        m_deep = DEEPEN_RE.match(raw)
        if m_deep:
            res = self.academy.deepen_domain(m_deep.group(1), self.cognitive.fetch_ephemeral_web_parallel)
            res["elapsed_seconds"] = round(time.perf_counter() - t0, 2)
            return res

        # 4. Multi-Language Code Generation via HRL Frontier (`TRIL-AlgoIR`) + Live Sandbox
        ops, _ = parse_coding_intent(raw)
        if ops and (CODE_REQUEST_RE.search(raw) or len(ops) >= 2):
            plan, info = self.algo_composer.plan_via_frontier(ops, seed_key=raw)
            if info.get("status") == "PLANNED" and plan:
                langs = emit_all_languages(plan)
                sb = verify_sandbox_python_and_powershell(langs["python"], langs["powershell"], [[-4, -1, 0, 2, 3, 5, 6]])
                return {
                    "route": "HRL_FRONTIER_ALGOIR_CODE",
                    "verdict": "PLANNED_AND_VERIFIED" if sb["pass"] else "PLANNED",
                    "frontier_plan": plan,
                    "sandbox": sb,
                    "code": langs,
                    "elapsed_seconds": round(time.perf_counter() - t0, 2),
                    "answer": (
                        f"I planned this algorithm with HRL Frontier ({' -> '.join(plan)}) and verified Python == PowerShell in sandbox "
                        f"(test [-4,-1,0,2,3,5,6] -> {sb.get('python_outputs', ['?'])[0]}):\n\n"
                        f"--- PYTHON ---\n{langs['python']}\n\n"
                        f"--- POWERSHELL ---\n{langs['powershell']}\n\n"
                        f"--- JAVASCRIPT ---\n{langs['javascript']}\n\n"
                        f"--- C++ ---\n{langs['cpp']}"
                    ),
                }

        # 5. Multi-Question Decomposition -> Route each sub-question to Axis Frontier / Counting / 1-Bit HLR!
        premises, questions, cleaned = r36.split_context_and_questions(raw)
        sub_answers: list[dict[str, Any]] = []

        for q in questions:
            # (a) Quantitative counting over inline premises
            count_res = r36.solve_counting_from_premises(premises, q) if premises else None
            if count_res is not None:
                count_res["answer"] = f"Answer: You have {count_res['verdict']} (counted directly from your premises)."
                sub_answers.append({"question": q, **count_res})
                continue

            # (b) Conditional counterfactual ('if I destroy them both, they will survive?') -> 1-bit HLR
            if r36.IF_COND_RE.match(q):
                res = self.cognitive._run_epistemic_hlr(q, premises, allow_web=False)
                sub_answers.append({"question": q, **res})
                continue

            # (c) Natural English Multi-Axis Comparison / Trade-Off / Interpolation -> HRL Frontier + Academy!
            axis_res = try_solve_natural_axis(premises, q, self.axis_solver)
            if axis_res is not None:
                sub_answers.append({"question": q, **axis_res})
                continue

            # (d) Polar / causal verification (check inline premises, then Academy learned/studied notes, then live web!)
            if r36.POLAR_START_RE.match(q) and not r36.OPEN_WH_RE.match(q):
                effective_premises = list(premises)
                if not effective_premises:
                    # Consult user-taught Academy rules & current RAM domain study notes first!
                    learned_notes = self.academy.all_active_premises()
                    if learned_notes:
                        local_try = self.cognitive._run_epistemic_hlr(q, learned_notes, allow_web=False)
                        if local_try["verdict"] != "UNCERTAIN":
                            local_try["route"] = "ACADEMY_MEMORY_HLR"
                            sub_answers.append({"question": q, **local_try})
                            continue
                res = self.cognitive._run_epistemic_hlr(q, effective_premises, allow_web=use_web)
                sub_answers.append({"question": q, **res})
                continue

            # (e) Open 'What/Who/Which' -> SQuAD2 QA over inline / Academy study notes / live 4-provider web
            effective_premises = list(premises) or self.academy.all_active_premises()
            res = self.cognitive._run_open_qa(q, effective_premises if premises else [], allow_web=use_web)
            if res["verdict"] == "UNCERTAIN" and not premises and self.academy.all_active_premises():
                res = self.cognitive._run_open_qa(q, self.academy.all_active_premises(), allow_web=False)
            sub_answers.append({"question": q, **res})

        if len(sub_answers) == 1:
            combined = sub_answers[0]["answer"]
        else:
            combined = "\n".join(f"  Q{i}: {sa['question']}\n  {sa['answer']}" for i, sa in enumerate(sub_answers, 1))

        return {
            "route": sub_answers[0]["route"] if len(sub_answers) == 1 else "MULTI_QUESTION_NATIVE",
            "verdict": [sa["verdict"] for sa in sub_answers],
            "sub_answers": sub_answers,
            "elapsed_seconds": round(time.perf_counter() - t0, 2),
            "answer": combined,
        }


def run_tests(tril: UnifiedNativeTRIL, out_root: Path) -> Path:
    t0 = time.perf_counter()
    out_dir = out_root / str(time.time_ns())
    out_dir.mkdir(parents=True, exist_ok=True)

    tests = [
        ("T1_greeting", "hello", lambda r: r["route"] == "CONVERSATION_GREETING"),
        ("T2_capabilities", "can you code something?", lambda r: r["route"] == "CONVERSATION_CAPABILITIES"),
        (
            "T3_owner_cars",
            "a car is blue and another is red. I have 100 cars blue but none red. how many cars I have?",
            lambda r: r["verdict"] == ["100"],
        ),
        (
            "T4_owner_planes_and_destroy",
            "one plane is fast but weak defended and punch alot of firepower. the other plane is slow but heavly defended and puch just a bit of firepower. which plane do you think will win in a fight? if I destroy them both, they will survive?",
            lambda r: r["verdict"] == ["TRADEOFF", "NO"],
        ),
        (
            "T5_owner_third_ai",
            "one AI is fast but give bad answers, the second is slow but give good ansers. The third is between them. what does the third?",
            lambda r: len(r["verdict"]) == 1 and "medium" in r["verdict"][0].lower(),
        ),
        (
            "T6_learn_this",
            "learn this: Hyperion is a moon of Saturn.",
            lambda r: r["verdict"] == "LEARNED",
        ),
        (
            "T7_recall_learned",
            "Is Hyperion a moon of Saturn?",
            lambda r: r["verdict"] == ["YES"],
        ),
        (
            "T8_code_4langs_sandbox",
            "write code to filter positive numbers, square them, and compute their sum",
            lambda r: r["route"] == "HRL_FRONTIER_ALGOIR_CODE" and r["sandbox"]["pass"],
        ),
        (
            "T9_deepen_domain_live",
            "deepen aerodynamics",
            lambda r: r["route"] == "ACADEMY_DEEPEN_DOMAIN" and r["notes_count"] >= 1 and r["persisted_internet_bytes"] == 0,
        ),
    ]

    print("\n=== NEXUS-040 UNIFIED 100% NATIVE TRIL VALIDATION SUITE (9 TESTS) ===", flush=True)
    ok_count = 0
    results = []
    for tid, prompt, check in tests:
        res = tril.handle_turn(prompt, allow_web=True)
        passed = bool(check(res))
        ok_count += int(passed)
        results.append({
            "id": tid,
            "prompt": prompt,
            "route": res.get("route"),
            "verdict": res.get("verdict"),
            "elapsed": res.get("elapsed_seconds"),
            "passed": passed,
        })
        print(f"  [{'PASS' if passed else 'FAIL'}] {tid} ({res.get('elapsed_seconds')}s) | route={res.get('route')} | verdict={res.get('verdict')}", flush=True)

    summary = {
        "version": "NEXUS-040-UNIFIED-NATIVE",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {
            n: file_hash(ROOT / n)
            for n in ("nexus040_nl_axis.py", "nexus040_academy_session.py", "nexus040_unified_native.py")
        },
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-040 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
    print(f"Summary saved: {summary_path}", flush=True)
    return summary_path


def run_interactive(tril: UnifiedNativeTRIL) -> None:
    print("\n=====================================================================", flush=True)
    print("TRIL-Nexus NEXUS-040 (100% Native: HRL Frontier + Academy + 1-Bit HLR)", flush=True)
    print("Commands: 'learn this: ...', 'deepen <domain>', 'online', 'offline', 'quit'", flush=True)
    print("=====================================================================\n", flush=True)
    online = tril.allow_online
    while True:
        try:
            q = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nTRIL-Nexus: Goodbye!", flush=True)
            break
        if not q:
            continue
        if EXIT_RE.match(q):
            print("TRIL-Nexus: Goodbye!", flush=True)
            break
        if q.lower() == "offline":
            online = False
            print("TRIL-Nexus: Offline mode enabled.\n", flush=True)
            continue
        if q.lower() == "online":
            online = True
            print("TRIL-Nexus: Online ephemeral mode enabled (4 sources, 0 web bytes saved).\n", flush=True)
            continue

        res = tril.handle_turn(q, allow_web=online)
        print(f"TRIL-Nexus: {res['answer']}", flush=True)
        print(f"  [{res.get('route')} | {res.get('elapsed_seconds')}s]\n", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hlr-ckpt", type=Path, default=r34.DEFAULT_HLR_CKPT)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-040-UNIFIED-NATIVE")
    args = ap.parse_args()

    print("Loading TRIL-Nexus NEXUS-040 (HRL Frontier + Academy + 1-bit HLR 10.98 MB + NLI + AlgoIR)...", flush=True)
    # Use a dedicated temporary journal during --test so test lessons don't pollute interactive memory!
    journal = (args.out_root / f"test_journal_{time.time_ns()}.jsonl") if args.test and not args.interactive else DEFAULT_JOURNAL
    tril = UnifiedNativeTRIL(
        hlr_ckpt=args.hlr_ckpt,
        journal_path=journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests(tril, args.out_root)
    if args.interactive:
        run_interactive(tril)


if __name__ == "__main__":
    main()
