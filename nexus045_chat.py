"""NEXUS-045: Safe 7-Provider Multi-Sense Public Search + Elliptical Follow-Up Substitution.

Reuses NEXUS-044 without modifying any prior delivered files, adding:
  1. Safe 7-provider multi-sense search (`Wikipedia`, `Wikidata` top-5, `DuckDuckGo` Abstract +
     RelatedTopics, `Wiktionary`, `OpenLibrary`, `OpenAlex`, `Crossref`) with `is_safe_public_url`
     guard (allows public .gov/.ro like anaf.ro; strictly blocks private/local/auth/admin paths).
  2. Elliptical follow-up substitution ('but Fortuna?' after 'was Foruna a god in greek mythology?'
     -> automatically substitutes 'Foruna' -> 'Fortuna' and re-evaluates the full question!).
  3. Clean polar hypothesis phrasing for 'is X a Y?' ('No, X is not a Y.' instead of 'No, is not X a Y.').
"""
from __future__ import annotations

import argparse
import difflib
from pathlib import Path
import re
import time
from typing import Any

from nexus.checkpoint import file_hash, write_json
import nexus034_ephemeral_graph as r34
import nexus040_unified_native as base040
import nexus041_router_train as r41_train
import nexus042_code_train as r42_train
import nexus044_chat as base044
from nexus045_safe_search import is_safe_public_url, parallel_safe_search

ROOT = Path(__file__).resolve().parent

ELLIPTICAL_FOLLOWUP_RE = re.compile(
    r"^\s*(?:but|what\s+about|how\s+about|and)\s+([A-Za-z][A-Za-z0-9\-\s]{1,28}?)\s*\??\s*$",
    re.I,
)


def substitute_elliptical_followup(prev_question: str, followup_term: str) -> tuple[str | None, str]:
    """Replace the closest misspelled word or main subject in `prev_question` with `followup_term`."""
    if not prev_question or "?" not in prev_question:
        return None, ""
    words = re.findall(r"[A-Za-z][A-Za-z0-9\-]*", prev_question)
    stop = {"was", "is", "are", "were", "do", "does", "did", "can", "a", "an", "the", "in", "of", "to", "for", "on", "god", "brand", "planet", "mythology"}
    candidates = [w for w in words if w.lower() not in stop and len(w) >= 3]
    if not candidates:
        return None, ""

    # 1. Prefer closest fuzzy match (e.g. 'Foruna' <-> 'Fortuna', 'gortuna' <-> 'fortuna')
    close = difflib.get_close_matches(followup_term.lower(), [c.lower() for c in candidates], n=1, cutoff=0.55)
    target = None
    if close:
        target = next(c for c in candidates if c.lower() == close[0])
    else:
        # 2. Otherwise replace the first content subject noun/proper noun in prev_question
        target = candidates[0]

    repaired = re.sub(rf"\b{re.escape(target)}\b", followup_term, prev_question, count=1)
    return repaired, target


class UnifiedTRIL045(base044.UnifiedTRIL044):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Upgrade parallel web fetcher to 7 safe public multi-sense providers!
        self.cognitive.fetch_ephemeral_web_parallel = self._safe_parallel_fetch_7

    def _safe_parallel_fetch_7(self, queries: list[str]) -> tuple[list[dict[str, Any]], list[str]]:
        if not self.cognitive.allow_online:
            return [], ["offline_mode"]
        return parallel_safe_search(queries, timeout_sec=self.cognitive.web_timeout_sec)

    def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        raw = text.strip()
        use_web = self.allow_online if allow_web is None else allow_web

        # 1. Elliptical short follow-up ('but Fortuna?', 'what about Mars?') -> substitute into previous question!
        m_el = ELLIPTICAL_FOLLOWUP_RE.match(raw)
        if m_el and not _is_retry and self.prev_user_turn:
            term = m_el.group(1).strip()
            if 1 <= len(term.split()) <= 3:
                repaired, old_tok = substitute_elliptical_followup(self.prev_user_turn, term)
                if repaired and repaired.lower() != self.prev_user_turn.lower():
                    self.prev_user_turn = repaired
                    re_res = self.handle_turn(repaired, allow_web=use_web, _is_retry=True)
                    re_res["substituted"] = f"{old_tok} -> {term}"
                    re_res["repaired_prompt"] = repaired
                    re_res["answer"] = f"(Interpreting '{raw}' as: \"{repaired}\")\n{re_res['answer']}"
                    return re_res

        res = super().handle_turn(raw, allow_web=use_web, _is_retry=_is_retry)
        # Fix minor inverted copula typo in naturalization ('No, is not X a Y.' -> 'No, X is not a Y.')
        if isinstance(res.get("answer"), str):
            res["answer"] = re.sub(r"^No,\s+is\s+not\s+(\S+)\s+", r"No, \1 is not ", res["answer"])
        return res


