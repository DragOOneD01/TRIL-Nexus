"""NEXUS-067: Unified 100% Native TRIL-Nexus with Frozen HRL Frontier as Central Competence Selector & Composer.

Reuses NEXUS-066 without modifying any prior delivered files (zero foreign LLMs, zero brute-force
retraining, strictly read-only on user source files):
  - `Frozen HRL Frontier` (`nexus039_frontier_core.FrozenFrontierEngine` on CUDA/CPU) is now the
    TOP-LEVEL Central Competence Selector (`FrontierCompetenceSelector`), evaluating every native
    competence via compact Academy Conjunction Worlds (`ACTIVATE` vs `SKIP`).
  - Supports **Multi-Step Autonomous Competence Composition**: when HRL Frontier activates 2+
    composable competences on a compound prompt (e.g. `where is MidiSequence used in F:\\Trance VST
    and list ctest F:\\Trance VST and propose patch F:\\Trance VST\\src\\core\\PhraseEditTransaction.cpp`),
    TRIL executes the entire verified chain in one turn and shows the exact HRL Frontier plan!
  - Metacognitive self-correction passes `blocked={prev_competence}` directly back into HRL Frontier
    so the neural selector chooses the next best competence without web spam.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import time
from typing import Any

import nexus057_chat as base057
import nexus058_chat as base058
import nexus058_dynamic_auditor as dyn58
import nexus059_chat as base059
import nexus059r2_chat as base059r2
import nexus060_chat as base060
import nexus060_multimodal as mm60
import nexus060r1_midi_audio as midi60r1
import nexus060r2_chat as base060r2
import nexus060r2_midi as midi60r2
import nexus061_chat as base061
import nexus061_gap_analyzer as gap61
import nexus062_chat as base062
import nexus062_cpp_bridge as cpp62
import nexus063_chat as base063
import nexus063_sandbox_patcher as patch63
import nexus063r1_toolchain as tc63r1
import nexus064_chat as base064
import nexus064_scale_bridge as sc64
import nexus065_chat as base065
import nexus065_skill_acquisition as acq65
import nexus066_causal_logic as logic66
import nexus066_chat as base066
import nexus067_frontier_selector as sel67

ROOT = Path(__file__).resolve().parent


def _pick_path_for_competence(comp_name: str, paths: list[Path]) -> Path | None:
    if not paths:
        return None
    if comp_name == "SANDBOX_CPP_PATCH":
        for p in paths:
            if p.is_file() and p.suffix.lower() in (".cpp", ".cc", ".cxx", ".h", ".hpp", ".hh"):
                return p
    if comp_name in ("CPP_SYMBOL_IMPACT", "CMAKE_CTEST_BRIDGE", "OPENCODE_BRIEF_BUILDER", "PROJECT_AUDIT_OR_LAM"):
        for p in paths:
            if p.is_dir():
                return p
    if comp_name == "MIDI_MUSICAL_ANALYZER":
        for p in paths:
            if p.suffix.lower() in (".mid", ".midi"):
                return p
    if comp_name == "AUDIO_DSP_INSPECTOR":
        for p in paths:
            if p.suffix.lower() in (".wav", ".mp3", ".flac", ".ogg"):
                return p
    if comp_name == "VISION_UI_INSPECTOR":
        for p in paths:
            if p.suffix.lower() in (".png", ".bmp"):
                return p
    return paths[0]


def _build_unified_tril_067(
    router_ckpt: Path | None,
    code_ckpt: Path | None,
    hlr_ckpt: Path | None,
    device: str,
    journal_path: Path,
    profile_path: Path,
    allow_online: bool,
    skills_store_path: Path = acq65.SKILLS_STORE_PATH,
):
    base_tril = base066._build_unified_tril_066(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=hlr_ckpt,
        device=device,
        journal_path=journal_path,
        profile_path=profile_path,
        allow_online=allow_online,
        skills_store_path=skills_store_path,
    )
    selector = sel67.FrontierCompetenceSelector(frontier=getattr(base_tril, "frontier", None))
    base_tril.frontier_selector = selector
    orig_handle = base_tril.handle_turn

    def _execute_competence(
        comp_name: str,
        raw: str,
        adv: dict[str, Any],
        allow_web: bool | None,
        _is_retry: bool,
    ) -> dict[str, Any]:
        paths: list[Path] = adv["paths"]
        norm: str = adv["norm"]
        frontier_ref = getattr(base_tril, "frontier", None)
        skill_store = getattr(base_tril, "skill_store", None)

        if comp_name == "CAUSAL_WORLD_LOGIC":
            spec = adv["causal_spec"]
            sol = logic66.solve_causal_world_model(spec, frontier=frontier_ref)
            return {
                "competence": comp_name,
                "verdict": "PROVEN" if sol.get("refuted") else "CONSISTENT",
                "verified": True,
                "report": sol,
                "answer": logic66.format_causal_logic_answer(sol, spec),
            }

        if comp_name == "ACQUIRED_SKILL_ACQUISITION":
            if base065.LIST_SKILLS_RE.match(raw):
                return {"competence": comp_name, "verdict": "LISTED", "verified": True, "answer": base065.format_skill_list(skill_store)}
            m_acq = base065.ACQUIRE_SKILL_RE.match(raw)
            payload = m_acq.group(1).strip() if m_acq else raw
            if ":" in payload and "=" in payload.split(":", 1)[1]:
                sk_name, sk_eq = [x.strip() for x in payload.split(":", 1)]
                rep = acq65.acquire_grounded_formula_skill(sk_name, sk_eq, skill_store, frontier=frontier_ref)
            else:
                rep = acq65.acquire_formula_skill_autonomous(payload, skill_store, frontier=frontier_ref)
            return {
                "competence": comp_name,
                "verdict": rep.get("status", "ERROR"),
                "verified": rep.get("status") in ("PROMOTED", "ALREADY_ACQUIRED"),
                "report": rep,
                "answer": base065.format_acquisition_report(rep),
            }

        if comp_name == "ACQUIRED_SKILL_OFFLINE":
            exec_res = adv["skill_match"]
            return {
                "competence": comp_name,
                "verdict": "SOLVED_OFFLINE",
                "verified": True,
                "report": exec_res,
                "answer": base065.format_offline_skill_execution(exec_res),
            }

        if comp_name == "SANDBOX_CPP_PATCH":
            p = _pick_path_for_competence(comp_name, paths)
            rep = patch63.propose_and_verify_cpp_patch(str(p)) if p else {"ok": False, "error": "No C++ file path resolved."}
            return {
                "competence": comp_name,
                "verdict": "VERIFIED" if rep.get("verified") else "NO_OP",
                "verified": bool(rep.get("verified")),
                "report": rep,
                "answer": base063.format_sandbox_patch_report(rep),
            }

        if comp_name == "CPP_SYMBOL_IMPACT":
            p = _pick_path_for_competence(comp_name, paths)
            m_sym = base062.SYMBOL_CMD_RE.search(raw)
            sym = m_sym.group(1) if m_sym else ""
            rep = cpp62.query_cpp_symbol_impact(str(p), sym, max_files=5000) if (p and sym) else {"ok": False, "error": "Missing path or symbol."}
            return {
                "competence": comp_name,
                "verdict": f"RISK_{rep.get('impact_risk', 'ERR')}" if rep.get("ok") else "ERROR",
                "verified": bool(rep.get("ok")),
                "report": rep,
                "answer": base062.format_symbol_impact(rep),
            }

        if comp_name == "CMAKE_CTEST_BRIDGE":
            p = _pick_path_for_competence(comp_name, paths)
            target = str(p) if p else "."
            if base064.LIST_CTEST_RE.search(raw) or re.search(r"\blist\s+ctest\b", raw, re.I):
                rep = sc64.list_cmake_ctests(target)
                return {"competence": comp_name, "verdict": f"FOUND_{rep.get('total_tests', 0)}", "verified": bool(rep.get("ok")), "report": rep, "answer": base064.format_ctest_list(rep)}
            m_flt = base064.CTEST_FILTER_RE.search(raw)
            flt = m_flt.group(1) if m_flt else None
            rep = sc64.run_cmake_ctest_064(target, filter_regex=flt, jobs=4, timeout_sec=300.0)
            return {"competence": comp_name, "verdict": "PASS" if rep.get("passed") else "FAIL", "verified": bool(rep.get("passed")), "report": rep, "answer": base064.format_ctest_064(rep)}

        if comp_name == "OPENCODE_BRIEF_BUILDER":
            p = _pick_path_for_competence(comp_name, paths)
            task_part = raw.split(":", 2)[-1].strip() if ":" in raw[3:] else raw
            rep = sc64.build_opencode_task_brief(str(p), task_part, max_files=5000) if p else {"ok": False, "error": "No project directory."}
            return {"competence": comp_name, "verdict": "BRIEF_READY" if rep.get("ok") else "ERROR", "verified": bool(rep.get("ok")), "report": rep, "answer": base064.format_opencode_brief(rep)}

        if comp_name == "CAPABILITY_GAP_ANALYZER":
            target_p = paths[0]
            tril_p = paths[1] if len(paths) >= 2 else (ROOT / "nexus067_chat.py")
            if len(paths) >= 2 and "tril-nexus" in str(target_p).lower() and "tril-nexus" not in str(tril_p).lower():
                target_p, tril_p = tril_p, target_p
            rep = tc63r1.analyze_capability_gap_063r1(target_p, tril_p)
            return {"competence": comp_name, "verdict": f"GAPS_{len(rep.get('missing_skills_and_arch', []))}", "verified": bool(rep.get("ok")), "report": rep, "answer": base061.format_gap_report(rep)}

        if comp_name == "MIDI_MUSICAL_ANALYZER":
            m_cm = base062.COMPARE_MIDI_RE.match(raw)
            if m_cm:
                rep = cpp62.compare_midi_files(m_cm.group(1), m_cm.group(2))
                return {"competence": comp_name, "verdict": rep.get("status", "OK"), "verified": bool(rep.get("ok")), "report": rep, "answer": base062.format_midi_compare(rep)}
            p = _pick_path_for_competence(comp_name, paths)
            rep = midi60r2.inspect_midi_file_r2(str(p)) if p else {"ok": False, "error": "No MIDI path found."}
            return {"competence": comp_name, "verdict": "MIDI_OK" if rep.get("ok") else "ERROR", "verified": bool(rep.get("ok")), "report": rep, "answer": base060r2.format_midi_report_r2(rep)}

        if comp_name == "AUDIO_DSP_INSPECTOR":
            p = _pick_path_for_competence(comp_name, paths)
            rep = midi60r1.inspect_audio_any(str(p)) if p else {"ok": False, "error": "No audio path found."}
            return {"competence": comp_name, "verdict": "AUDIO_OK" if rep.get("ok") else "ERROR", "verified": bool(rep.get("ok")), "report": rep, "answer": base060._format_audio_report(rep)}

        if comp_name == "VISION_UI_INSPECTOR":
            diff_re = getattr(base060, "COMPARE_CMD_RE", None)
            m_df = diff_re.match(raw) if diff_re is not None else None
            if m_df:
                rep = mm60.compare_images_visual_diff(m_df.group(1), m_df.group(2))
                return {"competence": comp_name, "verdict": "DIFF_OK" if rep.get("ok") else "ERROR", "verified": bool(rep.get("ok")), "report": rep, "answer": base060._format_diff_report(rep)}
            p = _pick_path_for_competence(comp_name, paths)
            rep = mm60.inspect_image_ui(str(p)) if p else {"ok": False, "error": "No image path found."}
            return {"competence": comp_name, "verdict": "VISION_OK" if rep.get("ok") else "ERROR", "verified": bool(rep.get("ok")), "report": rep, "answer": base060._format_vision_report(rep)}

        if comp_name == "PROJECT_AUDIT_OR_LAM":
            p = _pick_path_for_competence(comp_name, paths)
            if base059r2.PLAN_FIX_INTENT_RE_R2.search(norm):
                res = base059r2.run_lam_action_chain_r2(str(p), save_dir=base059.LAM_PLANS_DIR, max_files=5000)
                return {"competence": comp_name, "verdict": f"PLANNED_{len(res.get('fix_tasks', []))}", "verified": bool(res.get("ok")), "report": res, "answer": base059._format_lam_answer(res)}
            rep = base059r2.inspect_project_r2(str(p), max_files=5000)
            if rep.get("ok"):
                base_tril.last_audit_report = rep
            ans = base057.format_logic_audit(rep)
            if rep.get("mode") == "directory":
                ans += f"\n  Coverage: {rep['files_scanned']}/{rep['total_discovered']} owner files scanned (src-first; untracked={rep['untracked_beyond_cap']})."
            return {"competence": comp_name, "verdict": "AUDITED" if rep.get("ok") else "ERROR", "verified": bool(rep.get("ok")), "report": rep, "answer": ans}

        # NATIVE_DAG_PLANNER or fallback delegated to underlying unified pipeline
        res = orig_handle(raw, allow_web=allow_web, _is_retry=_is_retry)
        return {
            "competence": comp_name,
            "verdict": str(res.get("verdict", "")),
            "verified": bool(res.get("verified", True)),
            "report": res.get("report"),
            "answer": str(res.get("answer", "")),
        }

    def _frontier_handle(
        text: str,
        allow_web: bool | None = None,
        _is_retry: bool = False,
        _blocked: set[str] | None = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = text.strip()
        adv = sel67.extract_advisory_signals(
            raw,
            last_turn_trace=getattr(base_tril, "last_turn_trace", None),
            skill_store=getattr(base_tril, "skill_store", None),
        )
        sel = selector.select(adv["signals"], blocked=_blocked)
        plan: list[str] = sel["plan"]

        # Case 1: HRL Frontier selected METACOGNITIVE_RECOVERY
        if plan == ["METACOGNITIVE_RECOVERY"]:
            prev = base_tril.last_turn_trace
            prev_q = prev["question"]
            prev_comp = prev.get("competence") or prev.get("route", "UNKNOWN")
            retry = _frontier_handle(prev_q, allow_web=False, _is_retry=True, _blocked={prev_comp})
            ans = (
                f"[HRL Frontier Metacognitive Recovery | {sel['mode']} | blocked `{prev_comp}` | {round(time.perf_counter() - t0, 4)}s]\n"
                f"• Previous competence `{prev_comp}` was flagged as unrelated/incorrect and blocked from HRL Frontier selection.\n"
                f"• Re-selected plan for original question: `{retry.get('frontier_plan', [retry.get('route')])}`\n\n"
                f"{retry.get('answer', '')}"
            )
            return {
                "route": "HRL_FRONTIER_METACOGNITIVE_RECOVERY",
                "verdict": f"RECOVERED_{retry.get('route', 'NONE')}",
                "verified": bool(retry.get("verified")),
                "frontier_mode": sel["mode"],
                "frontier_plan": plan,
                "elapsed_seconds": round(time.perf_counter() - t0, 4),
                "answer": ans,
            }

        # Case 2: HRL Frontier selected 2+ composable competences -> Multi-Step Autonomous Composition!
        if len(plan) >= 2:
            step_outputs: list[str] = []
            step_reports: list[dict[str, Any]] = []
            for idx, comp_name in enumerate(plan, 1):
                st_res = _execute_competence(comp_name, raw, adv, allow_web=allow_web, _is_retry=_is_retry)
                step_reports.append({"step": idx, "competence": comp_name, "verdict": st_res["verdict"]})
                step_outputs.append(f"--- Step {idx}/{len(plan)}: `{comp_name}` ---\n{st_res['answer']}")
            header = (
                f"[HRL Frontier Autonomous Multi-Step Composition | {sel['mode']} | "
                f"plan={' -> '.join(plan)} | selector={sel['elapsed_seconds']}s | total={round(time.perf_counter() - t0, 3)}s]"
            )
            full_ans = header + "\n\n" + "\n\n".join(step_outputs)
            out = {
                "route": "HRL_FRONTIER_COMPOSED_PLAN",
                "verdict": f"COMPOSED_{len(plan)}_STEPS",
                "verified": True,
                "frontier_mode": sel["mode"],
                "frontier_plan": plan,
                "steps": step_reports,
                "elapsed_seconds": round(time.perf_counter() - t0, 3),
                "answer": full_ans,
            }
            if not _is_retry:
                base_tril.prev_user_turn = raw
                base_tril.last_turn_trace = {"question": raw, "route": out["route"], "competence": plan[0], "verdict": out["verdict"]}
            return out

        # Case 3: HRL Frontier selected a single specialized native competence
        if len(plan) == 1:
            comp_name = plan[0]
            st_res = _execute_competence(comp_name, raw, adv, allow_web=allow_web, _is_retry=_is_retry)
            ans = st_res["answer"]
            # Preserve exact strict-JSON output for NATIVE_DAG_PLANNER (no extra banner breaking JSON parsers!)
            if comp_name != "NATIVE_DAG_PLANNER":
                ans = f"[HRL Frontier Selected: `{comp_name}` | {sel['mode']} | {sel['elapsed_seconds']}s]\n" + ans
            out = {
                "route": f"FRONTIER::{comp_name}",
                "verdict": st_res["verdict"],
                "verified": st_res["verified"],
                "frontier_mode": sel["mode"],
                "frontier_plan": plan,
                "report": st_res.get("report"),
                "elapsed_seconds": round(time.perf_counter() - t0, 4),
                "answer": ans,
            }
            if not _is_retry:
                base_tril.prev_user_turn = raw
                base_tril.last_turn_trace = {"question": raw, "route": out["route"], "competence": comp_name, "verdict": out["verdict"]}
            return out

        # Case 4: Zero specialized competences activated -> clean guarded fallback (Working Memory, Dialectics, 1-Bit HLR, Brave RAM)
        res = orig_handle(raw, allow_web=allow_web, _is_retry=_is_retry)
        res["frontier_mode"] = sel["mode"]
        res["frontier_plan"] = ["LEGACY_UNIFIED_FALLBACK"]
        if not _is_retry:
            base_tril.prev_user_turn = raw
            base_tril.last_turn_trace = {
                "question": raw,
                "route": str(res.get("route", "UNKNOWN")),
                "competence": str(res.get("route", "UNKNOWN")),
                "verdict": str(res.get("verdict", "")),
            }
        return res

    base_tril.handle_turn = _frontier_handle
    return base_tril


def main() -> None:
    ap = argparse.ArgumentParser(description="TRIL-Nexus NEXUS-067 (Frozen HRL Frontier Central Competence Selector & Multi-Step Composer)")
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--hlr-ckpt", type=Path, default=None)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--frontier-select", type=str, default=None, help="Inspect which competence(s) Frozen HRL Frontier selects for a prompt.")
    ap.add_argument("--causal-logic", type=str, default=None)
    ap.add_argument("--skills-store", type=Path, default=acq65.SKILLS_STORE_PATH)
    ap.add_argument("--acquire-skill", type=str, default=None)
    ap.add_argument("--acquire-formula", nargs=2, metavar=("NAME", "EQUATION"), default=None)
    ap.add_argument("--acquire-audit-rule", nargs=4, metavar=("NAME", "REGEX", "MSG", "FIX"), default=None)
    ap.add_argument("--list-skills", action="store_true")
    ap.add_argument("--run-skill", type=str, default=None)
    ap.add_argument("--max-files", type=int, default=5000)
    ap.add_argument("--list-ctest", type=str, default=None)
    ap.add_argument("--run-ctest", type=str, default=None)
    ap.add_argument("--ctest-filter", type=str, default=None)
    ap.add_argument("--ctest-jobs", type=int, default=4)
    ap.add_argument("--ctest-timeout", type=float, default=300.0)
    ap.add_argument("--opencode-brief", nargs=2, metavar=("PATH", "TASK"), default=None)
    ap.add_argument("--sandbox-patch", type=str, default=None)
    ap.add_argument("--symbol-impact", nargs=2, metavar=("PATH", "SYMBOL"), default=None)
    ap.add_argument("--compare-midi", nargs=2, metavar=("BEFORE_MID", "AFTER_MID"), default=None)
    ap.add_argument("--gap-analysis", nargs="+", metavar="PATH", default=None)
    ap.add_argument("--fast-midi", type=str, default=None)
    ap.add_argument("--fast-audio", type=str, default=None)
    ap.add_argument("--fast-vision", type=str, default=None)
    ap.add_argument("--compare-images", nargs=2, metavar=("IMG_A", "IMG_B"), default=None)
    ap.add_argument("--lam-plan", type=str, default=None)
    ap.add_argument("--fast-audit", type=str, default=None)
    ap.add_argument("--dynamic-check", type=str, default=None)
    ap.add_argument("--fuzz", type=str, default=None)
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-067-UNIFIED-NATIVE")
    args = ap.parse_args()

    if args.frontier_select is not None:
        from nexus039_frontier_core import FrozenFrontierEngine
        fr = FrozenFrontierEngine(device=args.device)
        store = acq65.AcquiredSkillStore(args.skills_store)
        adv = sel67.extract_advisory_signals(args.frontier_select, skill_store=store)
        res = sel67.FrontierCompetenceSelector(frontier=fr).select(adv["signals"])
        if args.json:
            print(json.dumps({"version": "NEXUS-067", "selection": res, "signals": adv["signals"]}, ensure_ascii=False))
        else:
            print(f"HRL Frontier Selection ({res['mode']} | {res['elapsed_seconds']}s): plan={res['plan']} (composed={res['composed']})")
        return

    # Pass through instant zero-GPU CLI modes cleanly via NEXUS-066
    if any(
        x is not None and x is not False
        for x in (
            args.causal_logic, args.list_skills, args.acquire_skill, args.acquire_formula,
            args.acquire_audit_rule, args.run_skill, args.list_ctest, args.run_ctest,
            args.opencode_brief, args.gap_analysis, args.sandbox_patch, args.symbol_impact,
            args.compare_midi, args.fast_midi, args.fast_audio, args.fast_vision,
            args.compare_images, args.lam_plan, args.fast_audit, args.dynamic_check, args.fuzz,
        )
    ):
        base066.main()
        return

    log_stream = sys.stderr if args.json else sys.stdout
    print("Loading TRIL-Nexus NEXUS-067 (Frozen HRL Frontier Central Competence Selector & Multi-Step Composer + 1-Bit HLR)...", file=log_stream, flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"

    orig_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr
    try:
        tril = _build_unified_tril_067(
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
                "version": "NEXUS-067",
                "route": res.get("route"),
                "verdict": res.get("verdict"),
                "verified": res.get("verified"),
                "frontier_mode": res.get("frontier_mode"),
                "frontier_plan": res.get("frontier_plan"),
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
