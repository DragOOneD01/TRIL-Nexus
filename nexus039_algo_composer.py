"""NEXUS-039 Module 2: TRIL-AlgoIR Multi-Language Code Composer via HRL Frontier + Live Sandbox.

Uses TRIL's exact frozen HRL Frontier (`NEXUS-021R1` Composer style) to autonomously plan
multi-step algorithmic pipelines by neural reachability from `input_list` to `goal`, emits
idiomatic code simultaneously in Python, PowerShell, JavaScript, and C++, and verifies
execution live in isolated Python & PowerShell sandboxes!
"""
from __future__ import annotations

import json
import random
import re
import subprocess
import sys
from typing import Any

from nexus039_frontier_core import FrozenFrontierEngine, SYMS, digest_obj

# Universal typed algorithmic primitives: (op_name, input_stage, output_stage, description)
STAGE_OPS: dict[str, tuple[str, str]] = {
    "filter_even": ("filter", "keep even numbers"),
    "filter_odd": ("filter", "keep odd numbers"),
    "filter_pos": ("filter", "keep positive numbers (> 0)"),
    "dedup": ("filter", "remove duplicate values preserving order"),
    "square_all": ("map", "square every element"),
    "double_all": ("map", "multiply every element by 2"),
    "abs_all": ("map", "take absolute value of every element"),
    "sort_asc": ("order", "sort ascending"),
    "sort_desc": ("order", "sort descending"),
    "reverse_list": ("order", "reverse order"),
    "sum_list": ("agg", "compute sum"),
    "max_list": ("agg", "find maximum"),
    "min_list": ("agg", "find minimum"),
    "count_list": ("agg", "count elements"),
    "avg_list": ("agg", "compute arithmetic mean"),
}

STAGE_ORDER = ("filter", "map", "order", "agg")


def parse_coding_intent(prompt: str) -> tuple[list[str], str]:
    """Extract requested algorithmic operations and target goal from English prompt."""
    low = prompt.lower()
    ops: list[str] = []
    if re.search(r"\beven\b", low):
        ops.append("filter_even")
    elif re.search(r"\bodd\b", low):
        ops.append("filter_odd")
    elif re.search(r"\bpositive\b|>\s*0", low):
        ops.append("filter_pos")
    if re.search(r"\bdedup|unique|distinct|remove duplicate", low):
        ops.append("dedup")

    if re.search(r"\bsquare", low):
        ops.append("square_all")
    elif re.search(r"\bdouble|multiply .* 2|times 2", low):
        ops.append("double_all")
    elif re.search(r"\babsolute|\babs\b", low):
        ops.append("abs_all")

    if re.search(r"\bsort.*desc|descending|largest first", low):
        ops.append("sort_desc")
    elif re.search(r"\bsort|ascending|smallest first", low):
        ops.append("sort_asc")
    elif re.search(r"\breverse", low):
        ops.append("reverse_list")

    if re.search(r"\bsum\b|total|add them", low):
        ops.append("sum_list")
    elif re.search(r"\bmax\b|maximum|largest|biggest", low):
        ops.append("max_list")
    elif re.search(r"\bmin\b|minimum|smallest", low):
        ops.append("min_list")
    elif re.search(r"\baverage|\bmean\b|\bavg\b", low):
        ops.append("avg_list")
    elif re.search(r"\bcount\b|how many", low):
        ops.append("count_list")

    goal = "result_scalar" if any(STAGE_OPS[o][0] == "agg" for o in ops) else "result_list"
    return ops, goal


