"""NEXUS-049: Unified 100% Native TRIL-Nexus + TRIL-ArchIR Compositional Code/Pseudocode Designer.

Reuses NEXUS-048R3 without modifying any prior delivered files (zero foreign LLMs, zero hardcoded
single-class recipes, zero internet bytes persisted to disk):
  1. Detects general software architecture / pseudocode design requests in C++, Python, JavaScript,
     or PowerShell without interfering with NEXUS-039 AlgoIR list pipelines or NEXUS-042 code analyzer.
  2. Searches Brave + reads `<pre><code>` blocks and technical prose from top safe public pages in RAM
     to discover orthogonal architectural primitives (storage, RAII/ownership, thread-safety, eviction,
     hot-reload, lifecycle methods).
  3. Emits clean, idiomatic, commented pseudocode/skeleton via native `TRIL-ArchIR`, citing consulted
     public sources.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import time
from typing import Any

from nexus.checkpoint import file_hash, write_json
import nexus034_ephemeral_graph as r34
import nexus040_unified_native as base040
import nexus041_router_train as r41_train
import nexus042_code_train as r42_train
import nexus047r1_chat as base047r1
import nexus048r2_chat as base048r2
import nexus048r3_chat as base048r3
import nexus049_arch_ir as arch49

ROOT = Path(__file__).resolve().parent


class UnifiedTRIL049(base048r3.UnifiedTRIL048R3):
    def _handle_code_design_turn(self, raw: str, t0: float, use_web: bool) -> dict[str, Any]:
        norm = arch49.normalize_dev_typos(base048r2.normalize_user_typos_general(raw))
        comp = arch49.extract_component_phrase(norm)
        lang = arch49.detect_target_language(norm)
        lang_label = {"cpp": "C++", "python": "Python", "javascript": "JavaScript", "powershell": "PowerShell"}[lang]

        search_q = f"{lang_label} {comp} design pattern implementation"
        evidence_texts: list[str] = []
        code_blocks: list[str] = []
        sources: list[str] = []
        providers_used: list[str] = []
        pages_read = 0

        if use_web:
            web_items, _ = self._safe_parallel_fetch_brave([search_q])
            providers_used = sorted({it["provider"] for it in web_items})
            brave_items = [it for it in web_items if it.get("provider") == "brave_web" and it.get("text")]
            chosen = brave_items if len(brave_items) >= 2 else web_items

            for it in chosen[:6]:
                if it.get("text"):
                    evidence_texts.append(it["text"])
                url = it.get("url") or ""
                dom = base047r1._domain_of(url) or it.get("provider", "web")
                tag = f"{dom} ({url})" if url else dom
                if tag not in sources:
                    sources.append(tag)

            urls = [it.get("url", "") for it in chosen if it.get("url")]
            page_docs = arch49.fetch_code_evidence_parallel(urls, max_pages=4, timeout_sec=2.6)
            pages_read = len(page_docs)
            for pdoc in page_docs:
                if pdoc.get("text"):
                    evidence_texts.append(pdoc["text"])
                code_blocks.extend(pdoc.get("code_blocks") or [])

        spec = arch49.discover_arch_spec(norm, evidence_texts, code_blocks)
        code_str = arch49.emit_arch_code(spec)

        signals_str = ", ".join(spec.evidence_signals)
        header = (
            f"[TRIL-ArchIR | query=\"{search_q}\" | pages read in RAM: {pages_read} | "
            f"code blocks scanned: {len(code_blocks)} | primitives: {signals_str}]\n"
        )
        src_block = ""
        if sources:
            src_lines = "\n".join(f"  [{i}] {s}" for i, s in enumerate(sources[:4], 1))
            src_block = f"\nSources consulted (ephemeral RAM, 0 bytes saved):\n{src_lines}"

        ans = (
            f"{header}Designed `{spec.class_name}` ({lang_label}) via TRIL-ArchIR "
            f"(methods: {', '.join(spec.methods)}):\n\n{code_str}{src_block}"
        )

        return {
            "route": "TRIL_ARCH_IR_CODE_DESIGN",
            "verdict": spec.class_name,
            "language": spec.language,
            "storage_primitive": spec.storage,
            "search_query": search_q,
            "pages_read_in_ram": pages_read,
            "code_blocks_scanned": len(code_blocks),
            "providers_used": providers_used,
            "ephemeral_memory_cleared": True,
            "elapsed_seconds": round(time.perf_counter() - t0, 2),
            "answer": ans,
        }

    def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = base048r2.normalize_user_typos_general(text.strip())
        use_web = self.allow_online if allow_web is None else allow_web

        if arch49.is_code_design_request(raw):
            if not _is_retry:
                self.prev_user_turn = raw
            return self._handle_code_design_turn(raw, t0, use_web=use_web)

        return super().handle_turn(raw, allow_web=use_web, _is_retry=_is_retry)


def run_tests_049(tril: UnifiedTRIL049, out_root: Path) -> Path:
    t0 = time.perf_counter()
    out_dir = out_root / str(time.time_ns())
    out_dir.mkdir(parents=True, exist_ok=True)
    has_brave = bool(os.environ.get("BRAVE_API_KEY", "").strip())

    tests = [
        ("T1_hi_intro", "Hi! I am Dragos, your creator", lambda r: "Dragos" in str(r["verdict"])),
        ("T2_who_am_i", "who am I?", lambda r: "Dragos" in str(r["verdict"])),
        ("T3_future_2036_temporal", "in year 2036 robots invaded the Earth. is a fact or a lie?", lambda r: r["verdict"] == "FALSE_FUTURE_CLAIM"),
        ("T4_company_romania_brave", "hi! I want to enstablish a company in Romania. What papers do I need? can you enumerate them for me?", lambda r: r["route"] == "EPISTEMIC_WEB_ESCALATION" and (("brave_web" in r.get("providers_used", [])) if has_brave else len(r.get("providers_used", [])) >= 1)),
        ("T5_owner_cars", "a car is blue and another is red. I have 100 cars blue but none red. how many cars I have?", lambda r: r["verdict"] == ["100"]),
        ("T6_owner_third_ai", "one AI is fast but give bad answers, the second is slow but give good ansers. The third is between them. what does the third?", lambda r: len(r["verdict"]) == 1 and "medium" in r["verdict"][0].lower()),
        ("T7_code_python_loop", "I have for each in n: is this code and if it is in what programming language it is?", lambda r: r["verdict"] == "PYTHON" and r.get("construct") == "LOOP"),
        ("T8_code_4langs_sandbox", "write code to filter positive numbers, square them, and compute their sum", lambda r: r["route"] == "HRL_FRONTIER_ALGOIR_CODE" and r["sandbox"]["pass"]),
        ("T9_everest_disjunction", "so do I need python to reach on top of the Everest?", lambda r: r["verdict"] == "NO"),
        (
            "T10_cpp_sdk_monetize_brave",
            "I have a CPP sdk library. I can gain money if I put it on internet and where do I need to upload it for this?",
            lambda r: r["route"] == "EPISTEMIC_WEB_ESCALATION" and "honeygain" not in r.get("answer", "").lower(),
        ),
        (
            "T11_vst3_monetize_general",
            "I designed a VST3. whitch online shops alow me to monetize it?",
            lambda r: r["route"] == "EPISTEMIC_WEB_ESCALATION" and "vst3" in r.get("search_query", "").lower(),
        ),
        (
            "T12_game_publish_general",
            "I have built a game. which platforms alow me to sell it?",
            lambda r: r["route"] == "EPISTEMIC_WEB_ESCALATION" and any(p in r.get("answer", "").lower() for p in ("steam", "epic", "itch.io", "gog")),
        ),
        (
            "T13_cpp_resource_manager_design",
            "can you please design me pseudo code in C++ for a resorce manager?",
            lambda r: (
                r["route"] == "TRIL_ARCH_IR_CODE_DESIGN"
                and r.get("language") == "cpp"
                and "class ResourceManager" in r.get("answer", "")
                and "unordered_map" in r.get("answer", "")
            ),
        ),
        (
            "T14_python_event_bus_design",
            "can you design an event bus class in Python?",
            lambda r: (
                r["route"] == "TRIL_ARCH_IR_CODE_DESIGN"
                and r.get("language") == "python"
                and "class EventBus" in r.get("answer", "")
                and "def subscribe" in r.get("answer", "")
                and "def publish" in r.get("answer", "")
            ),
        ),
    ]

    print(f"\n=== NEXUS-049 VALIDATION SUITE (14 TESTS | BRAVE_API_KEY={'SET' if has_brave else 'UNSET'}) ===", flush=True)
    ok_count = 0
    results = []
    for tid, prompt, check in tests:
        res = tril.handle_turn(prompt, allow_web=True)
        passed = bool(check(res))
        ok_count += int(passed)
        extra = ""
        if res.get("route") == "TRIL_ARCH_IR_CODE_DESIGN":
            extra = f" | class={res.get('verdict')} | lang={res.get('language')} | storage={res.get('storage_primitive')} | code_blocks={res.get('code_blocks_scanned', 0)}"
        elif res.get("search_query"):
            extra = f" | q='{res['search_query']}' | pages={res.get('pages_read_in_ram', 0)}"
        results.append({
            "id": tid,
            "route": res.get("route"),
            "verdict": res.get("verdict"),
            "passed": passed,
        })
        print(f"  [{'PASS' if passed else 'FAIL'}] {tid} ({res.get('elapsed_seconds')}s) | route={res.get('route')}{extra}", flush=True)

    summary = {
        "version": "NEXUS-049-TRIL-ARCH-IR-UNIFIED",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "brave_api_configured": has_brave,
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {n: file_hash(ROOT / n) for n in ("nexus049_arch_ir.py", "nexus049_chat.py")},
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-049 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-049-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-049 (TRIL-ArchIR Code Designer + Brave RAM Reader + Frontier + 1-Bit HLR & Code)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    tril = UnifiedTRIL049(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_049(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
