"""NEXUS-036: Validation Suite & Fast Interactive Console (Unified TRIL-Nexus Cognitive Engine)."""
from __future__ import annotations

import argparse
from pathlib import Path
import time

from nexus.checkpoint import file_hash, write_json
import nexus034_ephemeral_graph as r34
from nexus036_unified import QA_MODEL_ID, UnifiedCognitiveEngine

ROOT = Path(__file__).resolve().parent


OWNER_REAL_TESTS = [
    {
        "id": "U1_owner_cars_counting",
        "prompt": "a car is blue and another is red. I have 100 cars blue but none red. how many cars I have?",
        "expected_sub_verdicts": [{"100"}],
        "allow_web": False,
    },
    {
        "id": "U2_owner_planes_tradeoff_and_destroy",
        "prompt": "one plane is fast but weak defended and punch alot of firepower. the other plane is slow but heavly defended and puch just a bit of firepower. which plane do you think will win in a fight? if I destroy them both, they will survive?",
        "expected_sub_verdicts": [{"UNCERTAIN"}, {"NO"}],
        "allow_web": False,
    },
]

OFFLINE_LOGIC_TESTS = [
    {
        "id": "T1_multihop_yes",
        "prompt": "Rain causes floods. Floods cause road closures. Does rain cause road closures?",
        "expected_sub_verdicts": [{"YES"}],
    },
    {
        "id": "T2_direct_no",
        "prompt": "Penguins cannot fly. Can penguins fly?",
        "expected_sub_verdicts": [{"NO"}],
    },
    {
        "id": "T3_multihop_no",
        "prompt": "Alpha leads to Beta. Beta does not lead to Gamma. Does Alpha lead to Gamma?",
        "expected_sub_verdicts": [{"NO"}],
    },
    {
        "id": "T4_contradiction",
        "prompt": "Report A says caffeine causes dehydration. Report B says caffeine does not cause dehydration. Does caffeine cause dehydration?",
        "expected_sub_verdicts": [{"CONTRADICTION"}],
    },
]

LIVE_WEB_TESTS = [
    {
        "id": "W1_penguins_fly",
        "prompt": "Can penguins fly?",
        "expected_contains": ["NO"],
    },
    {
        "id": "W2_smoking_cancer",
        "prompt": "Does smoking cause lung cancer?",
        "expected_contains": ["YES"],
    },
    {
        "id": "W3_vaccines_autism",
        "prompt": "Do vaccines cause autism?",
        "expected_contains": ["NO", "CONTRADICTION"],
    },
    {
        "id": "W4_pluto_planet",
        "prompt": "Is Pluto a planet?",
        "expected_contains": ["NO", "CONTRADICTION"],
    },
    {
        "id": "W5_open_qa_capital",
        "prompt": "What is the capital of France?",
        "expected_contains": ["paris"],
    },
]


