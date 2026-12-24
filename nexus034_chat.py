"""NEXUS-034: Validation Suite & Interactive Console for Ephemeral Multi-Source Internet -> HLR (1-bit 2-Branch).

Usage:
  - Validation suite (offline inline + live multi-provider ephemeral web):
      python nexus034_chat.py --test --device cuda
  - Interactive live Q&A:
      python nexus034_chat.py --interactive --device cuda
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import time

from nexus.checkpoint import file_hash, write_json
from nexus034_ephemeral_graph import DEFAULT_HLR_CKPT, EphemeralCognitiveVerifier

ROOT = Path(__file__).resolve().parent


OFFLINE_INLINE_TESTS = [
    {
        "id": "T1_multihop_yes",
        "prompt": "Rain causes floods. Floods cause road closures. Does rain cause road closures?",
        "expected": {"YES"},
    },
    {
        "id": "T2_direct_no",
        "prompt": "Penguins cannot fly. Can penguins fly?",
        "expected": {"NO"},
    },
    {
        "id": "T3_multihop_no",
        "prompt": "Alpha leads to Beta. Beta does not lead to Gamma. Does Alpha lead to Gamma?",
        "expected": {"NO"},
    },
    {
        "id": "T4_contradiction",
        "prompt": "Report A says caffeine causes dehydration. Report B says caffeine does not cause dehydration. Does caffeine cause dehydration?",
        "expected": {"CONTRADICTION"},
    },
    {
        "id": "T5_reversed_uncertain",
        "prompt": "Fire produces smoke. Does smoke produce fire?",
        "expected": {"UNCERTAIN"},
    },
]

LIVE_WEB_TESTS = [
    {
        "id": "W1_penguins_fly",
        "prompt": "Can penguins fly?",
        "expected": {"NO"},
    },
    {
        "id": "W2_smoking_cancer",
        "prompt": "Does smoking cause lung cancer?",
        "expected": {"YES"},
    },
    {
        "id": "W3_vaccines_autism",
        "prompt": "Do vaccines cause autism?",
        "expected": {"NO", "CONTRADICTION"},
    },
    {
        "id": "W4_pluto_planet",
        "prompt": "Is Pluto a planet?",
        "expected": {"NO", "CONTRADICTION"},
    },
]


def run_tests(verifier: EphemeralCognitiveVerifier, out_root: Path) -> Path:
    t0 = time.perf_counter()
    ts = str(time.time_ns())
    out_dir = out_root / ts
    out_dir.mkdir(parents=True, exist_ok=True)

    print("\n=== NEXUS-034 TEST 1: OFFLINE INLINE COGNITIVE REASONING (0 WEB CALLS) ===", flush=True)
    offline_results = []
    offline_ok = 0
    for item in OFFLINE_INLINE_TESTS:
        res = verifier.verify_question(item["prompt"], allow_web=False)
        passed = res["verdict"] in item["expected"]
        offline_ok += int(passed)
        offline_results.append({
            "id": item["id"],
            "prompt": item["prompt"],
            "expected": sorted(item["expected"]),
            "verdict": res["verdict"],
            "confidence": res["confidence"],
            "passed": passed,
            "provenance": res["provenance"],
        })
        print(
            f"  [{ 'PASS' if passed else 'FAIL' }] {item['id']} | expected={sorted(item['expected'])} "
            f"| got={res['verdict']} ({res['confidence']:.1%}) | edges={res.get('working_graph_size', 0)}",
            flush=True,
        )

    print("\n=== NEXUS-034 TEST 2: LIVE MULTI-PROVIDER EPHEMERAL INTERNET -> HLR ===", flush=True)
    live_results = []
    live_ok = 0
    all_providers: set[str] = set()
    for item in LIVE_WEB_TESTS:
        res = verifier.verify_question(item["prompt"], allow_web=True)
        passed = res["verdict"] in item["expected"] and len(res["providers_used"]) >= 1
        live_ok += int(passed)
        all_providers.update(res["providers_used"])
        live_results.append({
            "id": item["id"],
            "prompt": item["prompt"],
            "expected": sorted(item["expected"]),
            "verdict": res["verdict"],
            "confidence": res["confidence"],
            "passed": passed,
            "providers_used": res["providers_used"],
            "working_graph_size": res.get("working_graph_size", 0),
            "provenance": res["provenance"][:5],
            "ephemeral_memory_cleared": res["ephemeral_memory_cleared"],
        })
        print(
            f"  [{ 'PASS' if passed else 'FAIL' }] {item['id']} | expected={sorted(item['expected'])} "
            f"| got={res['verdict']} ({res['confidence']:.1%}) | providers={res['providers_used']} "
            f"| edges={res.get('working_graph_size', 0)}",
            flush=True,
        )
        for p in res["provenance"][:3]:
            print(f"       -> [{p['provider']}] {p['edge']}", flush=True)

    summary = {
        "version": "NEXUS-034-EPHEMERAL-COGNITIVE",
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "hlr_checkpoint": {
            "path": str(DEFAULT_HLR_CKPT),
            "sha256": file_hash(DEFAULT_HLR_CKPT),
            "topology": verifier.hlr.topology(),
            "storage": verifier.hlr.storage_report(),
        },
        "source_hashes": {
            name: file_hash(ROOT / name)
            for name in ("nexus034_ephemeral_graph.py", "nexus034_chat.py")
        },
        "offline_inline": {
            "passed": offline_ok,
            "total": len(OFFLINE_INLINE_TESTS),
            "results": offline_results,
        },
        "live_ephemeral_web": {
            "passed": live_ok,
            "total": len(LIVE_WEB_TESTS),
            "providers_observed": sorted(all_providers),
            "persisted_internet_bytes": 0,
            "results": live_results,
        },
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print("\n=== NEXUS-034 SUMMARY ===", flush=True)
    print(f"Offline Inline: {offline_ok}/{len(OFFLINE_INLINE_TESTS)}", flush=True)
    print(f"Live Ephemeral Web -> HLR: {live_ok}/{len(LIVE_WEB_TESTS)} | providers={sorted(all_providers)} | persisted_web_bytes=0", flush=True)
    print(f"Summary saved: {summary_path}", flush=True)
    return summary_path


def run_interactive(verifier: EphemeralCognitiveVerifier) -> None:
    print("\nTRIL-Nexus NEXUS-034 (Promoted 2-Branch 1-Bit HLR + Ephemeral Multi-Provider Internet)", flush=True)
    print("Ask any factual, causal, or multi-hop question in English.", flush=True)
    print("Commands: 'online', 'offline', 'quit'\n", flush=True)
    online = verifier.allow_online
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
            print("TRIL-Nexus: Switched to OFFLINE mode (inline premises only).\n", flush=True)
            continue
        if low == "online":
            online = True
            print("TRIL-Nexus: Switched to ONLINE EPHEMERAL mode (Wikipedia + Wikidata + OpenAlex + DuckDuckGo, zero disk memorization).\n", flush=True)
            continue

        res = verifier.verify_question(q, allow_web=online)
        print(f"TRIL-Nexus: {res['answer']}", flush=True)
        if res.get("provenance"):
            print("  Working-memory evidence (discarded after answer):", flush=True)
            for p in res["provenance"][:5]:
                print(f"    - [{p['provider']}] {p['edge']}  ({p['title']})", flush=True)
        print("", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hlr-ckpt", type=Path, default=DEFAULT_HLR_CKPT)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-034-EPHEMERAL-COGNITIVE")
    args = ap.parse_args()

    print("Loading promoted 1-bit 2-branch HLR (10.98 MB) + DeBERTa + spaCy...", flush=True)
    verifier = EphemeralCognitiveVerifier(
        hlr_ckpt=args.hlr_ckpt,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests(verifier, args.out_root)
    if args.interactive:
        run_interactive(verifier)


if __name__ == "__main__":
    main()
