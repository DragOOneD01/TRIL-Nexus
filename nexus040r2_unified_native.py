"""NEXUS-040R2: 100% Native Unified TRIL-Nexus + Direct Math / Kinematics & Fluff-Filtering.

Reuses nexus040r1_unified_native without modifying any prior delivered files.
Adds safe AST-based math evaluation (`square root of 1440`, powers, percentages, factorials,
arithmetic expressions, and speed/time/distance kinematics) that ignores conversational fluff
(e.g. 'you seems to be smart. calculate me please square root of 1440').
"""
from __future__ import annotations

import argparse
import ast
import math
import operator
from pathlib import Path
import re
import time
from typing import Any

from nexus.checkpoint import file_hash, write_json
import nexus034_ephemeral_graph as r34
import nexus040_unified_native as base040
import nexus040r1_unified_native as base040r1

ROOT = Path(__file__).resolve().parent

COMPLIMENT_RE = re.compile(r"\b(?:you\s+seem(?:s)?\s+to\s+be\s+smart|you\s+are\s+smart|good\s+job|well\s+done|nice\s+work)\b", re.I)

SQRT_RE = re.compile(r"(?:square\s+root\s+of|sqrt\s*\(?)\s*(-?\d+(?:\.\d+)?)\)?", re.I)
CBRT_RE = re.compile(r"(?:cube\s+root\s+of|cbrt\s*\(?)\s*(-?\d+(?:\.\d+)?)\)?", re.I)
FACT_RE = re.compile(r"(?:factorial\s+of\s+(\d+)|(\d+)\s*!)", re.I)
PCT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:percent|%)\s+of\s+(\d+(?:\.\d+)?)", re.I)
POW_RE = re.compile(r"(-?\d+(?:\.\d+)?)\s*(?:to\s+the\s+power\s+of|\^|\*\*)\s*(-?\d+(?:\.\d+)?)", re.I)
ARITH_EXPR_RE = re.compile(r"(?<![A-Za-z0-9_])(\(?-?\d+(?:\.\d+)?(?:\s*[\+\-\*/\^]\s*\(?-?\d+(?:\.\d+)?\)?)+\)?)(?![A-Za-z0-9_])")

SPEED_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(km/h|kmph|kilomet(?:er|re)s?\s+per\s+hour|m/s)", re.I)
TIME_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(hours?|hrs?|minutes?|mins?|seconds?|secs?)", re.I)
DIST_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(kilomet(?:er|re)s?|km|meters?|metres?|m)\b", re.I)

