"""NEXUS-041: 100% Native Unified TRIL-Nexus with Trained Neural Multi-Turn Router & Frontier Category Reasoning.

Zero foreign LLMs, zero regex intent routing, zero permanent internet memorization.
Features:
  1. Trained Neural Multi-Turn Intent Router (`DeBERTa-v3-small` + 1-bit `GrowingLinear` head)
     over `[PREV] ... [CURR] ...` context.
  2. Automatic Turn Self-Correction (`I mean python not puthon` repairs & re-evaluates previous turn!).
  3. HRL Frontier + Academy Category Disjunction (`do I need python to reach the top of Everest?` -> `NO`!).
  4. All prior validated native competencies: HRL Frontier Multi-Axis/Interpolation (`264/264`),
     TRIL-AlgoIR 4-Language Coder + Sandbox (`8/8`), 1-bit HLR (`hlr_promoted_b2.pt`), Math/Counting,
     and Interactive Academy Learning (`learn this:` & `learn/deepen <domain>`).
"""
from __future__ import annotations

import argparse
import difflib
from pathlib import Path
import re
import time
from typing import Any

import torch
from torch.nn import functional as F

from nexus.checkpoint import file_hash, write_json
import nexus034_ephemeral_graph as r34
import nexus036_unified as r36
import nexus040_unified_native as base040
import nexus040r2_unified_native as base040r2
import nexus040r3_unified_native as base040r3
from nexus041_category_frontier import FrontierCategoryReasoner
from nexus041_router_train import (
    INTENTS,
    format_router_input,
    load_router,
    train_router,
)

ROOT = Path(__file__).resolve().parent


def apply_turn_correction(prev_turn: str, curr_turn: str) -> tuple[str | None, str, str]:
    """Apply a user's self-correction ('I mean python not puthon') to `prev_turn`."""
    if not prev_turn:
        return None, "", ""
    # Pattern 1: "... <right>[,] not <wrong>"
    m = re.search(r"\b([A-Za-z0-9\+\#\-]+)\s*,?\s*not\s+([A-Za-z0-9\+\#\-]+)\b", curr_turn, re.I)
    if m:
        right, wrong = m.group(1), m.group(2)
        if re.search(rf"\b{re.escape(wrong)}\b", prev_turn, re.I):
            fixed = re.sub(rf"\b{re.escape(wrong)}\b", right, prev_turn, count=1, flags=re.I)
            return fixed, wrong, right
        # Fuzzy match `wrong` against words in prev_turn
        prev_words = re.findall(r"[A-Za-z0-9]+", prev_turn)
        close = difflib.get_close_matches(wrong, prev_words, n=1, cutoff=0.6)
        if close:
            fixed = re.sub(rf"\b{re.escape(close[0])}\b", right, prev_turn, count=1)
            return fixed, close[0], right

    # Pattern 2: "I meant <right>" -> replace closest misspelled word in prev_turn
    m2 = re.search(r"\b(?:mean|meant|correction\s*:?)\s+([A-Za-z0-9\+\#\-]+)\b", curr_turn, re.I)
    if m2:
        right = m2.group(1)
        prev_words = re.findall(r"[A-Za-z0-9]+", prev_turn)
        close = difflib.get_close_matches(right, prev_words, n=1, cutoff=0.55)
        if close and close[0].lower() != right.lower():
            fixed = re.sub(rf"\b{re.escape(close[0])}\b", right, prev_turn, count=1)
            return fixed, close[0], right

    return None, "", ""


def extract_clean_topic(text: str) -> str:
    cleaned = re.sub(r"^\s*(?:please\s+)?(?:learn|deepen|aprofundate|study|explore|research)\s+(?:about\s+|this\s+domain\s*[:,-]?\s*)?", "", text.strip(), flags=re.I)
    cleaned = re.sub(r"\s+please[.?!\s]*$", "", cleaned, flags=re.I).strip(" .?!:")
    return cleaned or text.strip()


def extract_clean_lesson(text: str) -> str:
    cleaned = re.sub(r"^\s*(?:learn\s+this|remember\s+this|remember\s+that|teach|academy\s+learn)\s*[:,-]?\s*", "", text.strip(), flags=re.I)
    return cleaned.strip() or text.strip()


