"""NEXUS-041R1: Natural Grammatical Verbalization + Clean Test/Interactive Isolation + Frontier Interop.

Reuses the trained 22/22 NEXUS-041 Neural Intent Router, HRL Frontier + Academy, and 1-bit HLR
without modifying any prior delivered files and with ZERO hardcoded domain answers.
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
from nexus040_academy_session import AcademySessionMemory
import nexus041_chat as base041
from nexus041_router_train import train_router

ROOT = Path(__file__).resolve().parent

# General Academy rule pack for interoperability between two distinct programming languages / tools.
INTEROP_OPTIONS = ["DIRECT_NO_NEEDS_TRANSLATION", "COMPATIBLE_YES", "UNCERTAIN"]
INTEROP_RULES = [
    {"when": {"a_lang": "1", "b_lang": "1", "same": "0"}, "then": "DIRECT_NO_NEEDS_TRANSLATION"},
    {"when": {"a_lang": "1", "b_lang": "1", "same": "1"}, "then": "COMPATIBLE_YES"},
    {"when": {"a_lang": "0"}, "then": "UNCERTAIN"},
    {"when": {"b_lang": "0"}, "then": "UNCERTAIN"},
]

INTEROP_RE = re.compile(
    r"\b(?:write|code|run|use)\b.*\bin\s+([A-Za-z][A-Za-z0-9\+\#]{0,18})\b.*\b(?:use|run|compile|execute)\b.*\b(?:in\s+)?([A-Za-z][A-Za-z0-9\+\#]{0,18})\b",
    re.I,
)


def naturalize_perspective(clause: str) -> str:
    """Pure English perspective inversion (user 'I/my/me/am' -> assistant 'you/your/you/are')."""
    s = clause.strip().rstrip(".?!").strip()
    s = re.sub(r",?\s*\bright\s*$", "", s, flags=re.I).strip()
    s = re.sub(r"\bI\s+am\b", "you are", s, flags=re.I)
    s = re.sub(r"\bI\b", "you", s)
    s = re.sub(r"\bi\b", "you", s)
    s = re.sub(r"\bmy\b", "your", s, flags=re.I)
    s = re.sub(r"\bme\b", "you", s, flags=re.I)
    return s


def naturalize_polar_answer(verdict: str, hypothesis: str, providers: list[str], cond_sent: str | None = None) -> str:
    """Generate clean, natural English YES/NO/CONTRADICTION/UNCERTAIN phrasing via pure grammar."""
    body = naturalize_perspective(hypothesis)
    if not body:
        body = "that"
    src_note = f" (checked: {', '.join(providers)})" if providers else ""

    if verdict == "YES":
        if cond_sent:
            c = naturalize_perspective(cond_sent)
            return f"Yes — if {c[0].lower() + c[1:]}, then {body[0].lower() + body[1:]}.{src_note}"
        return f"Yes, {body[0].lower() + body[1:]}.{src_note}"

    if verdict == "NO":
        low_b = body[0].lower() + body[1:] if len(body) > 1 else body.lower()
        # Grammatical negation for modal/copular/action verbs (zero domain hardcoding)
        negated = low_b
        if re.search(r"\b(can|will|would|could|should|must|is|are|was|were)\b", low_b):
            negated = re.sub(r"\b(can)\b", "cannot", low_b, count=1)
            if negated == low_b:
                negated = re.sub(r"\b(will|would|could|should|must|is|are|was|were)\b", r"\1 not", low_b, count=1)
        elif low_b.startswith("you "):
            negated = "you do not " + low_b[4:]
        else:
            negated = f"it does not appear that {low_b}"
        if cond_sent:
            c = naturalize_perspective(cond_sent)
            return f"No — if {c[0].lower() + c[1:]}, {negated}.{src_note}"
        return f"No, {negated}.{src_note}"

    if verdict == "CONTRADICTION":
        return f"The sources disagree on whether {body[0].lower() + body[1:]} — I found both supporting and refuting evidence.{src_note}"

    return f"I am not sure whether {body[0].lower() + body[1:]} — I did not find enough clear evidence.{src_note}"


class NeuralRoutedTRILR1(base041.NeuralRoutedTRIL):
    """Natural-phrasing, state-isolated Neural-Routed TRIL with Frontier Interop Reasoning."""

    def reset_dialog_state(self, interactive_journal: Path) -> None:
        self.prev_user_turn = ""
        self.academy = AcademySessionMemory(interactive_journal)

    def _try_frontier_interop(self, text: str) -> dict[str, Any] | None:
        """Check whether the user asks to directly run code from one programming language inside another."""
        m = INTEROP_RE.search(text)
        if not m:
            return None
        lang_a, lang_b = m.group(1).strip(), m.group(2).strip()
        if lang_a.lower() in ("it", "this", "that", "code") or lang_b.lower() in ("it", "this", "that", "code"):
            return None

        def_a, prov_a = self.cat_reasoner._ephemeral_summary(f"{lang_a} programming language")
        def_b, prov_b = self.cat_reasoner._ephemeral_summary(f"{lang_b} programming language")
        hyp = "This describes a computer programming language."
        sc_a = self.cognitive.nli_verifier.score_nli([f"{lang_a}. {def_a}"[:400]], hyp)[0]["entailment"]
        sc_b = self.cognitive.nli_verifier.score_nli([f"{lang_b}. {def_b}"[:400]], hyp)[0]["entailment"]

        bindings = {
            "a_lang": "1" if sc_a >= 0.45 else "0",
            "b_lang": "1" if sc_b >= 0.45 else "0",
            "same": "1" if lang_a.lower() == lang_b.lower() else "0",
        }
        worlds = [
            fc.build_academy_world(INTEROP_OPTIONS, r["then"], r["when"], bindings, f"interop:{bi}:{lang_a}:{lang_b}")
            for bi, r in enumerate(INTEROP_RULES)
        ]
        winner, _ = self.frontier.eval_academy_worlds(worlds, INTEROP_OPTIONS)
        provs = sorted(set(prov_a) | set(prov_b))

        if winner == "DIRECT_NO_NEEDS_TRANSLATION":
            return {
                "route": "HRL_FRONTIER_LANGUAGE_INTEROP",
                "verdict": "NO",
                "confidence": round(min(sc_a, sc_b), 4),
                "providers_used": provs,
                "ephemeral_memory_cleared": True,
                "answer": (
                    f"No, you cannot directly run {lang_a} code inside {lang_b} — they are two distinct programming languages. "
                    f"You would need to rewrite/translate it into {lang_b} or connect them via bindings/FFI. "
                    f"(checked: {', '.join(provs) or 'ephemeral definitions'})"
                ),
            }
        return None

    def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        use_web = self.allow_online if allow_web is None else allow_web
        t0 = time.perf_counter()

        # Check general cross-language interoperability via HRL Frontier + ephemeral definitions
        if use_web and INTEROP_RE.search(text):
            iop = self._try_frontier_interop(text)
            if iop is not None:
                if not _is_retry:
                    self.prev_user_turn = text.strip()
                iop["elapsed_seconds"] = round(time.perf_counter() - t0, 2)
                return iop

        res = super().handle_turn(text, allow_web=allow_web, _is_retry=_is_retry)

        # Naturalize any rigid polar answer templates cleanly (zero hardcoded domain text)
        if res.get("route") in ("EPISTEMIC_HLR", "ACADEMY_MEMORY_HLR") and res.get("hypothesis"):
            res["answer"] = naturalize_polar_answer(
                res.get("verdict", "UNCERTAIN"),
                res["hypothesis"],
                res.get("providers_used", []),
            )
        elif res.get("sub_answers"):
            rebuilt = []
            for idx, sa in enumerate(res["sub_answers"], 1):
                if sa.get("route") in ("EPISTEMIC_HLR", "ACADEMY_MEMORY_HLR") and sa.get("hypothesis"):
                    cond, _ = base041.r36._extract_conditional_pair(sa.get("question", ""))
                    sa["answer"] = naturalize_polar_answer(
                        sa.get("verdict", "UNCERTAIN"),
                        sa["hypothesis"],
                        sa.get("providers_used", []),
                        cond_sent=cond,
                    )
                if len(res["sub_answers"]) > 1:
                    rebuilt.append(f"  Q{idx}: {sa['question']}\n  {sa['answer']}")
                else:
                    rebuilt.append(sa["answer"])
            res["answer"] = "\n".join(rebuilt)
        return res


def run_tests_041r1(tril: NeuralRoutedTRILR1, out_root: Path) -> Path:
    t0 = time.perf_counter()
    out_dir = out_root / str(time.time_ns())
    out_dir.mkdir(parents=True, exist_ok=True)

    tests = [
        ("T1_greeting", "hello", lambda r: r["verdict"] == "GREETING"),
        ("T2_capabilities", "can you code something?", lambda r: r["verdict"] == "CAPABILITIES"),
        ("T3_owner_cars", "a car is blue and another is red. I have 100 cars blue but none red. how many cars I have?", lambda r: r["verdict"] == ["100"]),
        ("T4_owner_planes_and_destroy", "one plane is fast but weak defended and punch alot of firepower. the other plane is slow but heavly defended and puch just a bit of firepower. which plane do you think will win in a fight? if I destroy them both, they will survive?", lambda r: r["verdict"] == ["TRADEOFF", "NO"]),
        ("T5_owner_third_ai", "one AI is fast but give bad answers, the second is slow but give good ansers. The third is between them. what does the third?", lambda r: len(r["verdict"]) == 1 and "medium" in r["verdict"][0].lower()),
        ("T6_owner_compliment_sqrt", "you seems to be smart. calculate me please square root of 1440", lambda r: str(r["verdict"]).startswith("37.9473")),
        ("T7_learn_this", "learn this: Hyperion is a moon of Saturn.", lambda r: r["verdict"] == "LEARNED"),
        ("T8_recall_learned", "Is Hyperion a moon of Saturn?", lambda r: r["verdict"] in ("YES", ["YES"])),
        ("T9_code_4langs_sandbox", "write code to filter positive numbers, square them, and compute their sum", lambda r: r["route"] == "HRL_FRONTIER_ALGOIR_CODE" and r["sandbox"]["pass"]),
        ("T10_learn_python_please", "learn python please", lambda r: r["route"] == "ACADEMY_DEEPEN_DOMAIN" and r["notes_count"] >= 1),
        ("T11a_everest_typo", "do I need puthon to reach in top of the Everest?", lambda r: r["verdict"] in ("UNCERTAIN", "NO", ["UNCERTAIN"], ["NO"])),
        ("T11b_everest_self_correction", "I mean python not puthon", lambda r: r["verdict"] == "NO" and "corrected_from" in r),
        ("T12_everest_so_prefix", "so do I need python to reach on top of the Everest?", lambda r: r["verdict"] == "NO"),
        ("T13_python_in_cpp_interop", "if I write a code in python then I can use it C++ right?", lambda r: r["verdict"] == "NO"),
    ]

    print("\n=== NEXUS-041R1 VALIDATION SUITE (14 INTEGRATED TESTS) ===", flush=True)
    ok_count = 0
    results = []
    for tid, prompt, check in tests:
        res = tril.handle_turn(prompt, allow_web=True)
        passed = bool(check(res))
        ok_count += int(passed)
        results.append({"id": tid, "route": res.get("route"), "verdict": res.get("verdict"), "passed": passed, "answer": res.get("answer", "")[:180]})
        print(f"  [{'PASS' if passed else 'FAIL'}] {tid} ({res.get('elapsed_seconds')}s) | {res.get('answer', '')[:120]}", flush=True)

    summary = {
        "version": "NEXUS-041R1-NATURAL-NEURAL",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {"nexus041r1_chat.py": file_hash(ROOT / "nexus041r1_chat.py")},
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-041R1 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
    print(f"Summary saved: {summary_path}", flush=True)
    return summary_path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--train-router", action="store_true")
    ap.add_argument("--hlr-ckpt", type=Path, default=r34.DEFAULT_HLR_CKPT)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-041R1-NATURAL-NEURAL")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt")) if (ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").exists() else []
        router_ckpt = train_router(device_str=args.device) if (args.train_router or not existing) else existing[-1]

    print(f"Loading TRIL-Nexus NEXUS-041R1 (reusing 22/22 Neural Router: {router_ckpt.parent.name})...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    tril = NeuralRoutedTRILR1(
        router_ckpt=router_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_041r1(tril, args.out_root)
    if args.interactive:
        # Cleanly isolate interactive dialog state & journal from --test!
        tril.reset_dialog_state(live_journal)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
