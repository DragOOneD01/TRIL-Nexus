"""NEXUS-070C: Objective Verification & Cognitive Recovery Controller.

Reuses NEXUS-069 (preserving NEXUS-070B, NEXUS-070BR1, NEXUS-070BR2 and all prior artifacts
completely unchanged; zero foreign LLMs, zero domain-specific lexical detectors, zero retraining):
  - Every turn passes through:
      1. Domain-Agnostic `ObjectiveLedger070C` (preserves numbered, unnumbered `?`, AND unnumbered
         imperative objectives — zero truncation, zero silent omissions).
      2. Execution via `NEXUS-069` HRL Frontier cognitive loop.
      3. Strict `verify_and_authorize_070c()` — NEVER rubber-stamps `EPISTEMIC_WEB_ESCALATION`,
         `UNCERTAIN`, or incomplete `MULTI_QUESTION_NATIVE` as `AUTHORIZED_COMPLETE`!
      4. Autonomous In-Turn Cognitive Recovery (`try_partial_modus_tollens_recovery` + Honest
         Partial/Abstention Synthesis): preserves any verified partial deductions while explicitly
         listing every unresolved objective and its exact epistemic status.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time
from typing import Any

import nexus065_skill_acquisition as acq65
import nexus067_chat as base067
import nexus069_chat as base069
import nexus070c_recovery as rec70c

ROOT = Path(__file__).resolve().parent


def _build_unified_tril_070c(
    router_ckpt: Path | None,
    code_ckpt: Path | None,
    hlr_ckpt: Path | None,
    device: str,
    journal_path: Path,
    profile_path: Path,
    allow_online: bool,
    skills_store_path: Path = acq65.SKILLS_STORE_PATH,
):
    base_tril = base069._build_unified_tril_069(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=hlr_ckpt,
        device=device,
        journal_path=journal_path,
        profile_path=profile_path,
        allow_online=allow_online,
        skills_store_path=skills_store_path,
    )
    verifier_probes = rec70c.probe_historical_verifiers()
    base_tril.historical_verifier_probes = verifier_probes
    prev_069_handle = base_tril.handle_turn

    def _handle_070c(text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = text.strip()

        # Stage 1: Domain-Agnostic Objective Ledger (preserves ALL numbered, `?`, and imperative objectives!)
        ledger = rec70c.build_objective_ledger_070c(raw)

        # Stage 2: Execute candidate via NEXUS-069 HRL Frontier pipeline
        cand = prev_069_handle(raw, allow_web=allow_web, _is_retry=_is_retry)

        # Stage 3: Strict Per-Objective Verification & Authorization (ZERO rubber-stamping!)
        auth = rec70c.verify_and_authorize_070c(ledger, cand, raw)

        # Stage 4: If rejected, run Autonomous Cognitive Recovery (partial Modus Tollens + honest unresolved ledger!)
        recovered_partial: list[dict[str, str]] = []
        if not auth["authorized"]:
            recovered_partial = rec70c.try_partial_modus_tollens_recovery(raw, ledger)
            ver_cnt = sum(1 for o in ledger.objectives if o.status == rec70c.ObjState070C.VERIFIED_RESOLUTION.value)
            unres_cnt = len(ledger.objectives) - ver_cnt

            lines = [
                f"[NEXUS-070C Objective Verification & Cognitive Recovery | rejected `{cand.get('route')}` ({auth['authorization_class']})]",
                f"• **Why the initial response was rejected**: {auth['reason']}",
                f"• **Objective Coverage**: {ver_cnt}/{len(ledger.objectives)} verified, {unres_cnt}/{len(ledger.objectives)} unresolved (0 silently omitted).",
            ]
            if recovered_partial:
                lines.append("\n• **Preserved Verified Partial Conclusions**:")
                for pf in recovered_partial:
                    lines.append(f"  - {pf['proof']}")

            lines.append(f"\n• **Per-Objective Ledger ({ledger.extraction_mode})**:")
            for o in ledger.objectives:
                tag = f"[{o.obj_id}] ({o.kind}) -> **{o.status}**"
                lines.append(f"  - {tag}: {o.text}")
                if o.partial_answer:
                    lines.append(f"      Verified: {o.partial_answer}")

            if ledger.constraints:
                lines.append(f"\n• **Preserved Constraints**: {'; '.join(ledger.constraints)}")

            out = {
                "route": "NEXUS070C::PARTIAL_VERIFIED_RECOVERY" if ver_cnt > 0 else "NEXUS070C::HONEST_EPISTEMIC_ABSTENTION",
                "verdict": "PARTIAL_VERIFIED" if ver_cnt > 0 else "UNRESOLVED_ABSTAINED",
                "verified": False,
                "rejected_route": cand.get("route"),
                "authorization": {
                    **auth,
                    "verified_count": ver_cnt,
                    "unresolved_count": unres_cnt,
                    "authorization_class": "PARTIAL_VERIFIED_WITH_EXPLICIT_GAPS" if ver_cnt > 0 else "HONEST_EPISTEMIC_ABSTENTION",
                },
                "objective_ledger": ledger.to_dict(),
                "partial_deductions": recovered_partial,
                "elapsed_seconds": round(time.perf_counter() - t0, 4),
                "answer": "\n".join(lines),
            }
        else:
            out = dict(cand)
            out["authorization"] = auth
            out["objective_ledger"] = ledger.to_dict()
            out["partial_deductions"] = []
            out["elapsed_seconds"] = round(time.perf_counter() - t0, 4)

        if not _is_retry:
            base_tril.prev_user_turn = raw
            base_tril.last_turn_trace = {
                "question": raw,
                "route": str(out.get("route", "UNKNOWN")),
                "verdict": str(out.get("verdict", "")),
            }
        return out

    base_tril.handle_turn = _handle_070c
    return base_tril


def main() -> None:
    ap = argparse.ArgumentParser(description="TRIL-Nexus NEXUS-070C (Objective Verification & Cognitive Recovery)")
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--hlr-ckpt", type=Path, default=None)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--skills-store", type=Path, default=acq65.SKILLS_STORE_PATH)
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-070C-OBJECTIVE-RECOVERY")
    args, unknown = ap.parse_known_args()

    if unknown:
        base067.main()
        return

    log_stream = sys.stderr if args.json else sys.stdout
    print("Loading TRIL-Nexus NEXUS-070C (Domain-Agnostic Objective Ledger + Strict Verification + Partial Modus Tollens Recovery)...", file=log_stream, flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"

    orig_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr
    try:
        tril = _build_unified_tril_070c(
            router_ckpt=args.router_ckpt,
            code_ckpt=args.code_ckpt,
            hlr_ckpt=args.hlr_ckpt,
            device=args.device,
            journal_path=test_journal if args.test else live_journal,
            profile_path=test_profiles if args.test else live_profiles,
            allow_online=not args.offline,
            skills_store_path=args.skills_store,
        )
    finally:
        sys.stdout = orig_stdout

    if args.once is not None:
        res = tril.handle_turn(args.once, allow_web=not args.offline)
        if args.json:
            clean = {
                "version": "NEXUS-070C",
                "route": res.get("route"),
                "verdict": res.get("verdict"),
                "verified": res.get("verified"),
                "authorization": res.get("authorization"),
                "objective_ledger": res.get("objective_ledger"),
                "elapsed_seconds": res.get("elapsed_seconds"),
                "answer": res.get("answer"),
            }
            print(json.dumps(clean, ensure_ascii=False))
        else:
            print(res.get("answer", ""))
        return

    import nexus040_unified_native as base040
    import nexus051_project_inspector as insp51
    import nexus055_chat as base055

    if args.test or not args.interactive:
        base055.run_tests_055(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        tril.profile_store = insp51.ProjectProfileStore(live_profiles)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
