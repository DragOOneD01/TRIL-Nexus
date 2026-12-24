"""NEXUS-072: Clean NEXUS-069 Baseline + Intensive English Academy ConceptEncoder (`selected_072.pt`).

Preserves 100% of the clean NEXUS-069 runtime (`nexus069_chat._build_unified_tril_069`, zero edits to 069!)
and adds:
  - `--compare`: prints the exact side-by-side `069/A1 BEFORE` vs `072 AFTER` comparison report.
  - `/english <query> | <opt1> ; <opt2> ; <opt3>`: live comparative semantic probe comparing
    the `069/A1` baseline ConceptEncoder vs the newly trained `NEXUS-072` Intensive English encoder!
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import torch
import torch.nn.functional as F

import nexus013dar8 as cart
import nexus014a as academy
import nexus014br3 as br3
import nexus069_chat as base069
import nexus072_academy_english as ac72

ROOT = Path(__file__).resolve().parent


@torch.no_grad()
def _probe_english_pair(
    a1_model: torch.nn.Module,
    n72_model: torch.nn.Module,
    mem: dict,
    device: torch.device,
    raw_cmd: str,
) -> str:
    if "|" not in raw_cmd:
        return "Usage: /english <statement or question> | <option 1> ; <option 2> [; <option 3>]"
    q_part, opts_part = raw_cmd.split("|", 1)
    query = q_part.strip()
    opts = [o.strip() for o in opts_part.split(";") if o.strip()]
    if len(opts) < 2:
        return "Provide at least 2 options separated by `;`."
    r1 = academy.r1
    row = [{"query": query, "options": opts, "label": 0}]
    s_a1 = F.softmax(ac72._score_mcq(a1_model, r1, row, device, mem)[0], dim=-1).cpu().tolist()
    s_72 = F.softmax(ac72._score_mcq(n72_model, r1, row, device, mem)[0], dim=-1).cpu().tolist()
    best_a1 = int(max(range(len(opts)), key=lambda i: s_a1[i]))
    best_72 = int(max(range(len(opts)), key=lambda i: s_72[i]))
    lines = [
        f"[NEXUS-072 Live ConceptEncoder Comparison]",
        f"  Query: `{query}`",
        f"  • 069/A1 Baseline Pick : **{opts[best_a1]}** (probs={[round(x, 3) for x in s_a1]})",
        f"  • NEXUS-072 B1 Pick    : **{opts[best_72]}** (probs={[round(x, 3) for x in s_72]})",
    ]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-072: Clean NEXUS-069 + Intensive English Academy ConceptEncoder")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--compare", action="store_true", help="Print 069/A1 vs NEXUS-072 comparison report and exit")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args()

    comp_path = ac72.DEFAULT_RUN_DIR / "comparison_069_vs_072.json"
    if args.compare:
        if not comp_path.exists():
            print(f"Comparison report not found at `{comp_path}`. Run training first:\n  .\\.venv-neural\\Scripts\\python.exe nexus072_academy_english.py --device cuda")
            return 1
        print(comp_path.read_text(encoding="utf-8"))
        return 0

    if not ac72.DEFAULT_CKPT.exists():
        raise FileNotFoundError(
            f"NEXUS-072 checkpoint not found at `{ac72.DEFAULT_CKPT}`. Run training first:\n"
            f"  .\\.venv-neural\\Scripts\\python.exe nexus072_academy_english.py --device cuda"
        )

    dev = torch.device(args.device if (args.device == "cpu" or torch.cuda.is_available()) else "cpu")
    a1_model, _ = ac72._load_a1_encoder(dev)
    ckpt72 = torch.load(ac72.DEFAULT_CKPT, map_location="cpu", weights_only=True)
    n72_model = cart.encode_model(ckpt72["state"], dev)
    _, _, wn_mem = ac72._load_wordnet_replay()

    run_dir = ROOT / "runs" / "NEXUS-072-CHAT"
    run_dir.mkdir(parents=True, exist_ok=True)
    print("Loading NEXUS-072 (Clean NEXUS-069 Baseline + Trained 072 Intensive English ConceptEncoder)...")
    tril = base069._build_unified_tril_069(
        router_ckpt=None,
        code_ckpt=None,
        hlr_ckpt=None,
        device=args.device,
        journal_path=run_dir / "journal.json",
        profile_path=run_dir / "profile.json",
        allow_online=not args.offline,
    )

    if args.once is not None:
        if args.once.strip().lower().startswith("/english "):
            print(_probe_english_pair(a1_model, n72_model, wn_mem, dev, args.once.strip()[9:]))
            return 0
        res = tril.handle_turn(args.once)
        print(f"TRIL-Nexus (NEXUS-072 | {res.get('route')} | {res.get('elapsed_seconds', 0)}s):")
        print(res.get("answer", ""))
        return 0

    print("NEXUS-072 ready! Commands: '/english <query> | <opt1> ; <opt2> ; <opt3>', '/compare', 'exit'.")
    while True:
        try:
            line = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting NEXUS-072.")
            return 0
        if not line:
            continue
        if line.lower() in ("exit", "quit", "/exit", "/quit"):
            print("Exiting NEXUS-072.")
            return 0
        if line.lower() == "/compare" and comp_path.exists():
            rep = json.loads(comp_path.read_text(encoding="utf-8"))
            print(json.dumps({"wordnet_retention": rep["wordnet_retention"], "overall_b1": rep["overall_b1"], "per_lesson": rep["per_lesson_comparison"]}, indent=2))
            continue
        if line.lower().startswith("/english "):
            print(_probe_english_pair(a1_model, n72_model, wn_mem, dev, line[9:]))
            continue
        res = tril.handle_turn(line)
        print(f"TRIL-Nexus (NEXUS-072 | {res.get('route')} | {res.get('elapsed_seconds', 0)}s):")
        print(res.get("answer", ""))


if __name__ == "__main__":
    sys.exit(main())
