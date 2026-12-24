"""NEXUS-042: 100% Native Unified TRIL-Nexus + Trained 1-Bit Neural Code Analyzer.

Reuses NEXUS-041R1 (22/22 Neural Router + HRL Frontier + Academy + 1-bit HLR + AlgoIR)
and adds the genuinely trained `CodeAnalyzer042` (real Python stdlib + multi-language corpus,
1-bit consolidated GrowingLinear heads) + real Python `ast.parse()` syntax inspection!
"""
from __future__ import annotations

import argparse
import ast
from pathlib import Path
import re
import time
from typing import Any

import torch
from torch.nn import functional as F

from nexus.checkpoint import file_hash, write_json
import nexus034_ephemeral_graph as r34
import nexus040_unified_native as base040
import nexus041_router_train as r41_train
import nexus041r1_chat as base041r1
from nexus042_code_train import (
    KINDS,
    LANGS,
    load_code_analyzer,
    train_code_analyzer,
)

ROOT = Path(__file__).resolve().parent

ASK_IS_CODE_RE = re.compile(
    r"\b(?:is\s+this\s+code|what\s+(?:programming\s+)?language|which\s+(?:programming\s+)?language|identify\s+(?:this\s+)?code|check\s+(?:this\s+)?(?:code|syntax)|analyze\s+(?:this\s+)?code)\b",
    re.I,
)


def extract_code_snippet(text: str) -> str:
    """Extract the candidate code snippet from a user prompt (backticks, quotes, or clause before question)."""
    # 1. Backticks or quotes
    m = re.search(r"`([^`]+)`|\"([^\"]+)\"|'([^']+)'", text)
    if m:
        return next(g for g in m.groups() if g is not None).strip()

    # 2. Text between 'I have ...' / 'snippet:' and 'is this code' / 'what language'
    m2 = re.search(
        r"(?:i\s+have|here\s+is|snippet\s*:|code\s*:)\s*(.+?)\s*(?:is\s+this\s+code|what\s+(?:programming\s+)?language|which\s+(?:programming\s+)?language|\?)",
        text,
        re.I,
    )
    if m2:
        return m2.group(1).strip(" ,;-")

    # 3. Text before 'is this code' / 'what language'
    m3 = re.search(r"^(.+?)\s*(?:is\s+this\s+code|what\s+(?:programming\s+)?language|which\s+(?:programming\s+)?language)", text, re.I)
    if m3 and len(m3.group(1).strip()) >= 4:
        return m3.group(1).strip(" ,;-")

    return text.strip()


def inspect_python_syntax(snippet: str) -> str:
    """Use Python's real AST parser to verify whether a Python snippet is complete or an incomplete header."""
    try:
        ast.parse(snippet)
        return "It is syntactically valid, complete Python."
    except SyntaxError as exc:
        if snippet.rstrip().endswith(":"):
            try:
                ast.parse(snippet + "\n    pass\n")
                return "It is a valid Python block header, but incomplete as written because it needs an indented body after ':'."
            except SyntaxError:
                pass
        return f"Syntax note: incomplete or invalid Python ({exc.msg})."


class UnifiedTRIL042(base041r1.NeuralRoutedTRILR1):
    def __init__(
        self,
        router_ckpt: Path,
        code_ckpt: Path,
        hlr_ckpt: Path | str = r34.DEFAULT_HLR_CKPT,
        journal_path: Path = ROOT / "runs" / "NEXUS-042-UNIFIED-CODE" / "academy_learned_rules.jsonl",
        device: str = "cuda",
        allow_online: bool = True,
    ):
        super().__init__(
            router_ckpt=router_ckpt,
            hlr_ckpt=hlr_ckpt,
            journal_path=journal_path,
            device=device,
            allow_online=allow_online,
        )
        self.code_model, self.code_tok = load_code_analyzer(code_ckpt, self.device)

    @torch.no_grad()
    def analyze_code_snippet(self, snippet: str) -> dict[str, Any]:
        enc = self.code_tok([snippet], padding=True, truncation=True, max_length=96, return_tensors="pt").to(self.device)
        l_logits, k_logits = self.code_model(enc["input_ids"], enc["attention_mask"])
        l_probs = F.softmax(l_logits[0], dim=-1).cpu().tolist()
        k_probs = F.softmax(k_logits[0], dim=-1).cpu().tolist()
        l_idx = int(l_logits[0].argmax(-1).item())
        k_idx = int(k_logits[0].argmax(-1).item())
        lang = LANGS[l_idx]
        kind = KINDS[k_idx]
        l_conf = float(l_probs[l_idx])
        k_conf = float(k_probs[k_idx])

        if lang == "NOT_CODE":
            ans = f"No, `{snippet}` looks like normal text rather than programming code ({l_conf:.0%} confidence)."
        else:
            kind_human = kind.replace("_", " ").lower()
            syntax_note = f" {inspect_python_syntax(snippet)}" if lang == "PYTHON" else ""
            ans = (
                f"Yes, `{snippet}` is **{lang}** code (detected construct: {kind_human}, "
                f"{l_conf:.0%} confidence).{syntax_note}"
            )
        return {
            "route": "NEURAL_CODE_ANALYZER_042",
            "verdict": lang,
            "construct": kind,
            "confidence": round(l_conf, 4),
            "construct_confidence": round(k_conf, 4),
            "snippet": snippet,
            "answer": ans,
        }

    def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        if ASK_IS_CODE_RE.search(text):
            snippet = extract_code_snippet(text)
            res = self.analyze_code_snippet(snippet)
            res["elapsed_seconds"] = round(time.perf_counter() - t0, 2)
            if not _is_retry:
                self.prev_user_turn = text.strip()
            return res
        return super().handle_turn(text, allow_web=allow_web, _is_retry=_is_retry)


def run_tests_042(tril: UnifiedTRIL042, out_root: Path) -> Path:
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
        ("T14_owner_for_each_in_n", "I have for each in n: is this code and if it is in what programming language it is?", lambda r: r["verdict"] == "PYTHON" and r.get("construct") == "LOOP"),
    ]

    print("\n=== NEXUS-042 VALIDATION SUITE (15 INTEGRATED TESTS) ===", flush=True)
    ok_count = 0
    results = []
    for tid, prompt, check in tests:
        res = tril.handle_turn(prompt, allow_web=True)
        passed = bool(check(res))
        ok_count += int(passed)
        results.append({"id": tid, "route": res.get("route"), "verdict": res.get("verdict"), "passed": passed, "answer": res.get("answer", "")[:180]})
        print(f"  [{'PASS' if passed else 'FAIL'}] {tid} ({res.get('elapsed_seconds')}s) | {res.get('answer', '')[:125]}", flush=True)

    summary = {
        "version": "NEXUS-042-UNIFIED-CODE-ANALYZER",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {n: file_hash(ROOT / n) for n in ("nexus042_code_train.py", "nexus042_chat.py")},
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-042 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
    print(f"Summary saved: {summary_path}", flush=True)
    return summary_path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--train-code", action="store_true")
    ap.add_argument("--hlr-ckpt", type=Path, default=r34.DEFAULT_HLR_CKPT)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-042-UNIFIED-CODE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt")) if (ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").exists() else []
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if args.train_code or code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt")) if (ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").exists() else []
        code_ckpt = train_code_analyzer(device_str=args.device) if (args.train_code or not existing_c) else existing_c[-1]

    print(f"Loading TRIL-Nexus NEXUS-042 (Router + 1-Bit Code Analyzer + HRL Frontier + Academy + 1-Bit HLR)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    tril = UnifiedTRIL042(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_042(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