SAFE_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
}
SAFE_UNOPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def _safe_eval_ast(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _safe_eval_ast(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and type(node.op) in SAFE_UNOPS:
        return float(SAFE_UNOPS[type(node.op)](_safe_eval_ast(node.operand)))
    if isinstance(node, ast.BinOp) and type(node.op) in SAFE_BINOPS:
        left = _safe_eval_ast(node.left)
        right = _safe_eval_ast(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 1000:
            raise ValueError("Exponent too large")
        return float(SAFE_BINOPS[type(node.op)](left, right))
    raise ValueError("Unsupported AST node")


def _fmt_num(val: float) -> str:
    if abs(val - round(val)) < 1e-9:
        return str(int(round(val)))
    return f"{val:.6f}".rstrip("0").rstrip(".")


def _simplify_sqrt_int(n: int) -> str | None:
    if n < 0:
        return None
    out = 1
    rem = n
    d = 2
    while d * d <= rem:
        while rem % (d * d) == 0:
            out *= d
            rem //= d * d
        d += 1
    if rem == 1:
        return str(out)
    if out > 1:
        return f"{out}*sqrt({rem})"
    return f"sqrt({rem})"


def try_solve_math(text: str) -> dict[str, Any] | None:
    """Detect and solve direct mathematical / kinematic calculations, ignoring conversational fluff."""
    prefix = "Thank you! " if COMPLIMENT_RE.search(text) else ""

    # 1. Square root
    m = SQRT_RE.search(text)
    if m:
        val = float(m.group(1))
        if val < 0:
            return {"route": "NATIVE_MATH_ENGINE", "verdict": "UNDEFINED_REAL", "answer": f"{prefix}Answer: The square root of a negative number ({_fmt_num(val)}) is not a real number."}
        res = math.sqrt(val)
        exact = _simplify_sqrt_int(int(val)) if val.is_integer() and val <= 10**7 else None
        extra = f" (exact: {exact})" if exact and exact != _fmt_num(res) else ""
        return {
            "route": "NATIVE_MATH_ENGINE",
            "verdict": _fmt_num(res),
            "answer": f"{prefix}Answer: The square root of {_fmt_num(val)} is {_fmt_num(res)}{extra}.",
        }

    # 2. Cube root
    m = CBRT_RE.search(text)
    if m:
        val = float(m.group(1))
        res = math.copysign(abs(val) ** (1.0 / 3.0), val)
        return {
            "route": "NATIVE_MATH_ENGINE",
            "verdict": _fmt_num(res),
            "answer": f"{prefix}Answer: The cube root of {_fmt_num(val)} is {_fmt_num(res)}.",
        }

    # 3. Factorial
    m = FACT_RE.search(text)
    if m:
        n = int(m.group(1) or m.group(2))
        if n > 170:
            return {"route": "NATIVE_MATH_ENGINE", "verdict": "TOO_LARGE", "answer": f"{prefix}Answer: {n}! is too large to display cleanly."}
        res = math.factorial(n)
        return {
            "route": "NATIVE_MATH_ENGINE",
            "verdict": str(res),
            "answer": f"{prefix}Answer: {n}! = {res}.",
        }

    # 4. Percentage ("X percent of Y")
    m = PCT_RE.search(text)
    if m:
        pct, base = float(m.group(1)), float(m.group(2))
        res = (pct / 100.0) * base
        return {
            "route": "NATIVE_MATH_ENGINE",
            "verdict": _fmt_num(res),
            "answer": f"{prefix}Answer: {_fmt_num(pct)}% of {_fmt_num(base)} is {_fmt_num(res)}.",
        }

    # 5. Power ("X to the power of Y")
    m = POW_RE.search(text)
    if m:
        a, b = float(m.group(1)), float(m.group(2))
        if abs(b) <= 500:
            res = a ** b
            return {
                "route": "NATIVE_MATH_ENGINE",
                "verdict": _fmt_num(res),
                "answer": f"{prefix}Answer: {_fmt_num(a)} ^ {_fmt_num(b)} = {_fmt_num(res)}.",
            }

    # 6. Kinematics (speed + time -> distance)
    sm = SPEED_RE.search(text)
    tm = TIME_RE.search(text)
    if sm and tm and not DIST_RE.search(text.replace(sm.group(0), "")):
        spd = float(sm.group(1))
        s_unit = sm.group(2).lower()
        t_val = float(tm.group(1))
        t_unit = tm.group(2).lower()
        spd_kmh = spd * 3.6 if "m/s" in s_unit else spd
        if t_unit.startswith("min"):
            t_hr = t_val / 60.0
        elif t_unit.startswith("sec"):
            t_hr = t_val / 3600.0
        else:
            t_hr = t_val
        dist_km = spd_kmh * t_hr
        return {
            "route": "NATIVE_MATH_KINEMATICS",
            "verdict": f"{_fmt_num(dist_km)} km",
            "answer": f"{prefix}Answer: At {_fmt_num(spd_kmh)} km/h for {_fmt_num(t_val)} {t_unit}, the distance is {_fmt_num(dist_km)} km.",
        }

    # 7. Direct arithmetic expression (e.g., "calculate (12 + 8) * 5")
    m = ARITH_EXPR_RE.search(text)
    if m:
        expr = m.group(1).replace("^", "**")
        try:
            tree = ast.parse(expr, mode="eval")
            res = _safe_eval_ast(tree)
            return {
                "route": "NATIVE_MATH_ENGINE",
                "verdict": _fmt_num(res),
                "answer": f"{prefix}Answer: {m.group(1)} = {_fmt_num(res)}.",
            }
        except Exception:
            pass

    return None


class UnifiedNativeTRILR2(base040r1.UnifiedNativeTRILR1):
    def handle_turn(self, text: str, allow_web: bool | None = None) -> dict[str, Any]:
        t0 = time.perf_counter()
        # Check direct mathematical / kinematic calculations first (ignoring conversational fluff!)
        math_res = try_solve_math(text)
        if math_res is not None:
            math_res["elapsed_seconds"] = round(time.perf_counter() - t0, 2)
            return math_res
        return super().handle_turn(text, allow_web=allow_web)


def run_tests_r2(tril: UnifiedNativeTRILR2, out_root: Path) -> Path:
    t0 = time.perf_counter()
    out_dir = out_root / str(time.time_ns())
    out_dir.mkdir(parents=True, exist_ok=True)

    tests = [
        ("T1_greeting", "hello", lambda r: r["route"] == "CONVERSATION_GREETING"),
        ("T2_capabilities", "can you code something?", lambda r: r["route"] == "CONVERSATION_CAPABILITIES"),
        ("T3_owner_cars", "a car is blue and another is red. I have 100 cars blue but none red. how many cars I have?", lambda r: r["verdict"] == ["100"]),
        ("T4_owner_planes_and_destroy", "one plane is fast but weak defended and punch alot of firepower. the other plane is slow but heavly defended and puch just a bit of firepower. which plane do you think will win in a fight? if I destroy them both, they will survive?", lambda r: r["verdict"] == ["TRADEOFF", "NO"]),
        ("T5_owner_third_ai", "one AI is fast but give bad answers, the second is slow but give good ansers. The third is between them. what does the third?", lambda r: len(r["verdict"]) == 1 and "medium" in r["verdict"][0].lower()),
        ("T6_learn_this", "learn this: Hyperion is a moon of Saturn.", lambda r: r["verdict"] == "LEARNED"),
        ("T7_recall_learned", "Is Hyperion a moon of Saturn?", lambda r: r["verdict"] == ["YES"]),
        ("T8_code_4langs_sandbox", "write code to filter positive numbers, square them, and compute their sum", lambda r: r["route"] == "HRL_FRONTIER_ALGOIR_CODE" and r["sandbox"]["pass"]),
        ("T9_deepen_domain_live", "deepen aerodynamics", lambda r: r["route"] == "ACADEMY_DEEPEN_DOMAIN" and r["notes_count"] >= 1 and r["persisted_internet_bytes"] == 0),
        ("T10_owner_compliment_sqrt", "you seems to be smart. calculate me please square root of 1440", lambda r: r["route"] == "NATIVE_MATH_ENGINE" and r["verdict"].startswith("37.9473")),
    ]

    print("\n=== NEXUS-040R2 UNIFIED 100% NATIVE TRIL VALIDATION SUITE (10 TESTS) ===", flush=True)
    ok_count = 0
    results = []
    for tid, prompt, check in tests:
        res = tril.handle_turn(prompt, allow_web=True)
        passed = bool(check(res))
        ok_count += int(passed)
        results.append({"id": tid, "route": res.get("route"), "verdict": res.get("verdict"), "elapsed": res.get("elapsed_seconds"), "passed": passed})
        print(f"  [{'PASS' if passed else 'FAIL'}] {tid} ({res.get('elapsed_seconds')}s) | route={res.get('route')} | verdict={res.get('verdict')}", flush=True)

    summary = {
        "version": "NEXUS-040R2-UNIFIED-NATIVE-MATH",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {"nexus040r2_unified_native.py": file_hash(ROOT / "nexus040r2_unified_native.py")},
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-040R2 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
    print(f"Summary saved: {summary_path}", flush=True)
    return summary_path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hlr-ckpt", type=Path, default=r34.DEFAULT_HLR_CKPT)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-040R2-UNIFIED-NATIVE")
    args = ap.parse_args()

    print("Loading TRIL-Nexus NEXUS-040R2 (100% Native: HRL Frontier + Academy + 1-bit HLR + AlgoIR + Math)...", flush=True)
    journal = (args.out_root / f"test_journal_{time.time_ns()}.jsonl") if args.test and not args.interactive else (args.out_root / "academy_learned_rules.jsonl")
    tril = UnifiedNativeTRILR2(
        hlr_ckpt=args.hlr_ckpt,
        journal_path=journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_r2(tril, args.out_root)
    if args.interactive:
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