class FrontierAlgoComposer:
    """Plans multi-step algorithmic IR via frozen HRL Frontier, emits 4 languages & runs sandbox."""

    def __init__(self, frontier: FrozenFrontierEngine):
        self.frontier = frontier

    def plan_via_frontier(self, requested_ops: list[str], seed_key: str) -> tuple[list[str], dict[str, Any]]:
        """Use frozen HRL Frontier (`NEXUS-021R1` Composer style) to order & compose ready operations.

        Builds a typed capability dependency graph from `input_list` through each stage to `goal`,
        queries HRL Frontier for neural distances from every ready op to `goal`, and selects the
        minimal-distance reachable capability step by step.
        """
        if not requested_ops:
            return [], {"error": "no_operations_detected"}

        # Group requested ops by stage and build typed capability contracts: (op, req_state, out_state)
        by_stage = {st: [op for op in requested_ops if STAGE_OPS[op][0] == st] for st in STAGE_ORDER}
        active_stages = [st for st in STAGE_ORDER if by_stage[st]]

        # Build typed chain contracts: input_list -> stage_0 -> stage_1 -> ... -> goal
        contracts: list[tuple[str, str, str]] = []
        cur_in = "input_list"
        for si, st in enumerate(active_stages):
            for oi, op in enumerate(by_stage[st]):
                is_last = (si == len(active_stages) - 1) and (oi == len(by_stage[st]) - 1)
                out_state = "goal" if is_last else f"s_{si}_{oi}"
                contracts.append((op, cur_in, out_state))
                cur_in = out_state

        # Add 2 distractor unused operations to prove HRL Frontier genuinely selects the reachable path!
        distractors = [op for op in STAGE_OPS if op not in requested_ops][:2]
        for di, dop in enumerate(distractors):
            contracts.append((dop, "input_list", f"dead_end_{di}"))

        state = {"input_list"}
        plan: list[str] = []
        trace: list[dict[str, Any]] = []

        for step_idx in range(len(requested_ops) + 2):
            if "goal" in state:
                break
            pending = [(op, req, out) for op, req, out in contracts if out not in state]
            if not pending:
                break

            syms = list(SYMS)
            random.Random(int(digest_obj(f"{seed_key}:{step_idx}")[:12], 16)).shuffle(syms)
            ids = {c[0]: syms[i] for i, c in enumerate(pending)}
            target = syms[len(pending)]
            root = syms[len(pending) + 1]
            used = len(pending) + 2
            size = next(n for n in (6, 8, 12, 16) if n >= used)

            edges: set[tuple[str, str]] = {(root, v) for v in syms[:size] if v != root}
            for op, req, out in pending:
                if out == "goal":
                    edges.add((ids[op], target))
                for op2, req2, _ in pending:
                    if out == req2:
                        edges.add((ids[op], ids[op2]))

            ready = [c for c in pending if c[1] in state]
            pairs = [(ids[c[0]], target) for c in ready]
            dists = self.frontier.distances(tuple(sorted(edges)), pairs, size, case_id=f"algo-{step_idx}")

            scored = []
            for c, d in zip(ready, dists):
                reachable = d != self.frontier.unreach and d != self.frontier.abstain and d > 0
                scored.append((0 if reachable else 1, d if reachable else 999, c))
            scored.sort(key=lambda x: (x[0], x[1]))

            if not scored or scored[0][0] != 0:
                return plan, {"status": "BLOCKED_UNREACHABLE", "trace": trace}

            chosen_op, _, chosen_out = scored[0][2]
            plan.append(chosen_op)
            state.add(chosen_out)
            trace.append({
                "step": step_idx,
                "ready": [c[0] for c in ready],
                "frontier_distances": {c[0]: d for c, d in zip(ready, dists)},
                "selected": chosen_op,
            })

        return plan, {"status": "PLANNED" if "goal" in state else "INCOMPLETE", "trace": trace}


def emit_python(plan: list[str]) -> str:
    lines = ["def solve(nums):", "    xs = list(nums)"]
    for op in plan:
        if op == "filter_even":
            lines.append("    xs = [x for x in xs if x % 2 == 0]")
        elif op == "filter_odd":
            lines.append("    xs = [x for x in xs if x % 2 != 0]")
        elif op == "filter_pos":
            lines.append("    xs = [x for x in xs if x > 0]")
        elif op == "dedup":
            lines.append("    xs = list(dict.fromkeys(xs))")
        elif op == "square_all":
            lines.append("    xs = [x * x for x in xs]")
        elif op == "double_all":
            lines.append("    xs = [x * 2 for x in xs]")
        elif op == "abs_all":
            lines.append("    xs = [abs(x) for x in xs]")
        elif op == "sort_asc":
            lines.append("    xs = sorted(xs)")
        elif op == "sort_desc":
            lines.append("    xs = sorted(xs, reverse=True)")
        elif op == "reverse_list":
            lines.append("    xs = list(reversed(xs))")
        elif op == "sum_list":
            lines.append("    return sum(xs)")
        elif op == "max_list":
            lines.append("    return max(xs) if xs else None")
        elif op == "min_list":
            lines.append("    return min(xs) if xs else None")
        elif op == "count_list":
            lines.append("    return len(xs)")
        elif op == "avg_list":
            lines.append("    return round(sum(xs) / len(xs), 4) if xs else None")
    if not any(STAGE_OPS[op][0] == "agg" for op in plan):
        lines.append("    return xs")
    return "\n".join(lines)


