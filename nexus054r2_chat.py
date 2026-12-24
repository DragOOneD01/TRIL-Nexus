"""NEXUS-054R2: Flexible Procedural Code-Cue Matching in TRIL-ProgIR ('design and write me a C++ code...').

Reuses NEXUS-054R1 without modifying any prior delivered files (zero foreign LLMs, zero hardcoded
answers, zero internet bytes persisted to disk):
  1. Relaxes the brittle verb-adjacency check in `parse_procedural_spec` so ANY natural phrasing
     combining a state-transition (`takes/moves N <entities> from <A> to <B>`) with a coding/language
     cue (`C++ / Python / JavaScript / PowerShell / code / function / program / script`) enters
     `TRIL-ProgIR` cleanly (including 'design and write me a C++ code which takes 10 objects...').
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import time
from typing import Any

import nexus034_ephemeral_graph as r34
import nexus040_unified_native as base040
import nexus041_router_train as r41_train
import nexus042_code_train as r42_train
import nexus051_project_inspector as insp51
import nexus054_prog_ir as prog54
import nexus054r1_chat as base054r1

ROOT = Path(__file__).resolve().parent

ANY_CODE_CUE_RE = re.compile(
    r"(?:c\+\+|\b(?:cpp|python|javascript|powershell|function|program|method|routine|code|script)\b)",
    re.I,
)


def parse_procedural_spec_flexible(raw: str) -> prog54.ProceduralSpec | None:
    norm = prog54._normalize_proc_text(raw)
    if not ANY_CODE_CUE_RE.search(norm):
        return None
    m = prog54.MOVE_TRANSITION_RE.search(norm)
    if not m:
        return None

    count = max(1, min(10_000, int(m.group(1))))
    ent_pl = m.group(2).strip()
    ent_sg = prog54._singularize(ent_pl)
    start_loc = m.group(3).strip()
    end_loc = m.group(4).strip()

    wp_m = prog54.WAYPOINT_RE.search(norm)
    waypoint = wp_m.group(1).strip() if wp_m else None
    if waypoint and waypoint.lower() in ("the", "an", "a", "this", "obstacle"):
        waypoint = None

    has_obs = bool(prog54.OBSTACLE_RE.search(norm))
    impassable = bool(prog54.IMPASSABLE_RE.search(norm))
    no_detour = bool(prog54.NO_DETOUR_RE.search(norm))

    return prog54.ProceduralSpec(
        language=prog54._detect_lang(norm),
        count=count,
        entity_plural=ent_pl,
        entity_singular=ent_sg,
        start_loc=start_loc,
        end_loc=end_loc,
        waypoint=waypoint,
        has_obstacle=has_obs,
        obstacle_passable=not impassable,
        allow_detour=not no_detour,
    )


class UnifiedTRIL054R2(base054r1.UnifiedTRIL054R1):
    def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = base054r1._fix_typos_54r1(text)

        spec = parse_procedural_spec_flexible(raw)
        if spec is not None:
            atoms = prog54.plan_code_atoms(spec)
            plan = prog54.verify_prog_atoms_in_sandbox(spec, atoms)
            if plan.coherence_verified:
                if spec.language == "python":
                    code_block = f"```python\n{prog54._emit_python_from_atoms(spec)}\n```"
                    lang_label = "Python"
                else:
                    code_block = f"```cpp\n{prog54._emit_cpp17_from_atoms(spec)}\n```"
                    lang_label = "C++17"
                atom_chain = " -> ".join(plan.atoms)
                if not _is_retry:
                    self.prev_user_turn = raw
                return {
                    "route": "TRIL_PROG_IR_CODE_ATOMS",
                    "verdict": "VERIFIED_COHERENT_PROGRAM",
                    "language": spec.language,
                    "verified": True,
                    "atoms": plan.atoms,
                    "sandbox_summary": plan.sandbox_summary,
                    "elapsed_seconds": round(time.perf_counter() - t0, 4),
                    "answer": (
                        f"[TRIL-ProgIR (HRL Frontier Code Atoms) | {plan.sandbox_summary}]\n"
                        f"Atom Plan: {atom_chain}\n\n"
                        f"Verified {lang_label} implementation:\n{code_block}"
                    ),
                }

        return super().handle_turn(raw, allow_web=allow_web, _is_retry=_is_retry)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--hlr-ckpt", type=Path, default=r34.DEFAULT_HLR_CKPT)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-054R2-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-054R2 (Flexible TRIL-ProgIR + Goal-Research + Alien-Space + Dialectical Philosophy + DAG + 1-Bit HLR)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"
    tril = UnifiedTRIL054R2(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        profile_path=test_profiles if args.test else live_profiles,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        base054r1.run_tests_054r1(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        tril.profile_store = insp51.ProjectProfileStore(live_profiles)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