def run_tests_045(tril: UnifiedTRIL045, out_root: Path) -> Path:
    t0 = time.perf_counter()
    out_dir = out_root / str(time.time_ns())
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Verify Safe Public URL Policy Guard (allows public .gov/.ro like anaf.ro; blocks private/auth)
    policy_checks = {
        "allow_anaf_ro": is_safe_public_url("https://www.anaf.ro/anaf/internet/ANAF/asistenta_contribuabili"),
        "allow_nasa_gov": is_safe_public_url("https://www.nasa.gov/"),
        "block_localhost": not is_safe_public_url("http://localhost:8080/secret"),
        "block_private_ip": not is_safe_public_url("http://192.168.1.1/config"),
        "block_login_path": not is_safe_public_url("https://www.anaf.ro/portal/login"),
        "block_admin_path": not is_safe_public_url("https://example.com/wp-admin"),
        "block_file_scheme": not is_safe_public_url("file:///C:/Windows/System32/config"),
    }
    policy_ok = all(policy_checks.values())
    print(f"\n=== NEXUS-045 SAFE PUBLIC WEB POLICY GUARD: {'PASS' if policy_ok else 'FAIL'} ({policy_checks}) ===", flush=True)

    tests = [
        ("T1_hi_intro", "Hi! I am Dragos, your creator", lambda r: "Dragos" in str(r["verdict"])),
        ("T2_who_am_i", "who am I?", lambda r: "Dragos" in str(r["verdict"])),
        ("T3_foruna_greek_typo", "was Foruna a god in greek mythology?", lambda r: r["verdict"] in ("NO", "UNCERTAIN", ["NO"], ["UNCERTAIN"])),
        ("T4_but_fortuna_elliptical", "but Fortuna?", lambda r: "substituted" in r and r["verdict"] in ("NO", "CONTRADICTION", ["NO"], ["CONTRADICTION"])),
        ("T5_gortuna_brand_typo", "is gortuna a brand?", lambda r: r["verdict"] in ("NO", "UNCERTAIN", ["NO"], ["UNCERTAIN"])),
        ("T6_but_fortuna_brand", "but fortuna?", lambda r: "substituted" in r and r["verdict"] in ("YES", "CONTRADICTION", ["YES"], ["CONTRADICTION"])),
        ("T7_but_was_jupiter_god", "but was Jupiter a god?", lambda r: r["verdict"] in ("YES", ["YES"])),
        ("T8_who_considered_jupiter_god", "who considered Jupiter a god?", lambda r: "roman" in str(r["verdict"]).lower()),
        ("T9_owner_cars", "a car is blue and another is red. I have 100 cars blue but none red. how many cars I have?", lambda r: r["verdict"] == ["100"]),
        ("T10_owner_third_ai", "one AI is fast but give bad answers, the second is slow but give good ansers. The third is between them. what does the third?", lambda r: len(r["verdict"]) == 1 and "medium" in r["verdict"][0].lower()),
        ("T11_code_python_loop", "I have for each in n: is this code and if it is in what programming language it is?", lambda r: r["verdict"] == "PYTHON" and r.get("construct") == "LOOP"),
        ("T12_code_4langs_sandbox", "write code to filter positive numbers, square them, and compute their sum", lambda r: r["route"] == "HRL_FRONTIER_ALGOIR_CODE" and r["sandbox"]["pass"]),
        ("T13_everest_disjunction", "so do I need python to reach on top of the Everest?", lambda r: r["verdict"] == "NO"),
    ]

    print("\n=== NEXUS-045 VALIDATION SUITE (13 INTEGRATED TESTS, 7 SAFE PUBLIC PROVIDERS) ===", flush=True)
    ok_count = 0
    results = []
    for tid, prompt, check in tests:
        res = tril.handle_turn(prompt, allow_web=True)
        passed = bool(check(res))
        ok_count += int(passed)
        results.append({"id": tid, "route": res.get("route"), "verdict": res.get("verdict"), "passed": passed, "answer": res.get("answer", "")[:180]})
        print(f"  [{'PASS' if passed else 'FAIL'}] {tid} ({res.get('elapsed_seconds')}s) | {res.get('answer', '').replace(chr(10), ' ')[:125]}", flush=True)

    summary = {
        "version": "NEXUS-045-SAFE-7PROVIDER-ELLIPTICAL",
        "status": "PASS" if (policy_ok and ok_count == len(tests)) else "PARTIAL_OR_FAIL",
        "safe_policy_checks": policy_checks,
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {n: file_hash(ROOT / n) for n in ("nexus045_safe_search.py", "nexus045_chat.py")},
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-045 SUMMARY: Policy={policy_ok} | Tests={ok_count}/{len(tests)} ({summary['status']}) ===", flush=True)
    print(f"Summary saved: {summary_path}", flush=True)
    return summary_path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--hlr-ckpt", type=Path, default=r34.DEFAULT_HLR_CKPT)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-045-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-045 (Safe 7-Provider Web + Elliptical Follow-Up + Frontier + 1-Bit HLR & Code)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    tril = UnifiedTRIL045(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_045(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