class NeuralRoutedTRIL(base040r3.UnifiedNativeTRILR3):
    """100% Native TRIL-Nexus driven by trained NeuralIntentRouter + HRL Frontier Category Reasoner."""

    def __init__(
        self,
        router_ckpt: Path,
        hlr_ckpt: Path | str = r34.DEFAULT_HLR_CKPT,
        journal_path: Path = ROOT / "runs" / "NEXUS-041-NEURAL-COGNITIVE" / "academy_learned_rules.jsonl",
        device: str = "cuda",
        allow_online: bool = True,
    ):
        super().__init__(
            hlr_ckpt=hlr_ckpt,
            journal_path=journal_path,
            device=device,
            allow_online=allow_online,
        )
        self.device = torch.device(device if (device != "cuda" or torch.cuda.is_available()) else "cpu")
        self.router, self.router_tok = load_router(router_ckpt, self.device)
        self.cat_reasoner = FrontierCategoryReasoner(
            self.frontier,
            self.cognitive.nli_verifier,
            self.cognitive.fetch_ephemeral_web_parallel,
        )
        self.prev_user_turn: str = ""

    @torch.no_grad()
    def predict_intent(self, prev_turn: str, curr_turn: str) -> tuple[str, float]:
        inp = format_router_input(prev_turn, curr_turn)
        enc = self.router_tok([inp], padding=True, truncation=True, max_length=128, return_tensors="pt").to(self.device)
        logits = self.router(enc["input_ids"], enc["attention_mask"])[0]
        probs = F.softmax(logits, dim=-1).cpu().tolist()
        idx = int(logits.argmax(-1).item())
        return INTENTS[idx], float(probs[idx])

    def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        use_web = self.allow_online if allow_web is None else allow_web
        raw = text.strip()

        intent, conf = self.predict_intent(self.prev_user_turn, raw)

        # 1. Multi-Turn Self-Correction ('I mean python not puthon')
        if intent == "TURN_CORRECTION" and not _is_retry:
            fixed, wrong, right = apply_turn_correction(self.prev_user_turn, raw)
            if fixed:
                self.prev_user_turn = fixed
                re_res = self.handle_turn(fixed, allow_web=use_web, _is_retry=True)
                re_res["corrected_from"] = f"{wrong} -> {right}"
                re_res["repaired_prompt"] = fixed
                re_res["router_intent"] = f"TURN_CORRECTION ({conf:.0%}) -> {re_res.get('router_intent', re_res.get('route'))}"
                re_res["answer"] = f"Got it — correcting '{wrong}' -> '{right}' in your previous question:\n{re_res['answer']}"
                return re_res

        # Record non-correction turns in dialog memory
        if not _is_retry:
            self.prev_user_turn = raw

        # 2. Dispatch strictly by the trained Neural Intent Router!
        if intent == "GREETING_CHAT":
            return {
                "route": "NEURAL_GREETING",
                "router_intent": f"{intent} ({conf:.0%})",
                "verdict": "GREETING",
                "elapsed_seconds": round(time.perf_counter() - t0, 2),
                "answer": (
                    "Hello! I am TRIL-Nexus (100% native: Neural Router + HRL Frontier + Academy + 1-bit HLR).\n"
                    "Ask me math, logic, trade-offs/interpolations, factual questions, multi-language code, "
                    "or say 'learn this: ...' / 'learn <domain>'."
                ),
            }

        if intent == "CAPABILITIES":
            return {
                "route": "NEURAL_CAPABILITIES",
                "router_intent": f"{intent} ({conf:.0%})",
                "verdict": "CAPABILITIES",
                "elapsed_seconds": round(time.perf_counter() - t0, 2),
                "answer": (
                    "Yes! Here is what I can do natively right now:\n"
                    "  1. Write & sandbox-test code in Python, PowerShell, JavaScript, and C++ via HRL Frontier.\n"
                    "  2. Solve multi-axis comparisons, trade-offs, and interpolations via HRL Frontier + Academy.\n"
                    "  3. Solve math, kinematics, counting, and cross-domain common-sense questions via HRL Frontier + 1-bit HLR.\n"
                    "  4. Learn on command ('learn this: ...' or 'learn <domain>') and remember turn corrections ('I mean X not Y')."
                ),
            }

        if intent == "LEARN_FACT":
            res = self.academy.teach(extract_clean_lesson(raw))
            res["router_intent"] = f"{intent} ({conf:.0%})"
            res["elapsed_seconds"] = round(time.perf_counter() - t0, 2)
            return res

        if intent == "STUDY_DOMAIN":
            res = self.academy.deepen_domain(extract_clean_topic(raw), self.cognitive.fetch_ephemeral_web_parallel)
            res["router_intent"] = f"{intent} ({conf:.0%})"
            res["elapsed_seconds"] = round(time.perf_counter() - t0, 2)
            return res

        if intent == "MATH_COUNTING":
            math_res = base040r2.try_solve_math(raw)
            if math_res is not None:
                math_res["router_intent"] = f"{intent} ({conf:.0%})"
                math_res["elapsed_seconds"] = round(time.perf_counter() - t0, 2)
                return math_res
            # Fall through to quantitative counting over inline premises
            res = super().handle_turn(raw, allow_web=False)
            res["router_intent"] = f"{intent} ({conf:.0%})"
            return res

        if intent == "CODE_ALGO":
            res = super().handle_turn(raw, allow_web=False)
            res["router_intent"] = f"{intent} ({conf:.0%})"
            return res

        if intent == "MULTI_AXIS_COMPARE":
            res = super().handle_turn(raw, allow_web=False)
            res["router_intent"] = f"{intent} ({conf:.0%})"
            return res

        # 3. EPISTEMIC_FACTUAL: check HRL Frontier Category Disjunction FIRST on necessity questions,
        #    then Academy memory, then 1-bit HLR + parallel 4-provider ephemeral web!
        if use_web:
            cat_res = self.cat_reasoner.try_verify_necessity(raw)
            if cat_res is not None:
                cat_res["router_intent"] = f"{intent} ({conf:.0%})"
                cat_res["elapsed_seconds"] = round(time.perf_counter() - t0, 2)
                return cat_res

        # Strip leading discourse markers ('so ', 'well ', 'actually ') ONLY after neural router classified EPISTEMIC_FACTUAL
        clean_ep = re.sub(r"^\s*(?:so|well|actually|wait|then)\s+", "", raw, flags=re.I).strip()
        premises, questions, _ = r36.split_context_and_questions(clean_ep)
        # If no inline premises and question is polar, check Academy memory then live ephemeral web via 1-bit HLR
        if not premises and len(questions) == 1:
            q = questions[0]
            if not r36.OPEN_WH_RE.match(q):
                learned = self.academy.all_active_premises()
                if learned:
                    local_try = self.cognitive._run_epistemic_hlr(q, learned, allow_web=False)
                    if local_try["verdict"] != "UNCERTAIN":
                        local_try["route"] = "ACADEMY_MEMORY_HLR"
                        local_try["router_intent"] = f"{intent} ({conf:.0%})"
                        local_try["elapsed_seconds"] = round(time.perf_counter() - t0, 2)
                        return local_try
                res = self.cognitive._run_epistemic_hlr(q, [], allow_web=use_web)
                res["router_intent"] = f"{intent} ({conf:.0%})"
                res["elapsed_seconds"] = round(time.perf_counter() - t0, 2)
                return res

        res = super().handle_turn(clean_ep, allow_web=use_web)
        res["router_intent"] = f"{intent} ({conf:.0%})"
        return res