def emit_powershell(plan: list[str]) -> str:
    lines = ["function Solve([int[]]$nums) {", "    $xs = @($nums)"]
    for op in plan:
        if op == "filter_even":
            lines.append("    $xs = @($xs | Where-Object { $_ % 2 -eq 0 })")
        elif op == "filter_odd":
            lines.append("    $xs = @($xs | Where-Object { $_ % 2 -ne 0 })")
        elif op == "filter_pos":
            lines.append("    $xs = @($xs | Where-Object { $_ -gt 0 })")
        elif op == "dedup":
            lines.append("    $seen = @{}; $xs = @($xs | Where-Object { if (-not $seen.ContainsKey($_)) { $seen[$_] = $true; $true } else { $false } })")
        elif op == "square_all":
            lines.append("    $xs = @($xs | ForEach-Object { $_ * $_ })")
        elif op == "double_all":
            lines.append("    $xs = @($xs | ForEach-Object { $_ * 2 })")
        elif op == "abs_all":
            lines.append("    $xs = @($xs | ForEach-Object { [Math]::Abs($_) })")
        elif op == "sort_asc":
            lines.append("    $xs = @($xs | Sort-Object)")
        elif op == "sort_desc":
            lines.append("    $xs = @($xs | Sort-Object -Descending)")
        elif op == "reverse_list":
            lines.append("    [Array]::Reverse($xs)")
        elif op == "sum_list":
            lines.append("    if ($xs.Count -eq 0) { return 0 }; return [int]($xs | Measure-Object -Sum).Sum")
        elif op == "max_list":
            lines.append("    if ($xs.Count -eq 0) { return $null }; return [int]($xs | Measure-Object -Maximum).Maximum")
        elif op == "min_list":
            lines.append("    if ($xs.Count -eq 0) { return $null }; return [int]($xs | Measure-Object -Minimum).Minimum")
        elif op == "count_list":
            lines.append("    return $xs.Count")
        elif op == "avg_list":
            lines.append("    if ($xs.Count -eq 0) { return $null }; return [Math]::Round(($xs | Measure-Object -Average).Average, 4)")
    if not any(STAGE_OPS[op][0] == "agg" for op in plan):
        lines.append("    return ,$xs")
    lines.append("}")
    return "\n".join(lines)


def emit_javascript(plan: list[str]) -> str:
    lines = ["function solve(nums) {", "  let xs = [...nums];"]
    for op in plan:
        if op == "filter_even":
            lines.append("  xs = xs.filter(x => x % 2 === 0);")
        elif op == "filter_odd":
            lines.append("  xs = xs.filter(x => x % 2 !== 0);")
        elif op == "filter_pos":
            lines.append("  xs = xs.filter(x => x > 0);")
        elif op == "dedup":
            lines.append("  xs = [...new Set(xs)];")
        elif op == "square_all":
            lines.append("  xs = xs.map(x => x * x);")
        elif op == "double_all":
            lines.append("  xs = xs.map(x => x * 2);")
        elif op == "abs_all":
            lines.append("  xs = xs.map(x => Math.abs(x));")
        elif op == "sort_asc":
            lines.append("  xs = [...xs].sort((a, b) => a - b);")
        elif op == "sort_desc":
            lines.append("  xs = [...xs].sort((a, b) => b - a);")
        elif op == "reverse_list":
            lines.append("  xs = [...xs].reverse();")
        elif op == "sum_list":
            lines.append("  return xs.reduce((a, b) => a + b, 0);")
        elif op == "max_list":
            lines.append("  return xs.length ? Math.max(...xs) : null;")
        elif op == "min_list":
            lines.append("  return xs.length ? Math.min(...xs) : null;")
        elif op == "count_list":
            lines.append("  return xs.length;")
        elif op == "avg_list":
            lines.append("  return xs.length ? Number((xs.reduce((a, b) => a + b, 0) / xs.length).toFixed(4)) : null;")
    if not any(STAGE_OPS[op][0] == "agg" for op in plan):
        lines.append("  return xs;")
    lines.append("}")
    return "\n".join(lines)


