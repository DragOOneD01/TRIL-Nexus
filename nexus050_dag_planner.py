"""NEXUS-050A: General Multi-Worker DAG & Precedence-Constrained Scheduling Planner + Verifier.

100% native TRIL cognitive planning module (zero foreign LLMs, zero hardcoded puzzle answers,
zero web calls). Solves general non-preemptive multi-worker DAG scheduling problems:
  1. Parses arbitrary worker counts, job names, integer durations, precedence dependencies,
     optional deadlines, and strict JSON output requests from natural English.
  2. Validates DAG acyclicity and computes exact critical-path & total-work lower bounds.
  3. Plans via Critical-Path Priority Scheduling + bounded symmetry-broken Branch-and-Bound
     (when a tighter deadline requires non-greedy packing).
  4. Independently verifies every constraint (worker range, non-negative integer starts,
     non-overlap, precedence, deadline) before emitting any schedule — fail-closed on violations.
"""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
import json
import math
import re
from typing import Any

WORD_NUMS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
}

SCHED_TRIGGER_RE = re.compile(
    r"\b(?:worker|workers|machine|machines|processor|processors|cpu|cores|agent|agents|pipeline|schedule)\b",
    re.I,
)
JOB_TAKES_RE = re.compile(
    r"\b(?:job\s+|task\s+)?([A-Za-z][A-Za-z0-9_]{0,15})\s+(?:takes|duration|requires\s+time|needs)\s+(\d+)(?:\s*(?:time\s+units?|units?|hours?|mins?|minutes?|secs?|seconds?))?(?:\s*\(([^)]{1,120})\))?",
    re.I,
)
SEPARATE_DEP_RE = re.compile(
    r"\b(?:job\s+|task\s+)?([A-Za-z][A-Za-z0-9_]{0,15})\s+(?:depends\s+on|requires|comes\s+after|must\s+follow)\s+([A-Za-z0-9_,\s]+?)(?:[.;\n]|$)",
    re.I,
)
WORKERS_RE = re.compile(
    r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\s+(?:identical\s+|parallel\s+|available\s+)?(?:workers?|machines?|processors?|cores?|agents?)\b",
    re.I,
)
DEADLINE_RE = re.compile(
    r"\b(?:by\s+time|within|before\s+time|deadline(?:\s+of|\s+is)?|at\s+most|finish\s+(?:all\s+(?:jobs|tasks)\s+)?(?:by|within)(?:\s+time)?)\s+(\d+)\b",
    re.I,
)
ONLY_JSON_RE = re.compile(r"\b(?:return\s+only\s+json|output\s+only\s+json|only\s+json|json\s+only)\b", re.I)

NON_JOB_WORDS = {
    "jobs", "job", "tasks", "task", "workers", "worker", "starts", "start", "time", "all",
    "each", "every", "it", "they", "this", "that", "pipeline", "schedule", "depends", "return",
}


@dataclass
class DAGProblem:
    num_workers: int
    jobs: dict[str, int]  # job_id -> integer duration
    deps: dict[str, list[str]]  # job_id -> list of prerequisite job_ids
    deadline: int | None = None
    return_only_json: bool = False
    job_order: list[str] = field(default_factory=list)


def _parse_int_word(tok: str) -> int | None:
    t = tok.strip().lower()
    if t.isdigit():
        return int(t)
    return WORD_NUMS.get(t)


def _extract_dep_ids(clause: str, valid_jobs: set[str]) -> list[str]:
    cleaned = re.sub(r"^\s*(?:depends\s+on|requires|after|following)\s+", "", clause.strip(), flags=re.I)
    tokens = re.findall(r"[A-Za-z][A-Za-z0-9_]{0,15}", cleaned)
    out: list[str] = []
    for tok in tokens:
        if tok.lower() in ("and", "or", "both", "jobs", "job", "tasks", "task", "depends", "on", "after", "requires"):
            continue
        if tok in valid_jobs and tok not in out:
            out.append(tok)
    return out


