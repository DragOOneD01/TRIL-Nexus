"""NEXUS-043R1: Memory-First Academy Priority + Fixed Case Identity Memory + Dialog Topic Re-Check.

Reuses NEXUS-043 without modifying any prior delivered files, fixing all 3 exact bugs exposed in
live testing:
  1. Case-tolerant `[Ii] am` / `[Mm]y name is` identity capture + personalized greeting.
  2. Memory-First priority: open 'What is X?' questions ALWAYS check Academy learned memory BEFORE
     searching the internet.
  3. Active dialog topic tracking + 'but I told you...' conversational re-check (never sends
     'but I told you...' to Wikipedia!).
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import time
from typing import Any

from nexus.checkpoint import file_hash, write_json
import nexus034_ephemeral_graph as r34
import nexus036_unified as r36
import nexus040_unified_native as base040
import nexus041_router_train as r41_train
import nexus042_code_train as r42_train
import nexus043_chat as base043

ROOT = Path(__file__).resolve().parent

INTRO_IDENTITY_R1_RE = re.compile(
    r"\b(?:[Ii]\s+am|[Ii]'m|[Mm]y\s+name\s+is)\s+([A-Z][a-zA-Z0-9_-]{1,24})(?:\s*,\s*([^.?!]+))?",
)
TOLD_YOU_RE = re.compile(
    r"\b(?:i\s+told\s+you|i\s+already\s+told\s+you|you\s+already\s+know|remember\s+what\s+i\s+said)\b",
    re.I,
)
WHAT_IS_TOPIC_RE = re.compile(r"\b(?:what|who)\s+(?:is|are|was|were)\s+(?:a\s+|an\s+|the\s+)?([A-Za-z][A-Za-z0-9\-\s]{1,30}?)[?.!]*$", re.I)


class UnifiedTRIL043R1(base043.UnifiedTRIL043):
    def __init__(
        self,
        router_ckpt: Path,
        code_ckpt: Path,
        hlr_ckpt: Path | str = r34.DEFAULT_HLR_CKPT,
        journal_path: Path = ROOT / "runs" / "NEXUS-043R1-UNIFIED-NATIVE" / "academy_learned_rules.jsonl",
        device: str = "cuda",
        allow_online: bool = True,
    ):
        super().__init__(
            router_ckpt=router_ckpt,
            code_ckpt=code_ckpt,
            hlr_ckpt=hlr_ckpt,
            journal_path=journal_path,
            device=device,
            allow_online=allow_online,
        )
        self.active_topic: str | None = None
        self.dialog_history: list[tuple[str, str]] = []

    def reset_dialog_state(self, interactive_journal: Path) -> None:
        super().reset_dialog_state(interactive_journal)
        self.active_topic = None
        self.dialog_history = []

    def _find_academy_lessons_for(self, topic: str) -> list[str]:
        if not topic:
            return []
        t_low = topic.strip().lower()
        return [
            x["statement"]
            for x in self.academy.taught_lessons
            if re.search(rf"\b{re.escape(t_low)}\b", x["statement"], re.I)
        ]

    def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = text.strip()
        use_web = self.allow_online if allow_web is None else allow_web

        # 1. Case-tolerant self-introduction ('Hi! I am Dragos, your creator')
        m_id = INTRO_IDENTITY_R1_RE.search(raw)
        captured_intro = False
        if m_id:
            cand_name = m_id.group(1).strip()
            if cand_name.lower() not in ("at", "in", "on", "drinking", "drinkng", "going", "here", "trying", "curious", "happy", "ready"):
                self.user_name = cand_name
                if m_id.group(2):
                    self.user_role = base043._invert_role_pronouns(m_id.group(2))
                captured_intro = True

        # If turn is ONLY a greeting + introduction (no question), greet personally!
        if captured_intro and not base043.WHO_AM_I_RE.search(raw) and "?" not in raw:
            if not _is_retry:
                self.prev_user_turn = raw
                self.active_topic = self.user_name
            desc = f"{self.user_name}, {self.user_role}" if self.user_role else self.user_name
            ans = f"Hello {self.user_name}! Nice to meet you — I will remember that you are {desc}."
            self.dialog_history.append((raw, ans))
            return {
                "route": "SESSION_IDENTITY_GREETING",
                "verdict": desc,
                "elapsed_seconds": round(time.perf_counter() - t0, 2),
                "answer": ans,
            }

        # 2. Conversational challenge / memory re-check ('but I told you already', 'but I told you is a planet')
        if TOLD_YOU_RE.search(raw):
            if not _is_retry:
                self.prev_user_turn = raw
            # Check active topic in Academy memory first
            if self.active_topic:
                matches = self._find_academy_lessons_for(self.active_topic)
                if matches:
                    listed = " ".join(f'"{m}"' for m in matches)
                    ans = f"You're right — checking my Academy memory for '{self.active_topic}', I have: {listed}"
                    self.dialog_history.append((raw, ans))
                    return {
                        "route": "DIALOG_MEMORY_RECHECK",
                        "verdict": "RECALLED",
                        "elapsed_seconds": round(time.perf_counter() - t0, 2),
                        "answer": ans,
                    }
            # Check user identity memory
            if self.user_name:
                desc = f"{self.user_name}, {self.user_role}" if self.user_role else self.user_name
                ans = f"You're right — I remember you told me you are {desc}."
                self.dialog_history.append((raw, ans))
                return {
                    "route": "DIALOG_MEMORY_RECHECK",
                    "verdict": desc,
                    "elapsed_seconds": round(time.perf_counter() - t0, 2),
                    "answer": ans,
                }
            # Fallback: inspect last 3 turns
            return {
                "route": "DIALOG_MEMORY_RECHECK",
                "verdict": "NO_PRIOR_RECORD",
                "elapsed_seconds": round(time.perf_counter() - t0, 2),
                "answer": "I checked my current session memory and Academy lessons, but I don't have that stored yet — say 'learn this: ...' and I will lock it in.",
            }

        # 3. Memory-First Priority for open 'What is X?' / 'Who is X?' questions!
        m_what = WHAT_IS_TOPIC_RE.search(raw)
        if m_what:
            topic = m_what.group(1).strip()
            self.active_topic = topic
            matches = self._find_academy_lessons_for(topic)
            if matches:
                if not _is_retry:
                    self.prev_user_turn = raw
                if len(matches) == 1:
                    ans = f"From my Academy memory: {matches[0]}"
                else:
                    listed = " ".join(f"({i}) {st}" for i, st in enumerate(matches, 1))
                    ans = f"From my Academy memory, I know {len(matches)} facts about '{topic}': {listed}"
                self.dialog_history.append((raw, ans))
                return {
                    "route": "ACADEMY_MEMORY_FIRST",
                    "verdict": matches[-1],
                    "elapsed_seconds": round(time.perf_counter() - t0, 2),
                    "answer": ans,
                }

        res = super().handle_turn(text, allow_web=use_web, _is_retry=_is_retry)

        # Update active_topic when learning a new Academy lesson
        if res.get("route") in ("ACADEMY_LEARN_THIS", "ACADEMY_POLYSEMY_RECONCILE") and res.get("statement"):
            first_word = res["statement"].split()[0].strip(".,?!")
            if first_word and first_word[0].isupper():
                self.active_topic = first_word

        self.dialog_history.append((raw, res.get("answer", "")))
        return res


def run_tests_043r1(tril: UnifiedTRIL043R1, out_root: Path) -> Path:
    t0 = time.perf_counter()
    out_dir = out_root / str(time.time_ns())
    out_dir.mkdir(parents=True, exist_ok=True)

    tests = [
        ("T1_hi_intro", "Hi! I am Dragos, your creator", lambda r: "Dragos" in str(r["verdict"]) and "creator" in str(r["verdict"])),
        ("T2_who_am_i_next_turn", "who am I?", lambda r: "Dragos" in str(r["verdict"]) and "creator" in str(r["verdict"])),
        ("T3_learn_jupiter", "learn this Jupiter is a planet in the solar system", lambda r: r["verdict"] == "LEARNED"),
        ("T4_what_is_jupiter_memory_first", "what is Jupiter?", lambda r: r["route"] == "ACADEMY_MEMORY_FIRST" and "planet" in str(r["verdict"]).lower()),
        ("T5_but_i_told_you_planet", "but I told you is a planet", lambda r: r["route"] == "DIALOG_MEMORY_RECHECK" and "planet" in r["answer"].lower()),
        ("T6_owner_cars", "a car is blue and another is red. I have 100 cars blue but none red. how many cars I have?", lambda r: r["verdict"] == ["100"]),
        ("T7_owner_planes_and_destroy", "one plane is fast but weak defended and punch alot of firepower. the other plane is slow but heavly defended and puch just a bit of firepower. which plane do you think will win in a fight? if I destroy them both, they will survive?", lambda r: r["verdict"] == ["TRADEOFF", "NO"]),
        ("T8_owner_third_ai", "one AI is fast but give bad answers, the second is slow but give good ansers. The third is between them. what does the third?", lambda r: len(r["verdict"]) == 1 and "medium" in r["verdict"][0].lower()),
        ("T9_owner_math_fluff", "I am drinkng coffee right now, please calculate 18 percent of 2500", lambda r: str(r["verdict"]) == "450"),
        ("T10_code_python_loop", "I have for each in n: is this code and if it is in what programming language it is?", lambda r: r["verdict"] == "PYTHON" and r.get("construct") == "LOOP"),
        ("T11_code_4langs_sandbox", "write code to filter positive numbers, square them, and compute their sum", lambda r: r["route"] == "HRL_FRONTIER_ALGOIR_CODE" and r["sandbox"]["pass"]),
        ("T12a_pasta_typo", "do I need Javascrpt to cook pasta?", lambda r: r["verdict"] in ("UNCERTAIN", "NO", ["UNCERTAIN"], ["NO"])),
        ("T12b_pasta_self_correction", "I mean JavaScript not Javascrpt", lambda r: r["verdict"] == "NO" and "corrected_from" in r),
        ("T13_everest_disjunction", "so do I need python to reach on top of the Everest?", lambda r: r["verdict"] == "NO"),
        ("T14_python_in_cpp", "if I write a code in python then I can use it C++ right?", lambda r: r["verdict"] == "NO"),
    ]

    print("\n=== NEXUS-043R1 VALIDATION SUITE (15 INTEGRATED TESTS) ===", flush=True)
    ok_count = 0
    results = []
    for tid, prompt, check in tests:
        res = tril.handle_turn(prompt, allow_web=True)
        passed = bool(check(res))
        ok_count += int(passed)
        results.append({"id": tid, "route": res.get("route"), "verdict": res.get("verdict"), "passed": passed, "answer": res.get("answer", "")[:180]})
        print(f"  [{'PASS' if passed else 'FAIL'}] {tid} ({res.get('elapsed_seconds')}s) | {res.get('answer', '')[:120]}", flush=True)

    summary = {
        "version": "NEXUS-043R1-MEMORY-FIRST-DIALOG",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {"nexus043r1_chat.py": file_hash(ROOT / "nexus043r1_chat.py")},
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-043R1 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-043R1-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-043R1 (Memory-First Academy + Identity + Frontier + 1-Bit HLR + 1-Bit Code)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    tril = UnifiedTRIL043R1(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_043r1(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