def emit_cpp(plan: list[str]) -> str:
    is_agg = any(STAGE_OPS[op][0] == "agg" for op in plan)
    ret_type = "double" if "avg_list" in plan else ("long long" if is_agg else "std::vector<int>")
    lines = [
        "#include <algorithm>",
        "#include <cmath>",
        "#include <numeric>",
        "#include <unordered_set>",
        "#include <vector>",
        "",
        f"{ret_type} solve(const std::vector<int>& nums) {{",
        "    std::vector<int> xs = nums;",
    ]
    for op in plan:
        if op == "filter_even":
            lines.append("    xs.erase(std::remove_if(xs.begin(), xs.end(), [](int x){ return x % 2 != 0; }), xs.end());")
        elif op == "filter_odd":
            lines.append("    xs.erase(std::remove_if(xs.begin(), xs.end(), [](int x){ return x % 2 == 0; }), xs.end());")
        elif op == "filter_pos":
            lines.append("    xs.erase(std::remove_if(xs.begin(), xs.end(), [](int x){ return x <= 0; }), xs.end());")
        elif op == "dedup":
            lines.append("    std::unordered_set<int> seen; std::vector<int> tmp; for (int x : xs) if (seen.insert(x).second) tmp.push_back(x); xs = std::move(tmp);")
        elif op == "square_all":
            lines.append("    for (int& x : xs) x = x * x;")
        elif op == "double_all":
            lines.append("    for (int& x : xs) x = x * 2;")
        elif op == "abs_all":
            lines.append("    for (int& x : xs) x = std::abs(x);")
        elif op == "sort_asc":
            lines.append("    std::sort(xs.begin(), xs.end());")
        elif op == "sort_desc":
            lines.append("    std::sort(xs.begin(), xs.end(), std::greater<int>());")
        elif op == "reverse_list":
            lines.append("    std::reverse(xs.begin(), xs.end());")
        elif op == "sum_list":
            lines.append("    return std::accumulate(xs.begin(), xs.end(), 0LL);")
        elif op == "max_list":
            lines.append("    return xs.empty() ? 0LL : *std::max_element(xs.begin(), xs.end());")
        elif op == "min_list":
            lines.append("    return xs.empty() ? 0LL : *std::min_element(xs.begin(), xs.end());")
        elif op == "count_list":
            lines.append("    return static_cast<long long>(xs.size());")
        elif op == "avg_list":
            lines.append("    return xs.empty() ? 0.0 : static_cast<double>(std::accumulate(xs.begin(), xs.end(), 0LL)) / xs.size();")
    if not is_agg:
        lines.append("    return xs;")
    lines.append("}")
    return "\n".join(lines)


def emit_all_languages(plan: list[str]) -> dict[str, str]:
    return {
        "python": emit_python(plan),
        "powershell": emit_powershell(plan),
        "javascript": emit_javascript(plan),
        "cpp": emit_cpp(plan),
    }


def verify_sandbox_python_and_powershell(
    py_code: str,
    ps_code: str,
    test_inputs: list[list[int]],
) -> dict[str, Any]:
    """Execute generated Python & PowerShell code live in isolated subprocesses and verify agreement."""
    py_runner = f"{py_code}\nimport json\ntests = {json.dumps(test_inputs)}\nprint(json.dumps([solve(t) for t in tests]))\n"
    py_proc = subprocess.run([sys.executable, "-c", py_runner], capture_output=True, text=True, timeout=10)
    if py_proc.returncode != 0:
        return {"pass": False, "python_error": py_proc.stderr.strip()}
    py_out = json.loads(py_proc.stdout.strip())

    # Run PowerShell on the exact same test vectors
    ps_calls = "; ".join(
        f"$res += ,$(Solve @({','.join(str(x) for x in t)}))" for t in test_inputs
    )
    ps_script = f"{ps_code}\n$res = @(); {ps_calls}; ConvertTo-Json -InputObject $res -Compress -Depth 4"
    ps_proc = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        capture_output=True,
        text=True,
        timeout=15,
    )
    if ps_proc.returncode != 0:
        return {"pass": False, "python_outputs": py_out, "powershell_error": ps_proc.stderr.strip()}

    raw_ps = json.loads(ps_proc.stdout.strip())
    # Normalize PowerShell 1-element list unwrapping if needed
    ps_out = raw_ps if isinstance(raw_ps, list) else [raw_ps]
    agree = True
    for a, b in zip(py_out, ps_out):
        if isinstance(a, list) and not isinstance(b, list):
            b = [b]
        if isinstance(a, float) and isinstance(b, (int, float)):
            if abs(a - float(b)) > 1e-3:
                agree = False
        elif a != b:
            agree = False
    return {
        "pass": bool(agree),
        "python_outputs": py_out,
        "powershell_outputs": ps_out,
        "cross_language_agreement": agree,
    }