def parse_dag_scheduling_problem(text: str) -> DAGProblem | None:
    """Parse a general multi-worker DAG scheduling problem from English text; returns None if not a DAG problem."""
    if not SCHED_TRIGGER_RE.search(text):
        return None

    jobs: dict[str, int] = {}
    raw_dep_clauses: dict[str, list[str]] = defaultdict(list)
    job_order: list[str] = []

    for m in JOB_TAKES_RE.finditer(text):
        jid = m.group(1).strip()
        if jid.lower() in NON_JOB_WORDS:
            continue
        dur = int(m.group(2))
        if dur <= 0:
            continue
        if jid not in jobs:
            job_order.append(jid)
        jobs[jid] = dur
        if m.group(3):
            raw_dep_clauses[jid].append(m.group(3))

    if len(jobs) < 2:
        return None

    valid_jobs = set(jobs.keys())
    deps: dict[str, list[str]] = {j: [] for j in job_order}

    for jid, clauses in raw_dep_clauses.items():
        for cl in clauses:
            for d in _extract_dep_ids(cl, valid_jobs):
                if d != jid and d not in deps[jid]:
                    deps[jid].append(d)

    for m in SEPARATE_DEP_RE.finditer(text):
        jid = m.group(1).strip()
        if jid in valid_jobs:
            for d in _extract_dep_ids(m.group(2), valid_jobs):
                if d != jid and d not in deps[jid]:
                    deps[jid].append(d)

    num_workers = 1
    mw = WORKERS_RE.search(text)
    if mw:
        parsed_w = _parse_int_word(mw.group(1))
        if parsed_w and parsed_w >= 1:
            num_workers = parsed_w
    else:
        # Check "Worker must be 1 or 2" / "workers 1..3"
        m_range = re.findall(r"\bworker\s+must\s+be\s+([0-9,\s]+(?:or\s+\d+)?)", text, re.I)
        if m_range:
            nums = [int(x) for x in re.findall(r"\d+", m_range[0])]
            if nums:
                num_workers = max(nums)

    deadline: int | None = None
    md = DEADLINE_RE.search(text)
    if md:
        deadline = int(md.group(1))

    return DAGProblem(
        num_workers=num_workers,
        jobs=jobs,
        deps=deps,
        deadline=deadline,
        return_only_json=bool(ONLY_JSON_RE.search(text)),
        job_order=job_order,
    )


def topological_and_critical_path(prob: DAGProblem) -> tuple[list[str] | None, dict[str, int], dict[str, int]]:
    """Return (topo_order_or_None_if_cycle, bottom_level_cp, earliest_start)."""
    children: dict[str, list[str]] = {j: [] for j in prob.job_order}
    indeg: dict[str, int] = {j: 0 for j in prob.job_order}
    for j in prob.job_order:
        for d in prob.deps[j]:
            children[d].append(j)
            indeg[j] += 1

    q = deque([j for j in prob.job_order if indeg[j] == 0])
    topo: list[str] = []
    while q:
        u = q.popleft()
        topo.append(u)
        for v in children[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)

    if len(topo) != len(prob.job_order):
        return None, {}, {}

    es: dict[str, int] = {}
    for j in topo:
        es[j] = max((es[d] + prob.jobs[d] for d in prob.deps[j]), default=0)

    cp: dict[str, int] = {}
    for j in reversed(topo):
        cp[j] = prob.jobs[j] + max((cp[c] for c in children[j]), default=0)

    return topo, cp, es


def verify_schedule(prob: DAGProblem, sched: dict[str, dict[str, int]]) -> tuple[bool, list[str], int]:
    """Independent fail-closed constraint verifier."""
    errors: list[str] = []
    if set(sched.keys()) != set(prob.jobs.keys()):
        errors.append("Missing or extra jobs in schedule.")
        return False, errors, -1

    worker_intervals: dict[int, list[tuple[int, int, str]]] = defaultdict(list)
    makespan = 0

    for j, info in sched.items():
        w = info.get("worker")
        s = info.get("start")
        if not isinstance(w, int) or not (1 <= w <= prob.num_workers):
            errors.append(f"Job {j}: invalid worker {w} (must be 1..{prob.num_workers}).")
            continue
        if not isinstance(s, int) or s < 0:
            errors.append(f"Job {j}: invalid start {s} (must be integer >= 0).")
            continue
        end = s + prob.jobs[j]
        makespan = max(makespan, end)
        worker_intervals[w].append((s, end, j))

    # Non-overlap check per worker
    for w, intervals in worker_intervals.items():
        intervals.sort()
        for i in range(1, len(intervals)):
            prev_s, prev_e, prev_j = intervals[i - 1]
            curr_s, curr_e, curr_j = intervals[i]
            if curr_s < prev_e:
                errors.append(f"Worker {w} overlap: {prev_j}[{prev_s}..{prev_e}] overlaps {curr_j}[{curr_s}..{curr_e}].")

    # Precedence check
    for j in prob.job_order:
        if j not in sched:
            continue
        sj = sched[j]["start"]
        for d in prob.deps[j]:
            ed = sched[d]["start"] + prob.jobs[d]
            if sj < ed:
                errors.append(f"Dependency violation: {j} starts at {sj} before {d} finishes at {ed}.")

    # Deadline check
    if prob.deadline is not None and makespan > prob.deadline:
        errors.append(f"Makespan {makespan} exceeds deadline {prob.deadline}.")

    return len(errors) == 0, errors, makespan


