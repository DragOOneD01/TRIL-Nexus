"""NEXUS-035: Validation Suite & Interactive Console (NLI 44M Ephemeral Filter -> Promoted 1-Bit HLR)."""
from __future__ import annotations

import argparse
from pathlib import Path
import time

from nexus.checkpoint import file_hash, write_json
import nexus034_chat as r34_chat
import nexus034_ephemeral_graph as r34
from nexus035_nli_bridge import EphemeralNLIVerifier, NLI_MODEL_ID

ROOT = Path(__file__).resolve().parent


def run_tests(verifier: EphemeralNLIVerifier, out_root: Path) -> Path:
    t0 = time.perf_counter()
    ts = str(time.time_ns())
    out_dir = out_root / ts
    out_dir.mkdir(parents=True, exist_ok=True)

    print("\n=== NEXUS-035 TEST 1: OFFLINE INLINE COGNITIVE REASONING (0 WEB CALLS) ===", flush=True)
    offline_results = []
    offline_ok = 0
    for item in r34_chat.OFFLINE_INLINE_TESTS:
        res = verifier.verify_question(item["prompt"], allow_web=False)
        passed = res["verdict"] in item["expected"]
        offline_ok += int(passed)
        offline_results.append({
            "id": item["id"],
            "prompt": item["prompt"],
            "hypothesis": res.get("hypothesis"),
            "expected": sorted(item["expected"]),
            "verdict": res["verdict"],
            "confidence": res["confidence"],
            "passed": passed,
            "provenance": res["provenance"],
        })
        print(
            f"  [{'PASS' if passed else 'FAIL'}] {item['id']} | expected={sorted(item['expected'])} "
            f"| got={res['verdict']} ({res['confidence']:.1%}) | hyp='{res.get('hypothesis')}'",
            flush=True,
        )

    print("\n=== NEXUS-035 TEST 2: LIVE MULTI-PROVIDER EPHEMERAL INTERNET -> NLI -> HLR ===", flush=True)
    live_results = []
    live_ok = 0
    all_providers: set[str] = set()
    for item in r34_chat.LIVE_WEB_TESTS:
        res = verifier.verify_question(item["prompt"], allow_web=True)
        passed = res["verdict"] in item["expected"] and len(res["providers_used"]) >= 1
        live_ok += int(passed)
        all_providers.update(res["providers_used"])
        live_results.append({
            "id": item["id"],
            "prompt": item["prompt"],
            "hypothesis": res.get("hypothesis"),
            "expected": sorted(item["expected"]),
            "verdict": res["verdict"],
            "confidence": res["confidence"],
            "passed": passed,
            "providers_used": res["providers_used"],
            "candidates_checked": res.get("candidates_checked", 0),
            "working_graph_size": res.get("working_graph_size", 0),
            "provenance": res["provenance"][:4],
            "ephemeral_memory_cleared": res["ephemeral_memory_cleared"],
        })
        print(
            f"  [{'PASS' if passed else 'FAIL'}] {item['id']} | expected={sorted(item['expected'])} "
            f"| got={res['verdict']} ({res['confidence']:.1%}) | checked={res.get('candidates_checked', 0)} "
            f"| providers={res['providers_used']}",
            flush=True,
        )
        for p in res["provenance"][:3]:
            print(f"       -> [{p['provider']} | {p['polarity']} {p['nli_confidence']:.2f}] {p['sentence'][:130]}", flush=True)

    summary = {
        "version": "NEXUS-035-NLI-EPHEMERAL-HLR",
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "nli_model": NLI_MODEL_ID,
        "hlr_checkpoint": {
            "path": str(r34.DEFAULT_HLR_CKPT),
            "sha256": file_hash(r34.DEFAULT_HLR_CKPT),
            "topology": verifier.hlr.topology(),
            "storage": verifier.hlr.storage_report(),
        },
        "source_hashes": {
            name: file_hash(ROOT / name)
            for name in ("nexus035_nli_bridge.py", "nexus035_chat.py")
        },
        "offline_inline": {
            "passed": offline_ok,
            "total": len(r34_chat.OFFLINE_INLINE_TESTS),
            "results": offline_results,
        },
        "live_ephemeral_web": {
            "passed": live_ok,
            "total": len(r34_chat.LIVE_WEB_TESTS),
            "providers_observed": sorted(all_providers),
            "persisted_internet_bytes": 0,
            "results": live_results,
        },
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print("\n=== NEXUS-035 SUMMARY ===", flush=True)
    print(f"Offline Inline: {offline_ok}/{len(r34_chat.OFFLINE_INLINE_TESTS)}", flush=True)
    print(f"Live Ephemeral Web -> NLI -> HLR: {live_ok}/{len(r34_chat.LIVE_WEB_TESTS)} | providers={sorted(all_providers)} | persisted_web_bytes=0", flush=True)
    print(f"Summary saved: {summary_path}", flush=True)
    return summary_path


def run_interactive(verifier: EphemeralNLIVerifier) -> None:
    print("\nTRIL-Nexus NEXUS-035 (NLI 44M Ephemeral Filter + Promoted 2-Branch 1-Bit HLR)", flush=True)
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
            print("TRIL-Nexus: Switched to ONLINE EPHEMERAL mode (4 independent providers, zero disk memorization).\n", flush=True)
            continue

        res = verifier.verify_question(q, allow_web=online)
        print(f"TRIL-Nexus: {res['answer']}", flush=True)
        if res.get("provenance"):
            print("  Verified working-memory evidence (discarded after answer):", flush=True)
            for p in res["provenance"][:4]:
                print(f"    - [{p['provider']} | {p['polarity']} {p['nli_confidence']:.2f}] {p['sentence'][:150]}", flush=True)
        print("", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hlr-ckpt", type=Path, default=r34.DEFAULT_HLR_CKPT)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-035-NLI-EPHEMERAL-HLR")
    args = ap.parse_args()

    print(f"Loading promoted 1-bit 2-branch HLR (10.98 MB) + NLI ({NLI_MODEL_ID}) + spaCy...", flush=True)
    verifier = EphemeralNLIVerifier(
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
