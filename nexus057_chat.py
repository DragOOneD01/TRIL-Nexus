"""NEXUS-057: Unified 100% Native TRIL-Nexus + Deeper Logic Auditor + Audit-Aware Working Memory.

Reuses NEXUS-056 without modifying any prior delivered files (zero foreign LLMs, zero edits to
user source files, zero internet bytes persisted to disk):
  1. Upgrades read-only auditing to `nexus057_logic_auditor` (deeper Python AST logic checks:
     mutable defaults, unreachable dead code, duplicate dict keys; deeper C++ logic checks:
     assignment in `if`, raw `.lock()` without RAII, float `==` precision trap; plus cross-file
     local import/include cycle detection & fan-in hotspot analysis).
  2. Stores the structured `last_audit_report` inside session Working Memory so follow-up questions
     like "you just analyzed your code. what do you think do you miss in that?" or "what should I
     fix first?" are answered directly from TRIL's own audit findings + honest epistemic boundaries
     (0ms, never mistakenly escalated to Brave!).
  3. Preserves `--fast-audit <path> [--json]` (zero-PyTorch instant OpenCode CLI) and `--once --json`.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import time
from typing import Any

import nexus056_chat as base056
import nexus057_logic_auditor as logic57

ROOT = Path(__file__).resolve().parent

AUDIT_FOLLOWUP_RE = re.compile(
    r"\b(?:just\s+analyzed|analyzed\s+(?:your|the|my)\s+code|the\s+audit|audit\s+report|"
    r"what\s+(?:do\s+you\s+think\s+)?(?:do\s+you\s+|did\s+you\s+)?miss|what\s+should\s+i\s+fix|"
    r"what\s+did\s+you\s+find|most\s+critical\s+issues?|hotspots?|dependencies\s+in\s+the\s+audit|"
    r"summarize\s+the\s+audit)\b",
    re.I,
)


def format_logic_audit(rep: dict[str, Any]) -> str:
    if not rep.get("ok"):
        return f"Inspection error: {rep.get('error', 'unknown')}"
    sev = rep.get("severity_counts") or {}
    sev_str = f"HIGH:{sev.get('HIGH', 0)} | MED:{sev.get('MED', 0)} | INFO:{sev.get('INFO', 0)}"

    if rep.get("mode") == "file":
        r = rep["report"]
        lines = [f"Deeper logic & static audit of `{r['path']}` ({r['lines']} lines | {sev_str}):"]
        if r.get("includes"):
            lines.append(f"  Includes ({len(r['includes'])}): {', '.join(r['includes'][:10])}")
        if r.get("symbols"):
            lines.append(f"  Symbols: {', '.join(r['symbols'][:12])}")
        if r.get("findings"):
            lines.append(f"  Findings ({len(r['findings'])}):")
            for fn in r["findings"]:
                lines.append(f"    • {fn}")
        else:
            lines.append("  Findings: 0 static/logic issues detected.")
        return "\n".join(lines)

    ext_str = ", ".join(f"{k}:{v}" for k, v in sorted((rep.get("by_extension") or {}).items()))
    lines = [
        f"Deeper logic & structural audit of `{rep['root']}` "
        f"({rep['files_scanned']} files, {rep['total_lines']} lines | {ext_str} | {sev_str} | cycles={rep.get('cycles_found', 0)}):"
    ]
    hotspots = rep.get("top_depended_modules") or []
    if hotspots:
        hs_str = ", ".join(f"{h['module']} ({h['imported_by']} refs)" for h in hotspots[:4])
        lines.append(f"  Core dependency hotspots: {hs_str}")
    if rep.get("findings"):
        lines.append(f"  Findings ({rep.get('total_findings', len(rep['findings']))} total; showing top {min(15, len(rep['findings']))}):")
        for fn in rep["findings"][:15]:
            lines.append(f"    • {fn}")
    else:
        lines.append("  Findings: 0 static/logic issues detected across scanned files.")
    return "\n".join(lines)


def answer_audit_followup(rep: dict[str, Any], raw: str) -> str:
    """Reflect on `last_audit_report` stored in Working Memory (what was found + what static analysis misses)."""
    sev = rep.get("severity_counts") or {}
    high_n, med_n, info_n = sev.get("HIGH", 0), sev.get("MED", 0), sev.get("INFO", 0)
    findings = rep.get("findings") if rep.get("mode") == "directory" else (rep.get("report") or {}).get("findings", [])
    target = rep.get("root") or (rep.get("report") or {}).get("path", "target")

    lines = [f"Working-Memory Reflection on last audit of `{target}`:"]
    if rep.get("mode") == "directory":
        lines.append(
            f"  1. What I caught ({rep.get('files_scanned', 0)} files, {rep.get('total_lines', 0)} lines): "
            f"HIGH={high_n}, MED={med_n}, INFO={info_n}, circular deps={rep.get('cycles_found', 0)}."
        )
    else:
        lines.append(f"  1. What I caught: HIGH={high_n}, MED={med_n}, INFO={info_n}.")

    if findings:
        lines.append("  2. Top concrete issues to prioritize:")
        for fn in findings[:4]:
            lines.append(f"     • {fn}")
    else:
        lines.append("  2. No static/logic issues were flagged in the scanned files.")

    lines.append("  3. What this static + AST logic pass STILL misses (honest epistemic boundary):")
    lines.append("     • Runtime & concurrency bugs: data races, deadlocks under real load, memory leaks, or undefined behavior (needs dynamic testing / ASan / Valgrind / unit tests).")
    lines.append("     • Semantic & specification bugs: code that is syntactically valid and clean, yet computes the wrong business/game/DSP formula for your intent.")
    lines.append("     • Cross-boundary & build issues: C++ template/macro expansions, linker/ABI mismatches across compiled binaries, and untracked files beyond the scan cap.")
    return "\n".join(lines)


def _build_unified_tril_057(
    router_ckpt: Path | None,
    code_ckpt: Path | None,
    hlr_ckpt: Path | None,
    device: str,
    journal_path: Path,
    profile_path: Path,
    allow_online: bool,
):
    import nexus034_ephemeral_graph as r34
    import nexus041_router_train as r41_train
    import nexus042_code_train as r42_train
    import nexus054r1_chat as base054r1
    import nexus055_chat as base055

    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=device)
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=device)
    if hlr_ckpt is None:
        hlr_ckpt = r34.DEFAULT_HLR_CKPT

    class UnifiedTRIL057(base055.UnifiedTRIL055):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.last_audit_report: dict[str, Any] | None = None

        def reset_dialog_state(self, new_journal_path: Path | None = None) -> None:
            super().reset_dialog_state(new_journal_path)
            self.last_audit_report = None

        def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
            t0 = time.perf_counter()
            raw = base054r1._fix_typos_54r1(text)

            # 1. Deeper logic + structural local audit (stores report in Working Memory!)
            m_insp = base056.INSPECT_CMD_RE_56.match(raw)
            if m_insp:
                target = m_insp.group(1).strip()
                if target in (".", "..") or ("\\" in target) or ("/" in target) or ("." in target) or (Path(target).exists()):
                    rep = logic57.inspect_project_with_logic(target)
                    if rep.get("ok"):
                        self.last_audit_report = rep
                    if not _is_retry:
                        self.prev_user_turn = raw
                    return {
                        "route": "LOCAL_PROJECT_LOGIC_AUDITOR",
                        "verdict": "AUDITED" if rep.get("ok") else "NOT_FOUND",
                        "report": rep,
                        "elapsed_seconds": round(time.perf_counter() - t0, 4),
                        "answer": format_logic_audit(rep),
                    }

            # 2. Working-Memory Reflection on the last audit ('you just analyzed your code. what do you miss?')
            if self.last_audit_report is not None and AUDIT_FOLLOWUP_RE.search(raw):
                if not _is_retry:
                    self.prev_user_turn = raw
                return {
                    "route": "WORKING_MEMORY_AUDIT_REFLECTION",
                    "verdict": "AUDIT_REFLECTED",
                    "elapsed_seconds": round(time.perf_counter() - t0, 4),
                    "answer": answer_audit_followup(self.last_audit_report, raw),
                }

            return super().handle_turn(raw, allow_web=allow_web, _is_retry=_is_retry)

    return UnifiedTRIL057(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=hlr_ckpt,
        journal_path=journal_path,
        profile_path=profile_path,
        device=device,
        allow_online=allow_online,
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="TRIL-Nexus NEXUS-057 (Deeper Logic Auditor + Audit Working Memory + OpenCode CLI)")
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--hlr-ckpt", type=Path, default=None)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fast-audit", type=str, default=None)
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-057-UNIFIED-NATIVE")
    args = ap.parse_args()

    # Zero-GPU, zero-PyTorch-import instant logic audit for OpenCode!
    if args.fast_audit is not None:
        t0 = time.perf_counter()
        rep = logic57.inspect_project_with_logic(args.fast_audit)
        payload = {
            "version": "NEXUS-057",
            "route": "LOCAL_PROJECT_LOGIC_AUDITOR",
            "verdict": "AUDITED" if rep.get("ok") else "NOT_FOUND",
            "elapsed_seconds": round(time.perf_counter() - t0, 4),
            "report": rep,
            "answer": format_logic_audit(rep),
        }
        print(json.dumps(payload, ensure_ascii=False) if args.json else payload["answer"])
        return

    log_stream = sys.stderr if args.json else sys.stdout
    print("Loading TRIL-Nexus NEXUS-057 (Deeper Logic Auditor + Audit Working Memory + OpenCode CLI + 1-Bit HLR)...", file=log_stream, flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"

    orig_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr
    try:
        tril = _build_unified_tril_057(
            router_ckpt=args.router_ckpt,
            code_ckpt=args.code_ckpt,
            hlr_ckpt=args.hlr_ckpt,
            device=args.device,
            journal_path=test_journal if args.test else live_journal,
            profile_path=test_profiles if args.test else live_profiles,
            allow_online=not args.offline,
        )
    finally:
        sys.stdout = orig_stdout

    if args.once is not None:
        res = tril.handle_turn(args.once, allow_web=not args.offline)
        if args.json:
            clean = {
                "version": "NEXUS-057",
                "route": res.get("route"),
                "verdict": res.get("verdict"),
                "verified": res.get("verified"),
                "elapsed_seconds": res.get("elapsed_seconds"),
                "answer": res.get("answer"),
                "providers_used": res.get("providers_used", []),
            }
            for k in ("report", "schedule"):
                if k in res:
                    clean[k] = res[k]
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
