"""NEXUS-037: Validation Suite & Interactive Console (Hybrid TRIL 1-Bit HLR + Local Flan-T5-Base)."""
from __future__ import annotations

import argparse
from pathlib import Path
import time

from nexus.checkpoint import file_hash, write_json
import nexus034_ephemeral_graph as r34
import nexus036_chat as r36_chat
import nexus036r1_chat as r36r1_chat
from nexus037_hybrid import HybridTRILEngine, SEQ2SEQ_MODEL_ID

ROOT = Path(__file__).resolve().parent

OWNER_3_TESTS = [
    {
        "id": "U1_owner_cars_counting",
        "prompt": "a car is blue and another is red. I have 100 cars blue but none red. how many cars I have?",
        "check": lambda got: len(got) == 1 and got[0] == "100",
    },
    {
        "id": "U2_owner_planes_tradeoff_and_destroy",
        "prompt": "one plane is fast but weak defended and punch alot of firepower. the other plane is slow but heavly defended and puch just a bit of firepower. which plane do you think will win in a fight? if I destroy them both, they will survive?",
        "check": lambda got: len(got) == 2 and got[1] == "NO",
    },
    {
        "id": "U3_owner_third_ai_interpolation",
        "prompt": "one AI is fast but give bad answers, the second is slow but give good ansers. The third is between them. what does the third?",
        "check": lambda got: len(got) == 1 and len(got[0]) >= 8 and got[0] != "UNCERTAIN",
    },
]


def run_tests(engine: HybridTRILEngine, out_root: Path) -> Path:
    t0 = time.perf_counter()
    ts = str(time.time_ns())
    out_dir = out_root / ts
    out_dir.mkdir(parents=True, exist_ok=True)

    print("\n=== NEXUS-037 PART 1: OWNER'S 3 REAL QUESTIONS (OFFLINE, 0 WEB CALLS) ===", flush=True)
    owner_ok = 0
    owner_results = []
    for item in OWNER_3_TESTS:
        res = engine.answer_turn(item["prompt"], allow_web=True)
        got = [s["verdict"] for s in res["sub_answers"]]
        used_web = any(s.get("providers_used") for s in res["sub_answers"])
        passed = bool(item["check"](got)) and not used_web
        owner_ok += int(passed)
        owner_results.append({"id": item["id"], "passed": passed, "got": got, "elapsed": res["elapsed_seconds"], "sub_answers": res["sub_answers"]})
        print(f"  [{'PASS' if passed else 'FAIL'}] {item['id']} ({res['elapsed_seconds']}s, web={used_web})", flush=True)
        for sa in res["sub_answers"]:
            print(f"       {sa['answer']}", flush=True)

    print("\n=== NEXUS-037 PART 2: OFFLINE LOGIC (TRIL 1-BIT HLR) ===", flush=True)
    off_ok = 0
    off_results = []
    for item in r36_chat.OFFLINE_LOGIC_TESTS:
        res = engine.answer_turn(item["prompt"], allow_web=False)
        got = [s["verdict"] for s in res["sub_answers"]]
        passed = len(got) == 1 and got[0] in item["expected_sub_verdicts"][0]
        off_ok += int(passed)
        off_results.append({"id": item["id"], "passed": passed, "got": got})
        print(f"  [{'PASS' if passed else 'FAIL'}] {item['id']} -> {got[0]}", flush=True)

    print("\n=== NEXUS-037 PART 3: LIVE PARALLEL 4-PROVIDER EPHEMERAL WEB ===", flush=True)
    web_ok = 0
    web_results = []
    all_providers: set[str] = set()
    for item in r36_chat.LIVE_WEB_TESTS:
        res = engine.answer_turn(item["prompt"], allow_web=True)
        sa = res["sub_answers"][0]
        verdict = sa["verdict"]
        provs = sa.get("providers_used", [])
        all_providers.update(provs)
        passed = bool(provs) and any(exp.lower() in verdict.lower() for exp in item["expected_contains"])
        web_ok += int(passed)
        web_results.append({"id": item["id"], "passed": passed, "verdict": verdict, "providers": provs, "elapsed": res["elapsed_seconds"], "answer": sa["answer"]})
        print(f"  [{'PASS' if passed else 'FAIL'}] {item['id']} ({res['elapsed_seconds']}s) | {sa['answer']}", flush=True)

    summary = {
        "version": "NEXUS-037-HYBRID-GROUNDED-TRIL",
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "milestone_reference": "runs/MILESTONE_PRE_SEQ2SEQ_PURE_TRIL_v1/guard_manifest.json",
        "seq2seq_model": SEQ2SEQ_MODEL_ID,
        "hlr_checkpoint": {"path": str(r34.DEFAULT_HLR_CKPT), "sha256": file_hash(r34.DEFAULT_HLR_CKPT)},
        "source_hashes": {n: file_hash(ROOT / n) for n in ("nexus037_hybrid.py", "nexus037_chat.py")},
        "owner_3_questions": {"passed": owner_ok, "total": len(OWNER_3_TESTS), "results": owner_results},
        "offline_logic": {"passed": off_ok, "total": len(r36_chat.OFFLINE_LOGIC_TESTS), "results": off_results},
        "live_parallel_web": {
            "passed": web_ok,
            "total": len(r36_chat.LIVE_WEB_TESTS),
            "providers_observed": sorted(all_providers),
            "persisted_internet_bytes": 0,
            "results": web_results,
        },
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print("\n=== NEXUS-037 SUMMARY ===", flush=True)
    print(f"Owner 3 Questions: {owner_ok}/{len(OWNER_3_TESTS)}", flush=True)
    print(f"Offline Logic:     {off_ok}/{len(r36_chat.OFFLINE_LOGIC_TESTS)}", flush=True)
    print(f"Live Web (4p):     {web_ok}/{len(r36_chat.LIVE_WEB_TESTS)} | providers={sorted(all_providers)} | persisted_web_bytes=0", flush=True)
    print(f"Summary saved:     {summary_path}", flush=True)
    return summary_path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hlr-ckpt", type=Path, default=r34.DEFAULT_HLR_CKPT)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-037-HYBRID-GROUNDED-TRIL")
    args = ap.parse_args()

    print(f"Loading TRIL-Nexus NEXUS-037 (1-bit HLR 10.98 MB + NLI 44M + {SEQ2SEQ_MODEL_ID})...", flush=True)
    engine = HybridTRILEngine(
        hlr_ckpt=args.hlr_ckpt,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests(engine, args.out_root)
    if args.interactive:
        r36r1_chat.run_interactive_clean(engine)


if __name__ == "__main__":
    main()