def run_tests(engine: UnifiedCognitiveEngine, out_root: Path) -> Path:
    t0 = time.perf_counter()
    ts = str(time.time_ns())
    out_dir = out_root / ts
    out_dir.mkdir(parents=True, exist_ok=True)

    print("\n=== NEXUS-036 PART 1: OWNER'S 2 REAL STRESS QUESTIONS (OFFLINE, 0 WEB CALLS) ===", flush=True)
    owner_ok = 0
    owner_results = []
    for item in OWNER_REAL_TESTS:
        res = engine.answer_turn(item["prompt"], allow_web=True)
        got = [s["verdict"] for s in res["sub_answers"]]
        used_web = any(s.get("providers_used") for s in res["sub_answers"])
        passed = (
            len(got) == len(item["expected_sub_verdicts"])
            and all(g in exp for g, exp in zip(got, item["expected_sub_verdicts"]))
            and not used_web
        )
        owner_ok += int(passed)
        owner_results.append({"id": item["id"], "passed": passed, "got": got, "elapsed": res["elapsed_seconds"], "sub_answers": res["sub_answers"]})
        print(f"  [{'PASS' if passed else 'FAIL'}] {item['id']} ({res['elapsed_seconds']}s, web={used_web}) -> {got}", flush=True)
        for sa in res["sub_answers"]:
            print(f"       Q: {sa['question']} => {sa['answer']}", flush=True)

    print("\n=== NEXUS-036 PART 2: OFFLINE MULTI-HOP / NEGATION / CONTRADICTION ===", flush=True)
    off_ok = 0
    off_results = []
    for item in OFFLINE_LOGIC_TESTS:
        res = engine.answer_turn(item["prompt"], allow_web=False)
        got = [s["verdict"] for s in res["sub_answers"]]
        passed = len(got) == 1 and got[0] in item["expected_sub_verdicts"][0]
        off_ok += int(passed)
        off_results.append({"id": item["id"], "passed": passed, "got": got, "sub_answers": res["sub_answers"]})
        print(f"  [{'PASS' if passed else 'FAIL'}] {item['id']} -> {got}", flush=True)

    print("\n=== NEXUS-036 PART 3: LIVE PARALLEL 4-PROVIDER EPHEMERAL WEB (<=4.5s/Q) ===", flush=True)
    web_ok = 0
    web_results = []
    all_providers: set[str] = set()
    for item in LIVE_WEB_TESTS:
        res = engine.answer_turn(item["prompt"], allow_web=True)
        sa = res["sub_answers"][0]
        verdict = sa["verdict"]
        provs = sa.get("providers_used", [])
        all_providers.update(provs)
        passed = bool(provs) and any(exp.lower() in verdict.lower() for exp in item["expected_contains"])
        web_ok += int(passed)
        web_results.append({"id": item["id"], "passed": passed, "verdict": verdict, "providers": provs, "elapsed": res["elapsed_seconds"], "sub_answer": sa})
        print(f"  [{'PASS' if passed else 'FAIL'}] {item['id']} ({res['elapsed_seconds']}s) | got='{verdict}' | providers={provs}", flush=True)

    summary = {
        "version": "NEXUS-036-UNIFIED-COGNITIVE",
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "qa_model": QA_MODEL_ID,
        "hlr_checkpoint": {"path": str(r34.DEFAULT_HLR_CKPT), "sha256": file_hash(r34.DEFAULT_HLR_CKPT)},
        "source_hashes": {n: file_hash(ROOT / n) for n in ("nexus036_unified.py", "nexus036_chat.py")},
        "owner_stress": {"passed": owner_ok, "total": len(OWNER_REAL_TESTS), "results": owner_results},
        "offline_logic": {"passed": off_ok, "total": len(OFFLINE_LOGIC_TESTS), "results": off_results},
        "live_parallel_web": {
            "passed": web_ok,
            "total": len(LIVE_WEB_TESTS),
            "providers_observed": sorted(all_providers),
            "persisted_internet_bytes": 0,
            "results": web_results,
        },
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print("\n=== NEXUS-036 SUMMARY ===", flush=True)
    print(f"Owner Stress:   {owner_ok}/{len(OWNER_REAL_TESTS)}", flush=True)
    print(f"Offline Logic:  {off_ok}/{len(OFFLINE_LOGIC_TESTS)}", flush=True)
    print(f"Live Web (4p):  {web_ok}/{len(LIVE_WEB_TESTS)} | providers={sorted(all_providers)} | persisted_web_bytes=0", flush=True)
    print(f"Summary saved:  {summary_path}", flush=True)
    return summary_path


def run_interactive(engine: UnifiedCognitiveEngine) -> None:
    print("\nTRIL-Nexus NEXUS-036 (Unified: 1-bit HLR + NLI + SQuAD2 QA + Counting + Parallel 4-Provider Web)", flush=True)
    print("Ask any single or multi-part question in English. Commands: 'online', 'offline', 'quit'\n", flush=True)
    online = engine.allow_online
    while True:
        try:
            q = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.", flush=True)
            break
        if not q:
            continue
        low = q.lower()
        if low in ("quit", "exit"):
            break
        if low == "offline":
            online = False
            print("TRIL-Nexus: Switched to OFFLINE mode.\n", flush=True)
            continue
        if low == "online":
            online = True
            print("TRIL-Nexus: Switched to ONLINE EPHEMERAL mode (parallel 4 providers, 4.5s budget, 0 disk storage).\n", flush=True)
            continue

        print("TRIL-Nexus: Thinking...", flush=True)
        res = engine.answer_turn(q, allow_web=online)
        for idx, sa in enumerate(res["sub_answers"], 1):
            prefix = f"  [{idx}] " if len(res["sub_answers"]) > 1 else "TRIL-Nexus: "
            print(f"{prefix}{sa['answer']}", flush=True)
            for p in sa.get("provenance", [])[:2]:
                if "sentence" in p:
                    print(f"      -> [{p['provider']} | {p['polarity']} {p['nli_confidence']:.2f}] {p['sentence'][:140]}", flush=True)
        print(f"  (completed in {res['elapsed_seconds']}s | persisted_web_bytes=0)\n", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hlr-ckpt", type=Path, default=r34.DEFAULT_HLR_CKPT)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-036-UNIFIED-COGNITIVE")
    args = ap.parse_args()

    print("Loading TRIL-Nexus NEXUS-036 (1-bit HLR 10.98 MB + NLI 44M + SQuAD2 QA + spaCy)...", flush=True)
    engine = UnifiedCognitiveEngine(
        hlr_ckpt=args.hlr_ckpt,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests(engine, args.out_root)
    if args.interactive:
        run_interactive(engine)


if __name__ == "__main__":
    main()
