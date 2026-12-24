"""NEXUS-036R1: Clean Human-Readable Validation Suite & Interactive Console."""
from __future__ import annotations

import argparse
from pathlib import Path

import nexus034_ephemeral_graph as r34
import nexus036_chat as r36_chat
from nexus036r1_unified import UnifiedCognitiveEngineR1

ROOT = Path(__file__).resolve().parent


def run_interactive_clean(engine: UnifiedCognitiveEngineR1) -> None:
    print("\nTRIL-Nexus NEXUS-036R1 (Promoted 1-Bit HLR + NLI + SQuAD2 QA + Parallel Ephemeral Web)", flush=True)
    print("Ask any question in English. Commands: 'online', 'offline', 'quit'\n", flush=True)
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
            print("TRIL-Nexus: Offline mode enabled.\n", flush=True)
            continue
        if low == "online":
            online = True
            print("TRIL-Nexus: Online ephemeral mode enabled (4 sources, 0 disk storage).\n", flush=True)
            continue

        res = engine.answer_turn(q, allow_web=online)
        for idx, sa in enumerate(res["sub_answers"], 1):
            if len(res["sub_answers"]) > 1:
                print(f"  Q{idx}: {sa['question']}", flush=True)
                print(f"  {sa['answer']}", flush=True)
            else:
                print(f"TRIL-Nexus: {sa['answer']}", flush=True)
            for p in sa.get("provenance", [])[:2]:
                if "sentence" in p:
                    print(f"    Evidence ({p['provider']}, {p['polarity']}): {p['sentence'][:150]}", flush=True)
        print(f"  [{res['elapsed_seconds']}s | 0 web bytes saved]\n", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hlr-ckpt", type=Path, default=r34.DEFAULT_HLR_CKPT)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-036R1-UNIFIED-COGNITIVE")
    args = ap.parse_args()

    print("Loading TRIL-Nexus NEXUS-036R1...", flush=True)
    engine = UnifiedCognitiveEngineR1(
        hlr_ckpt=args.hlr_ckpt,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        r36_chat.run_tests(engine, args.out_root)
    if args.interactive:
        run_interactive_clean(engine)


if __name__ == "__main__":
    main()
