"""NEXUS-040R3: 100% Native Unified TRIL-Nexus + Natural 'learn <topic> please' Domain Study.

Reuses nexus040r2_unified_native without modifying any prior delivered files.
Adds natural domain-study command matching for 'learn <topic> [please]' (e.g. 'learn python please')
while keeping 'learn this: <fact>' for explicit user-taught Academy rules.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import time
from typing import Any

from nexus.checkpoint import file_hash, write_json
import nexus034_ephemeral_graph as r34
import nexus040_unified_native as base040
import nexus040r2_unified_native as base040r2

ROOT = Path(__file__).resolve().parent

LEARN_TOPIC_RE = re.compile(
    r"^\s*(?:please\s+)?learn\s+(?!this\b)(?:about\s+)?(.+?)(?:\s+please)?[.?!\s]*$",
    re.I,
)


class UnifiedNativeTRILR3(base040r2.UnifiedNativeTRILR2):
    def handle_turn(self, text: str, allow_web: bool | None = None) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = text.strip()

        # Match natural 'learn python please' / 'please learn quantum mechanics' -> ephemeral Academy domain study!
        m_topic = LEARN_TOPIC_RE.match(raw)
        if m_topic:
            topic = m_topic.group(1).strip()
            if 1 <= len(topic.split()) <= 5:
                res = self.academy.deepen_domain(topic, self.cognitive.fetch_ephemeral_web_parallel)
                res["elapsed_seconds"] = round(time.perf_counter() - t0, 2)
                return res

        return super().handle_turn(text, allow_web=allow_web)


def run_tests_r3(tril: UnifiedNativeTRILR3, out_root: Path) -> Path:
    t0 = time.perf_counter()
    out_dir = out_root / str(time.time_ns())
    out_dir.mkdir(parents=True, exist_ok=True)

    tests = [
        ("T1_greeting", "hello", lambda r: r["route"] == "CONVERSATION_GREETING"),
        ("T2_capabilities", "can you code something?", lambda r: r["route"] == "CONVERSATION_CAPABILITIES"),
        ("T3_owner_cars", "a car is blue and another is red. I have 100 cars blue but none red. how many cars I have?", lambda r: r["verdict"] == ["100"]),
        ("T4_owner_planes_and_destroy", "one plane is fast but weak defended and punch alot of firepower. the other plane is slow but heavly defended and puch just a bit of firepower. which plane do you think will win in a fight? if I destroy them both, they will survive?", lambda r: r["verdict"] == ["TRADEOFF", "NO"]),
        ("T5_owner_third_ai", "one AI is fast but give bad answers, the second is slow but give good ansers. The third is between them. what does the third?", lambda r: len(r["verdict"]) == 1 and "medium" in r["verdict"][0].lower()),
        ("T6_learn_this", "learn this: Hyperion is a moon of Saturn.", lambda r: r["verdict"] == "LEARNED"),
        ("T7_recall_learned", "Is Hyperion a moon of Saturn?", lambda r: r["verdict"] == ["YES"]),
        ("T8_code_4langs_sandbox", "write code to filter positive numbers, square them, and compute their sum", lambda r: r["route"] == "HRL_FRONTIER_ALGOIR_CODE" and r["sandbox"]["pass"]),
        ("T9_deepen_domain_live", "deepen aerodynamics", lambda r: r["route"] == "ACADEMY_DEEPEN_DOMAIN" and r["notes_count"] >= 1 and r["persisted_internet_bytes"] == 0),
        ("T10_owner_compliment_sqrt", "you seems to be smart. calculate me please square root of 1440", lambda r: r["route"] == "NATIVE_MATH_ENGINE" and r["verdict"].startswith("37.9473")),
        ("T11_learn_python_please", "learn python please", lambda r: r["route"] == "ACADEMY_DEEPEN_DOMAIN" and r["notes_count"] >= 1 and r["persisted_internet_bytes"] == 0),
    ]

    print("\n=== NEXUS-040R3 UNIFIED 100% NATIVE TRIL VALIDATION SUITE (11 TESTS) ===", flush=True)
    ok_count = 0
    results = []
    for tid, prompt, check in tests:
        res = tril.handle_turn(prompt, allow_web=True)
        passed = bool(check(res))
        ok_count += int(passed)
        results.append({"id": tid, "route": res.get("route"), "verdict": res.get("verdict"), "elapsed": res.get("elapsed_seconds"), "passed": passed})
        print(f"  [{'PASS' if passed else 'FAIL'}] {tid} ({res.get('elapsed_seconds')}s) | route={res.get('route')} | verdict={res.get('verdict')}", flush=True)

    summary = {
        "version": "NEXUS-040R3-UNIFIED-NATIVE-LEARN",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {"nexus040r3_unified_native.py": file_hash(ROOT / "nexus040r3_unified_native.py")},
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-040R3 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
    print(f"Summary saved: {summary_path}", flush=True)
    return summary_path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hlr-ckpt", type=Path, default=r34.DEFAULT_HLR_CKPT)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-040R3-UNIFIED-NATIVE")
    args = ap.parse_args()

    print("Loading TRIL-Nexus NEXUS-040R3 (100% Native: HRL Frontier + Academy + 1-bit HLR + AlgoIR + Math)...", flush=True)
    journal = (args.out_root / f"test_journal_{time.time_ns()}.jsonl") if args.test and not args.interactive else (args.out_root / "academy_learned_rules.jsonl")
    tril = UnifiedNativeTRILR3(
        hlr_ckpt=args.hlr_ckpt,
        journal_path=journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_r3(tril, args.out_root)
    if args.interactive:
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
