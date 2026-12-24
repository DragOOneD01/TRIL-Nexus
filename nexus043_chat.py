"""NEXUS-043: 100% Native Unified TRIL-Nexus (Identity Memory + Calibrated Frontier Disjunction + Academy Polysemy).

Reuses the trained 22/22 Neural Router, 20/20 1-Bit CodeAnalyzer042, HRL Frontier + Academy,
and 1-Bit 2-Branch HLR (`hlr_promoted_b2.pt`) without modifying any prior delivered files.
Adds:
  1. Session Identity Memory ('I am Dragos, your creator. Who am I?' -> 'You are Dragos, my creator.').
  2. Calibrated HRL Frontier Category Disjunction ('do I need JavaScript to cook pasta?' -> 'NO').
  3. Academy Multi-Fact / Polysemy Awareness ('but Europa is a continent on planet Earth' -> reconciles both facts).
  4. Cleaner code snippet extraction (strips 'check this code:' prefix).
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import time
from typing import Any

from nexus.checkpoint import file_hash, write_json
import nexus034_ephemeral_graph as r34
import nexus039_frontier_core as fc
import nexus040_unified_native as base040
import nexus041_category_frontier as cat41
import nexus041_router_train as r41_train
import nexus042_chat as base042
import nexus042_code_train as r42_train

ROOT = Path(__file__).resolve().parent

INTRO_IDENTITY_RE = re.compile(
    r"\b(?:i\s+am|i'm|my\s+name\s+is)\s+([A-Z][a-zA-Z0-9_-]{1,24})(?:\s*,\s*([^.?!]+))?",
)
WHO_AM_I_RE = re.compile(r"\bwho\s+am\s+i\b", re.I)
CONTRAST_FACT_RE = re.compile(r"^\s*(?:but|however|actually|also)\s+([A-Z][A-Za-z0-9_-]+)\s+(?:is|are|was|were|has|have)\s+(.+)$")


def _invert_role_pronouns(role: str) -> str:
    r = role.strip().rstrip(".?!").strip()
    r = re.sub(r"\byour\b", "my", r, flags=re.I)
    return r


def _extract_snippet_clean(text: str) -> str:
    s = base042.extract_code_snippet(text)
    s = re.sub(r"^\s*(?:check|analyze|identify)\s+(?:this\s+)?(?:code|syntax)\s*[:,-]?\s*", "", s, flags=re.I).strip()
    # Strip trailing natural question words if user wrote "def foo(x) what this code do..."
    s = re.sub(r"\s+(?:what\s+(?:does\s+)?this\s+code|in\s+what\s+programming).*$", "", s, flags=re.I).strip()
    return s


class CalibratedCategoryReasoner043(cat41.FrontierCategoryReasoner):
    """Calibrated Zero-Shot NLI + HRL Frontier Category Disjunction (handles short physical goals like 'cook pasta')."""

    def try_verify_necessity(self, question: str) -> dict[str, Any] | None:
        m = cat41.NEED_RE.search(question.strip())
        if not m:
            return None
        item_x = m.group(1).strip()
        goal_y = m.group(2).strip()
        if not item_x or not goal_y:
            return None

        item_def, prov_x = self._ephemeral_summary(item_x)
        goal_words = [
            w for w in re.findall(r"[A-Za-z]{3,}", goal_y)
            if w.lower() not in ("reach", "top", "the", "for", "get", "into", "onto")
        ]
        goal_query = " ".join(goal_words[-2:]) if goal_words else goal_y
        goal_def, prov_y = self._ephemeral_summary(goal_query)

        item_text = f"{item_x}. {item_def}" if item_def else item_x
        goal_text = f"The task is to {goal_y}. {goal_def}".strip()

        cat_x, sc_x = self._classify_text(item_text, cat41.ITEM_HYPOTHESES, min_entail=0.35)

        # Compare PHYSICAL_TASK vs SOFTWARE_TASK directly with balanced NLI hypotheses
        phys_sc = self.nli.score_nli(
            [goal_text[:400]],
            "This is a physical real-world activity such as cooking food, climbing a mountain, driving, or sports.",
        )[0]["entailment"]
        soft_sc = self.nli.score_nli(
            [goal_text[:400]],
            "This is a computer programming, software development, or digital technology task.",
        )[0]["entailment"]

        if phys_sc >= 0.25 and phys_sc > soft_sc * 1.2:
            dom_y, sc_y = "PHYSICAL_TASK", phys_sc
        elif soft_sc >= 0.25 and soft_sc > phys_sc * 1.2:
            dom_y, sc_y = "SOFTWARE_TASK", soft_sc
        else:
            dom_y, sc_y = "OTHER", max(phys_sc, soft_sc)

        bindings = {"item": cat_x, "goal": dom_y}
        worlds = [
            fc.build_academy_world(cat41.COMPAT_OPTIONS, r["then"], r["when"], bindings, f"cat43:{bi}:{item_x}:{goal_query}")
            for bi, r in enumerate(cat41.COMPAT_RULES)
        ]
        winner, _ = self.frontier.eval_academy_worlds(worlds, cat41.COMPAT_OPTIONS)
        providers = sorted(set(prov_x) | set(prov_y))

        if winner == "DISJOINT_NO":
            human_x = cat_x.replace("_", " ").lower()
            human_y = dom_y.replace("_", " ").lower()
            return {
                "route": "HRL_FRONTIER_CATEGORY_DISJUNCTION",
                "verdict": "NO",
                "confidence": round(min(sc_x, sc_y), 4),
                "item": item_x,
                "item_category": cat_x,
                "goal": goal_y,
                "goal_domain": dom_y,
                "providers_used": providers,
                "ephemeral_memory_cleared": True,
                "answer": (
                    f"No, you do not need {item_x} to {goal_y} — {item_x} belongs to {human_x}, "
                    f"whereas '{goal_y}' is a {human_y} (verified disjoint by HRL Frontier + Academy; "
                    f"checked: {', '.join(providers) or 'ontology'})."
                ),
            }
        return None


class UnifiedTRIL043(base042.UnifiedTRIL042):
    def __init__(
        self,
        router_ckpt: Path,
        code_ckpt: Path,
        hlr_ckpt: Path | str = r34.DEFAULT_HLR_CKPT,
        journal_path: Path = ROOT / "runs" / "NEXUS-043-UNIFIED-NATIVE" / "academy_learned_rules.jsonl",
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
        self.cat_reasoner = CalibratedCategoryReasoner043(
            self.frontier,
            self.cognitive.nli_verifier,
            self.cognitive.fetch_ephemeral_web_parallel,
        )
        self.user_name: str | None = None
        self.user_role: str | None = None

    def reset_dialog_state(self, interactive_journal: Path) -> None:
        super().reset_dialog_state(interactive_journal)
        self.user_name = None
        self.user_role = None

    def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = text.strip()

        # 1. Capture user self-introduction ('I am Dragos, your creator.') into session identity memory
        m_id = INTRO_IDENTITY_RE.search(raw)
        if m_id:
            cand_name = m_id.group(1).strip()
            if cand_name.lower() not in ("at", "in", "on", "drinking", "drinkng", "going", "here", "trying", "curious", "happy", "ready"):
                self.user_name = cand_name
                if m_id.group(2):
                    self.user_role = _invert_role_pronouns(m_id.group(2))

        if WHO_AM_I_RE.search(raw):
            if not _is_retry:
                self.prev_user_turn = raw
            if self.user_name:
                desc = f"{self.user_name}, {self.user_role}" if self.user_role else self.user_name
                return {
                    "route": "SESSION_IDENTITY_MEMORY",
                    "verdict": desc,
                    "elapsed_seconds": round(time.perf_counter() - t0, 2),
                    "answer": f"You are {desc}.",
                }
            return {
                "route": "SESSION_IDENTITY_MEMORY",
                "verdict": "UNCERTAIN",
                "elapsed_seconds": round(time.perf_counter() - t0, 2),
                "answer": "You haven't introduced yourself yet in this session — tell me your name and I will remember it!",
            }

        # 2. Clean code snippet analysis (with stripped 'check this code:' prefix)
        if base042.ASK_IS_CODE_RE.search(raw):
            snippet = _extract_snippet_clean(raw)
            res = self.analyze_code_snippet(snippet)
            res["elapsed_seconds"] = round(time.perf_counter() - t0, 2)
            if not _is_retry:
                self.prev_user_turn = raw
            return res

        # 3. Academy multi-fact / polysemy awareness ('but Europa is a continent on planet Earth')
        m_cf = CONTRAST_FACT_RE.match(raw)
        if m_cf:
            subj = m_cf.group(1)
            clean_stmt = raw[raw.lower().find(subj.lower()):].strip()
            prior_same = [
                x["statement"] for x in self.academy.taught_lessons
                if re.search(rf"\b{re.escape(subj)}\b", x["statement"], re.I)
            ]
            if prior_same:
                res = self.academy.teach(clean_stmt)
                all_facts = prior_same + [res["statement"]]
                listed = " ".join(f"({i}) {st}" for i, st in enumerate(all_facts, 1))
                res["route"] = "ACADEMY_POLYSEMY_RECONCILE"
                res["verdict"] = "RECONCILED"
                res["elapsed_seconds"] = round(time.perf_counter() - t0, 2)
                res["answer"] = (
                    f"Noted — '{subj}' now has {len(all_facts)} distinct facts in Academy memory: {listed}"
                )
                if not _is_retry:
                    self.prev_user_turn = raw
                return res

        return super().handle_turn(text, allow_web=allow_web, _is_retry=_is_retry)


def run_tests_043(tril: UnifiedTRIL043, out_root: Path) -> Path:
    t0 = time.perf_counter()
    out_dir = out_root / str(time.time_ns())
    out_dir.mkdir(parents=True, exist_ok=True)

    tests = [
        ("T1_greeting", "hello", lambda r: r["verdict"] == "GREETING"),
        ("T2_identity_memory", "I am Dragos, your creator. Who am I?", lambda r: "Dragos" in str(r["verdict"]) and "creator" in str(r["verdict"])),
        ("T3_capabilities", "can you code something?", lambda r: r["verdict"] == "CAPABILITIES"),
        ("T4_owner_cars", "a car is blue and another is red. I have 100 cars blue but none red. how many cars I have?", lambda r: r["verdict"] == ["100"]),
        ("T5_owner_planes_and_destroy", "one plane is fast but weak defended and punch alot of firepower. the other plane is slow but heavly defended and puch just a bit of firepower. which plane do you think will win in a fight? if I destroy them both, they will survive?", lambda r: r["verdict"] == ["TRADEOFF", "NO"]),
        ("T6_owner_third_ai", "one AI is fast but give bad answers, the second is slow but give good ansers. The third is between them. what does the third?", lambda r: len(r["verdict"]) == 1 and "medium" in r["verdict"][0].lower()),
        ("T7_owner_math_fluff", "I am drinkng coffee right now, please calculate 18 percent of 2500", lambda r: str(r["verdict"]) == "450"),
        ("T8_code_python_loop", "I have for each in n: is this code and if it is in what programming language it is?", lambda r: r["verdict"] == "PYTHON" and r.get("construct") == "LOOP"),
        ("T9_code_python_def", "def a_function(df, period) what this code do and in what programming language?", lambda r: r["verdict"] == "PYTHON" and r.get("construct") == "FUNCTION"),
        ("T10_code_prose_trap", "I have For every person in the house, bring water. is this code and what programming language is it?", lambda r: r["verdict"] == "NOT_CODE"),
        ("T11_code_4langs_sandbox", "write code to filter positive numbers, square them, and compute their sum", lambda r: r["route"] == "HRL_FRONTIER_ALGOIR_CODE" and r["sandbox"]["pass"]),
        ("T12a_pasta_typo", "do I need Javascrpt to cook pasta?", lambda r: r["verdict"] in ("UNCERTAIN", "NO", ["UNCERTAIN"], ["NO"])),
        ("T12b_pasta_self_correction", "I mean JavaScript not Javascrpt", lambda r: r["verdict"] == "NO" and "corrected_from" in r),
        ("T13_everest_disjunction", "so do I need python to reach on top of the Everest?", lambda r: r["verdict"] == "NO"),
        ("T14_python_in_cpp", "if I write a code in python then I can use it C++ right?", lambda r: r["verdict"] == "NO"),
        ("T15_learn_europa_moon", "learn this: Europa is an icy moon of Jupiter.", lambda r: r["verdict"] == "LEARNED"),
        ("T16_recall_europa", "Is Europa a moon of Jupiter?", lambda r: r["verdict"] in ("YES", ["YES"])),
        ("T17_europa_polysemy", "but Europa is a continent on planet Earth", lambda r: r["verdict"] == "RECONCILED"),
    ]

    print("\n=== NEXUS-043 VALIDATION SUITE (18 INTEGRATED TESTS) ===", flush=True)
    ok_count = 0
    results = []
    for tid, prompt, check in tests:
        res = tril.handle_turn(prompt, allow_web=True)
        passed = bool(check(res))
        ok_count += int(passed)
        results.append({"id": tid, "route": res.get("route"), "verdict": res.get("verdict"), "passed": passed, "answer": res.get("answer", "")[:180]})
        print(f"  [{'PASS' if passed else 'FAIL'}] {tid} ({res.get('elapsed_seconds')}s) | {res.get('answer', '')[:120]}", flush=True)

    summary = {
        "version": "NEXUS-043-UNIFIED-NATIVE",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {"nexus043_chat.py": file_hash(ROOT / "nexus043_chat.py")},
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-043 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-043-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-043 (reusing 22/22 Router + 20/20 1-Bit Code Analyzer + HRL Frontier + 1-Bit HLR)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    tril = UnifiedTRIL043(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_043(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