def _greedy_cp_schedule(prob: DAGProblem, cp: dict[str, int]) -> dict[str, dict[str, int]]:
    """Fast critical-path priority list scheduler."""
    unscheduled = set(prob.job_order)
    finish_time: dict[str, int] = {}
    worker_free = [0] * prob.num_workers
    sched: dict[str, dict[str, int]] = {}

    while unscheduled:
        ready = [j for j in prob.job_order if j in unscheduled and all(d in finish_time for d in prob.deps[j])]
        # Prioritize highest bottom-level critical path, then earliest dependency release, then longer duration
        ready.sort(key=lambda j: (-cp[j], max((finish_time[d] for d in prob.deps[j]), default=0), -prob.jobs[j]))
        j = ready[0]
        dep_ready = max((finish_time[d] for d in prob.deps[j]), default=0)

        # Pick worker yielding earliest start (preferring already-free worker with highest free time <= dep_ready to pack tightly)
        best_w = 0
        best_start = 10**9
        for w_idx in range(prob.num_workers):
            st = max(worker_free[w_idx], dep_ready)
            if st < best_start:
                best_start = st
                best_w = w_idx

        end = best_start + prob.jobs[j]
        worker_free[best_w] = end
        finish_time[j] = end
        sched[j] = {"worker": best_w + 1, "start": best_start}
        unscheduled.remove(j)

    return {j: sched[j] for j in prob.job_order}


def _bounded_bnb_schedule(
    prob: DAGProblem,
    cp: dict[str, int],
    max_nodes: int = 25_000,
) -> tuple[dict[str, dict[str, int]] | None, int]:
    """Bounded priority-guided Branch-and-Bound with worker symmetry breaking."""
    deadline = prob.deadline
    assert deadline is not None
    nodes = 0
    best_sched: dict[str, dict[str, int]] | None = None

    finish_time: dict[str, int] = {}
    sched: dict[str, dict[str, int]] = {}
    worker_free = [0] * prob.num_workers
    remaining = set(prob.job_order)

    def dfs() -> bool:
        nonlocal nodes, best_sched
        nodes += 1
        if nodes > max_nodes:
            return False
        if not remaining:
            best_sched = {j: dict(sched[j]) for j in prob.job_order}
            return True

        ready = [j for j in prob.job_order if j in remaining and all(d in finish_time for d in prob.deps[j])]
        ready.sort(key=lambda j: (-cp[j], -prob.jobs[j]))

        for j in ready:
            dep_ready = max((finish_time[d] for d in prob.deps[j]), default=0)
            # Lower bound check: even starting at dep_ready, can j + its critical tail fit?
            if dep_ready + cp[j] > deadline:
                return False

        # Branch on highest-priority ready job across distinct worker availability states
        for j in ready:
            dep_ready = max((finish_time[d] for d in prob.deps[j]), default=0)
            seen_wf: set[int] = set()
            for w_idx in range(prob.num_workers):
                wf = worker_free[w_idx]
                if wf in seen_wf:
                    continue
                seen_wf.add(wf)
                st = max(wf, dep_ready)
                end = st + prob.jobs[j]
                if end + (cp[j] - prob.jobs[j]) > deadline:
                    continue

                worker_free[w_idx] = end
                finish_time[j] = end
                sched[j] = {"worker": w_idx + 1, "start": st}
                remaining.remove(j)

                if dfs():
                    return True

                remaining.add(j)
                del sched[j]
                del finish_time[j]
                worker_free[w_idx] = wf
        return False

    dfs()
    return best_sched, nodes


def solve_dag_problem(prob: DAGProblem) -> dict[str, Any]:
    """Solve and independently verify a general DAG scheduling problem."""
    topo, cp, es = topological_and_critical_path(prob)
    if topo is None:
        return {
            "feasible": False,
            "reason": "Cyclic dependency detected — no valid precedence-respecting schedule exists.",
            "schedule": None,
            "verified": False,
        }

    crit_len = max(cp.values()) if cp else 0
    total_work = sum(prob.jobs.values())
    work_lb = math.ceil(total_work / prob.num_workers)
    lower_bound = max(crit_len, work_lb)

    if prob.deadline is not None and lower_bound > prob.deadline:
        return {
            "feasible": False,
            "reason": (
                f"Mathematically infeasible: lower bound is {lower_bound} "
                f"(critical path = {crit_len}, total work / {prob.num_workers} workers = {work_lb}) "
                f"> deadline {prob.deadline}."
            ),
            "critical_path": crit_len,
            "schedule": None,
            "verified": True,
        }

    # Pass 1: Critical-path priority scheduling
    sched = _greedy_cp_schedule(prob, cp)
    ok, errs, makespan = verify_schedule(prob, sched)
    search_nodes = 1

    # Pass 2: If greedy missed a tight deadline, run bounded symmetry-broken Branch-and-Bound
    if not ok and prob.deadline is not None:
        bnb_sched, bnb_nodes = _bounded_bnb_schedule(prob, cp, max_nodes=25_000)
        search_nodes += bnb_nodes
        if bnb_sched is not None:
            ok, errs, makespan = verify_schedule(prob, bnb_sched)
            if ok:
                sched = bnb_sched

    if not ok:
        return {
            "feasible": False,
            "reason": f"No feasible schedule found within deadline {prob.deadline} (searched {search_nodes} states). Details: {'; '.join(errs)}",
            "critical_path": crit_len,
            "schedule": None,
            "verified": False,
        }

    return {
        "feasible": True,
        "schedule": sched,
        "makespan": makespan,
        "critical_path": crit_len,
        "search_nodes": search_nodes,
        "verified": True,
        "json_compact": json.dumps(sched, separators=(",", ":")),
    }