def run_tests_041(tril: NeuralRoutedTRIL, out_root: Path) -> Path:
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
        # Exact 3-turn Everest + typo self-correction dialogue from the owner!
        ("T11a_everest_typo", "do I need puthon to reach in top of the Everest?", lambda r: r["verdict"] in ("UNCERTAIN", "NO", ["UNCERTAIN"], ["NO"])),
        ("T11b_everest_self_correction", "I mean python not puthon", lambda r: r["verdict"] == "NO" and "corrected_from" in r),
        ("T12_everest_so_prefix", "so do I need python to reach on top of the Everest?", lambda r: r["verdict"] == "NO"),
    ]

    print("\n=== NEXUS-041 NEURAL-ROUTED 100% NATIVE TRIL VALIDATION SUITE (13 TESTS) ===", flush=True)
    ok_count = 0
    results = []
    for tid, prompt, check in tests:
        res = tril.handle_turn(prompt, allow_web=True)
        passed = bool(check(res))
        ok_count += int(passed)
        results.append({
            "id": tid,
            "prompt": prompt,
            "router_intent": res.get("router_intent"),
            "route": res.get("route"),
            "verdict": res.get("verdict"),
            "elapsed": res.get("elapsed_seconds"),
            "passed": passed,
        })
        print(
            f"  [{'PASS' if passed else 'FAIL'}] {tid} ({res.get('elapsed_seconds')}s) "
            f"| router={res.get('router_intent')} | verdict={res.get('verdict')}",
            flush=True,
        )

    summary = {
        "version": "NEXUS-041-NEURAL-COGNITIVE",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {
            n: file_hash(ROOT / n)
            for n in ("nexus041_router_train.py", "nexus041_category_frontier.py", "nexus041_chat.py")
        },
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-041 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-041-NEURAL-COGNITIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if args.train_router or router_ckpt is None:
        # Train a fresh neural router if requested or if none supplied
        existing = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt")) if (ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").exists() else []
        if args.train_router or not existing:
            router_ckpt = train_router(device_str=args.device)
        else:
            router_ckpt = existing[-1]

    print(f"Loading TRIL-Nexus NEXUS-041 (Neural Router: {router_ckpt.name} + HRL Frontier + Academy + 1-bit HLR)...", flush=True)
    journal = (args.out_root / f"test_journal_{time.time_ns()}.jsonl") if args.test and not args.interactive else (args.out_root / "academy_learned_rules.jsonl")
    tril = NeuralRoutedTRIL(
        router_ckpt=router_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_041(tril, args.out_root)
    if args.interactive:
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
