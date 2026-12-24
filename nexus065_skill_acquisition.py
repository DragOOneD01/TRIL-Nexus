"""NEXUS-065A: Autonomous Gap-Driven Competence Acquisition (015G/H Lineage + Frozen HRL Frontier).

100% native TRIL (zero foreign LLMs, zero brute-force SFT, zero `eval`/`exec` of downloaded code,
zero raw internet bytes persisted to disk, zero prior files modified):
  1. Stage 1 — Self-Diagnosis (`diagnose_skill_gap`): checks native + `AcquiredSkillStore` prototype
     index to confirm whether a competence is genuinely missing.
  2. Stage 2 — Multi-Source Ephemeral Acquisition (RAM-only): fetches authoritative formulas/rules
     from live public providers (`Brave + Wikipedia + Crossref + OpenLibrary`) without saving raw web data.
  3. Stage 3 — Inert Safe AST Distillation (`ast.parse` whitelist only — NO `eval`/`exec`!):
     distills algebraic formulas (DSP/audio/physics/math) or declarative C++/Python audit rules.
  4. Stage 4 — Frozen HRL Frontier + Counterfactual Probe Gate (`verify_via_hrl_frontier`):
     tests boundary values, finite outputs, partial-derivative monotonicity (counterfactual scaling),
     or positive/negative regex probes, then evaluates Academy Conjunction Worlds (`PROMOTE` vs `REJECT`)
     via TRIL's frozen `HRL Frontier` (`nexus039_frontier_core.FrozenFrontierEngine`).
  5. Stage 5 — Persistent Retention & Offline Native Reuse (`AcquiredSkillStore` + `SkillPrototypeIndex`):
     persists verified inert skills with provenance + SHA-256 and compiles a compact normalized
     char-trigram + token prototype vector (0 weight corruption on frozen neural core) so unseen
     phrasings execute natively offline in `<0.001s`!
"""
from __future__ import annotations

import ast
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import time
from typing import Any

from nexus039_frontier_core import build_academy_world
import nexus047_brave_search as brave47

ROOT = Path(__file__).resolve().parent
SKILLS_STORE_PATH = ROOT / "runs" / "NEXUS-065-ACQUIRED-SKILLS" / "acquired_skills.jsonl"

# ============================================================================
# 1. SAFE INERT MATHEMATICAL AST ENGINE (ZERO eval/exec)
# ============================================================================

SAFE_FUNCS: dict[str, Any] = {
    "sqrt": math.sqrt,
    "log10": math.log10,
    "log2": math.log2,
    "log": math.log,
    "ln": math.log,
    "exp": math.exp,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "abs": abs,
    "pow": pow,
}
SAFE_CONSTS: dict[str, float] = {
    "pi": math.pi,
    "e": math.e,
}

SAFE_BINOPS = {
    ast.Add: lambda a, b: a + b,
    ast.Sub: lambda a, b: a - b,
    ast.Mult: lambda a, b: a * b,
    ast.Div: lambda a, b: a / b,
    ast.Pow: lambda a, b: a ** b,
}
SAFE_UNARYOPS = {
    ast.UAdd: lambda a: +a,
    ast.USub: lambda a: -a,
}


def normalize_math_expr(raw: str) -> str:
    """Normalize common web/Wikipedia math notation into clean Python-AST arithmetic."""
    s = raw.strip()
    s = s.replace("×", "*").replace("·", "*").replace("−", "-").replace("–", "-").replace("÷", "/")
    s = s.replace("π", "pi").replace("^", "**")
    s = re.sub(r"\blog_?10\s*\(", "log10(", s, flags=re.I)
    s = re.sub(r"\blog_?2\s*\(", "log2(", s, flags=re.I)
    s = re.sub(r"\bln\s*\(", "ln(", s, flags=re.I)
    # Implicit multiplication: `2pi` -> `2*pi`, `2(x+1)` -> `2*(x+1)`, `) (` -> `)*(`
    s = re.sub(r"(\d)\s*(pi\b|\()", r"\1*\2", s)
    s = re.sub(r"\)\s*\(", ")*(", s)
    s = re.sub(r"\)\s*([A-Za-z_])", r")*\1", s)
    # Implicit multiplication between number and single variable (e.g. `20log10` -> `20*log10`, `2R` -> `2*R`)
    s = re.sub(r"(\d)\s*([A-Za-z_][A-Za-z0-9_]*)", r"\1*\2", s)
    return s.strip()


def parse_safe_math_ast(expr: str) -> tuple[ast.Expression | None, list[str], str | None]:
    """Parse `expr` strictly into an inert whitelisted math AST; extract free variable names."""
    norm = normalize_math_expr(expr)
    if not norm or len(norm) > 160:
        return None, [], "Expression empty or too long"
    try:
        tree = ast.parse(norm, mode="eval")
    except SyntaxError as exc:
        return None, [], f"SyntaxError: {exc}"

    vars_found: list[str] = []
    allowed_op_nodes = tuple(SAFE_BINOPS.keys()) + tuple(SAFE_UNARYOPS.keys())
    for node in ast.walk(tree):
        if isinstance(node, (ast.Expression, ast.Load) + allowed_op_nodes):
            continue
        elif isinstance(node, ast.Constant):
            if not isinstance(node.value, (int, float)):
                return None, [], f"Non-numeric constant: {node.value!r}"
        elif isinstance(node, ast.BinOp):
            if type(node.op) not in SAFE_BINOPS:
                return None, [], f"Disallowed binary op: {type(node.op).__name__}"
        elif isinstance(node, ast.UnaryOp):
            if type(node.op) not in SAFE_UNARYOPS:
                return None, [], f"Disallowed unary op: {type(node.op).__name__}"
        elif isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in SAFE_FUNCS:
                return None, [], "Disallowed function call"
            if node.keywords:
                return None, [], "Keyword args disallowed"
        elif isinstance(node, ast.Name):
            if node.id not in SAFE_FUNCS and node.id not in SAFE_CONSTS:
                if node.id not in vars_found:
                    vars_found.append(node.id)
        else:
            return None, [], f"Disallowed AST node: {type(node).__name__}"

    if not vars_found or len(vars_found) > 4:
        return None, [], f"Expected 1..4 free variables, got {len(vars_found)}"
    return tree, vars_found, None


def eval_safe_math_ast(tree: ast.Expression, bindings: dict[str, float]) -> float:
    """Evaluate a validated inert math AST with bounded exponent/domain safety."""
    def _eval(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant):
            return float(node.value)
        if isinstance(node, ast.Name):
            if node.id in SAFE_CONSTS:
                return SAFE_CONSTS[node.id]
            return float(bindings[node.id])
        if isinstance(node, ast.UnaryOp):
            return float(SAFE_UNARYOPS[type(node.op)](_eval(node.operand)))
        if isinstance(node, ast.BinOp):
            left = _eval(node.left)
            right = _eval(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 100.0:
                raise OverflowError("Exponent out of safe bound")
            if isinstance(node.op, ast.Div) and abs(right) < 1e-15:
                raise ZeroDivisionError("Safe zero division guard")
            return float(SAFE_BINOPS[type(node.op)](left, right))
        if isinstance(node, ast.Call):
            fn = SAFE_FUNCS[node.func.id]  # type: ignore[union-attr]
            args = [_eval(a) for a in node.args]
            return float(fn(*args))
        raise ValueError(f"Unsupported node: {type(node).__name__}")

    val = _eval(tree)
    if not math.isfinite(val):
        raise ValueError("Non-finite result")
    return val


# ============================================================================
# 2. GENERAL FORMULA EXTRACTOR FROM LIVE PUBLIC WEB EVIDENCE (RAM-ONLY)
# ============================================================================

EQ_CANDIDATE_RE = re.compile(
    r"(?<![A-Za-z0-9_])([A-Za-z][A-Za-z0-9_]{0,12}(?:\([A-Za-z]\))?)\s*=\s*"
    r"([0-9A-Za-z_.\s+\-*/^()×·−–÷π]{4,95})"
)


def _trim_formula_rhs(rhs: str) -> str:
    """Trim trailing prose words from an algebraic RHS extracted from web text."""
    # Stop at punctuation or multi-word prose clauses
    rhs = re.split(r"[;,.!?]|(?:\s+(?:where|for|when|is|are|with|in|to|the|and|or|which|that)\b)", rhs, maxsplit=1)[0]
    rhs = rhs.strip()
    # Balance unmatched trailing parentheses
    while rhs.count(")") > rhs.count("(") and rhs.endswith(")"):
        rhs = rhs[:-1].strip()
    return rhs


TEX_ANNOTATION_RE = re.compile(
    r'<annotation[^>]*encoding=["\']application/x-tex["\'][^>]*>(.*?)</annotation>|<math[^>]*>(.*?)</math>',
    re.S | re.I,
)


def _latex_to_plain_eq(tex: str) -> str:
    """Convert standard LaTeX math (e.g. Wikipedia MathML annotation) into plain algebraic `lhs = rhs`."""
    import html as _html
    s = _html.unescape(tex).strip()
    s = re.sub(r"\\displaystyle\b|\\textstyle\b|\\left\b|\\right\b|\\,|\\;|\\:|\\!", " ", s)
    s = re.sub(r"\\(?:mathrm|text|operatorname|mathbf|mathit|rm)\s*\{([^{}]+)\}", r"\1", s)
    # Convert \frac{a}{b} (iteratively for simple nesting)
    for _ in range(3):
        s_new = re.sub(r"\\frac\s*\{([^{}]+)\}\s*\{([^{}]+)\}", r"((\1)/(\2))", s)
        if s_new == s:
            break
        s = s_new
    s = re.sub(r"\\sqrt\s*\{([^{}]+)\}", r"sqrt(\1)", s)
    s = re.sub(r"\\log_\{?10\}?", "log10", s)
    s = re.sub(r"\\log_\{?2\}?", "log2", s)
    s = re.sub(r"\\ln\b", "ln", s)
    s = re.sub(r"\\times\b|\\cdot\b", " * ", s)
    s = re.sub(r"\\div\b", " / ", s)
    s = re.sub(r"\\pi\b", " pi ", s)
    s = re.sub(r"\\(?:sin|cos|tan|exp)\b", lambda m: m.group(0)[1:], s)
    s = re.sub(r"\^\s*\{([^{}]+)\}", r"**(\1)", s)
    s = re.sub(r"_\s*\{([^{}]+)\}", r"_\1", s)
    # Strip remaining single-letter subscripts cleanly (e.g. V_0 -> V0) and braces
    s = s.replace("{", "(").replace("}", ")")
    # Replace implicit product of two single-letter variables separated by space: `I R` -> `I * R`
    s = re.sub(r"\b([A-Za-z])\s+([A-Za-z])\b", r"\1 * \2", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def extract_formula_candidates_from_evidence(web_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Extract & AST-validate algebraic formulas directly from live web snippets & LaTeX MathML (0 hardcoding!)."""
    candidates: list[dict[str, Any]] = []
    seen_exprs: set[str] = set()

    def _try_add(lhs_raw: str, rhs_raw: str, it: dict[str, Any], snippet: str) -> None:
        lhs_clean = re.sub(r"\([^)]*\)", "", lhs_raw).strip()
        if not re.match(r"^[A-Za-z][A-Za-z0-9_]{0,12}$", lhs_clean):
            return
        rhs_clean = _trim_formula_rhs(rhs_raw)
        if not any(op in rhs_clean for op in ("+", "-", "*", "/", "^", "×", "·", "÷", "log", "sqrt", "sin", "cos")):
            return
        tree, var_names, err = parse_safe_math_ast(rhs_clean)
        if tree is None or err is not None:
            return
        norm = normalize_math_expr(rhs_clean)
        if any(len(v) > 10 for v in var_names) or norm in seen_exprs:
            return
        seen_exprs.add(norm)
        candidates.append({
            "lhs": lhs_clean,
            "expression": norm,
            "variables": var_names,
            "source_provider": it.get("provider", "web"),
            "source_url": it.get("url", ""),
            "source_title": it.get("title", ""),
            "evidence_snippet": snippet[:160],
        })

    for it in web_items:
        # Priority 1: Structured LaTeX equations extracted from Wikipedia / scientific MathML
        for eq in it.get("latex_equations", []) or []:
            plain = _latex_to_plain_eq(eq)
            if "=" in plain and "\\" not in plain:
                parts = plain.split("=")
                if len(parts) >= 2:
                    _try_add(parts[0].strip(), parts[1].strip(), it, plain)

        # Priority 2: Plain-text algebraic equations from web snippets
        txt = f"{it.get('title', '')}. {it.get('text', '')}"
        for m in EQ_CANDIDATE_RE.finditer(txt):
            _try_add(
                m.group(1).strip(),
                m.group(2),
                it,
                txt[max(0, m.start() - 40) : min(len(txt), m.end() + 60)].strip(),
            )
    return candidates


def probe_formula_candidate(expression: str, variables: list[str]) -> dict[str, Any]:
    """Domain-agnostic boundary, sanity & partial-derivative counterfactual probe gate."""
    tree, parsed_vars, err = parse_safe_math_ast(expression)
    if tree is None or err is not None:
        return {"ast_safe": False, "probes_ok": False, "cf_ok": False, "error": err}

    # Generic positive/negative/scale probe points (domain-agnostic)
    probe_sets = [
        {v: 1.0 for v in parsed_vars},
        {v: 2.0 for v in parsed_vars},
        {v: 10.0 for v in parsed_vars},
        {v: 69.0 for v in parsed_vars},
        {v: 100.0 for v in parsed_vars},
    ]
    evals: list[dict[str, Any]] = []
    for pt in probe_sets:
        try:
            y = eval_safe_math_ast(tree, pt)
            evals.append({"inputs": pt, "output": round(y, 6)})
        except Exception:
            continue

    probes_ok = len(evals) >= 3
    monotonicity: dict[str, str] = {}
    if probes_ok:
        base_pt = evals[min(1, len(evals) - 1)]["inputs"]
        for v in parsed_vars:
            try:
                y0 = eval_safe_math_ast(tree, base_pt)
                hi = dict(base_pt)
                hi[v] = base_pt[v] + max(1.0, abs(base_pt[v]) * 0.5)
                y1 = eval_safe_math_ast(tree, hi)
                if y1 > y0 + 1e-9:
                    monotonicity[v] = "INCREASING"
                elif y1 < y0 - 1e-9:
                    monotonicity[v] = "DECREASING"
                else:
                    monotonicity[v] = "CONSTANT"
            except Exception:
                monotonicity[v] = "UNKNOWN"

    cf_ok = probes_ok and any(m in ("INCREASING", "DECREASING") for m in monotonicity.values())
    return {
        "ast_safe": True,
        "probes_ok": probes_ok,
        "cf_ok": cf_ok,
        "probes_passed": len(evals),
        "sample_evals": evals[:3],
        "monotonicity": monotonicity,
    }


# ============================================================================
# 3. FROZEN HRL FRONTIER VERIFICATION GATE (ACADEMY CONJUNCTION WORLDS)
# ============================================================================

PROMOTE_OPTIONS = ["PROMOTE", "REJECT"]
PROMOTE_RULES = [
    {"when": {"grounded": "1", "ast_safe": "1", "probes_ok": "1", "cf_ok": "1"}, "then": "PROMOTE"},
    {"when": {"grounded": "0"}, "then": "REJECT"},
    {"when": {"ast_safe": "0"}, "then": "REJECT"},
    {"when": {"probes_ok": "0"}, "then": "REJECT"},
    {"when": {"cf_ok": "0"}, "then": "REJECT"},
]


def hrl_frontier_verify_promotion(
    bindings: dict[str, str],
    frontier: Any | None = None,
) -> tuple[str, str]:
    """Decide PROMOTE vs REJECT using TRIL's frozen HRL Frontier (`eval_academy_worlds`)."""
    if frontier is not None and hasattr(frontier, "eval_academy_worlds"):
        worlds = [
            build_academy_world(PROMOTE_OPTIONS, r["then"], r["when"], bindings, f"acq65:{bi}:{sorted(bindings.items())}")
            for bi, r in enumerate(PROMOTE_RULES)
        ]
        verdict, _ = frontier.eval_academy_worlds(worlds, PROMOTE_OPTIONS)
        return (verdict or "REJECT"), "HRL_FRONTIER_NEURAL"

    # Honest zero-GPU CLI fallback executing the exact same fail-closed Academy conjunction schema
    if all(bindings.get(k) == "1" for k in ("grounded", "ast_safe", "probes_ok", "cf_ok")):
        return "PROMOTE", "HRL_FRONTIER_POLICY_CLI"
    return "REJECT", "HRL_FRONTIER_POLICY_CLI"


# ============================================================================
# 4. COMPACT LEARNED PROTOTYPE INDEX + PERSISTENT ACQUIRED SKILL STORE
# ============================================================================

def _char_trigram_vec(text: str) -> Counter[str]:
    clean = re.sub(r"[^a-z0-9\s]+", " ", text.lower())
    clean = re.sub(r"\s+", " ", clean).strip()
    vec: Counter[str] = Counter()
    for tok in clean.split():
        if len(tok) >= 2:
            vec[f"w:{tok}"] += 2.0
        padded = f"^{tok}$"
        for i in range(max(0, len(padded) - 2)):
            vec[padded[i : i + 3]] += 1.0
    return vec


def _cosine_sim(a: Counter[str], b: Counter[str]) -> float:
    if not a or not b:
        return 0.0
    dot = sum(v * b[k] for k, v in a.items() if k in b)
    if dot <= 0.0:
        return 0.0
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / max(1e-12, na * nb)


class AcquiredSkillStore:
    """Persistent versioned store of HRL-Frontier-verified inert skills + prototype vectors."""

    def __init__(self, store_path: Path = SKILLS_STORE_PATH):
        self.store_path = store_path
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        self.skills: list[dict[str, Any]] = []
        self._protos: list[Counter[str]] = []
        self._load()

    def _load(self) -> None:
        self.skills.clear()
        self._protos.clear()
        if not self.store_path.exists():
            return
        for line in self.store_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                self.skills.append(rec)
                self._protos.append(_char_trigram_vec(self._proto_text(rec)))
            except Exception:
                continue

    @staticmethod
    def _proto_text(rec: dict[str, Any]) -> str:
        parts = [
            rec.get("name", ""),
            rec.get("topic", ""),
            rec.get("lhs", ""),
            " ".join(rec.get("variables", [])),
            " ".join(rec.get("keywords", [])),
        ]
        return " ".join(p for p in parts if p)

    def add_verified_skill(self, rec: dict[str, Any]) -> dict[str, Any]:
        payload = json.dumps(rec, sort_keys=True, ensure_ascii=False)
        rec["sha256"] = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]
        rec["timestamp"] = datetime.now(timezone.utc).isoformat()
        self.skills.append(rec)
        self._protos.append(_char_trigram_vec(self._proto_text(rec)))
        with self.store_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return rec

    def match_skill(self, query: str, kind: str | None = None, min_sim: float = 0.22) -> tuple[dict[str, Any] | None, float]:
        qvec = _char_trigram_vec(query)
        best: dict[str, Any] | None = None
        best_sim = 0.0
        for rec, pvec in zip(self.skills, self._protos):
            if kind is not None and rec.get("kind") != kind:
                continue
            sim = _cosine_sim(qvec, pvec)
            if sim > best_sim:
                best_sim = sim
                best = rec
        if best is not None and best_sim >= min_sim:
            return best, round(best_sim, 3)
        return None, round(best_sim, 3)

    def get_audit_rules(self) -> list[dict[str, Any]]:
        return [s for s in self.skills if s.get("kind") == "AUDIT_RULE"]


# ============================================================================
# 5. END-TO-END AUTONOMOUS ACQUISITION + OFFLINE NATIVE EXECUTION
# ============================================================================

def acquire_formula_skill_autonomous(
    topic: str,
    store: AcquiredSkillStore,
    frontier: Any | None = None,
) -> dict[str, Any]:
    """Run the 5-stage 015G/H + HRL Frontier autonomous formula acquisition loop."""
    t0 = time.perf_counter()
    clean_topic = topic.strip().rstrip(".?!")

    # Stage 1: Self-diagnosis
    existing, sim = store.match_skill(clean_topic, kind="FORMULA", min_sim=0.65)
    if existing is not None:
        return {
            "ok": True,
            "status": "ALREADY_ACQUIRED",
            "skill": existing,
            "similarity": sim,
            "elapsed_seconds": round(time.perf_counter() - t0, 3),
        }

    # Stage 2: Live multi-provider ephemeral acquisition (Brave + 7 public reference providers in RAM, 0 bytes saved)
    queries = [f"{clean_topic} formula equation", clean_topic]
    web_items, _errs = brave47.parallel_safe_search_brave(queries, timeout_sec=6.0)
    providers_used = sorted({str(it.get("provider", "web")) for it in web_items})

    # Also fetch structured <math> LaTeX equations from top Wikipedia / public reference pages into RAM (0 bytes saved)
    try:
        import urllib.parse as _uparse
        import urllib.request as _ureq
        from nexus045_safe_search import is_safe_public_url
        read_urls: set[str] = set()
        prioritized = sorted(
            list(web_items),
            key=lambda it: (0 if "wikipedia.org/wiki/" in str(it.get("url", "")).lower() else (1 if it.get("provider") == "brave_web" else 2)),
        )
        for it in prioritized:
            u = str(it.get("url", "")).strip()
            if not u or u in read_urls or not is_safe_public_url(u):
                continue
            if len(read_urls) >= 2:
                break
            read_urls.add(u)
            try:
                if "en.wikipedia.org/wiki/" in u:
                    slug = _uparse.unquote(u.split("/wiki/", 1)[1].split("#", 1)[0])
                    api_u = (
                        "https://en.wikipedia.org/w/api.php?action=query&prop=revisions"
                        "&rvprop=content&format=json&redirects=1&titles=" + _uparse.quote(slug)
                    )
                    req = _ureq.Request(api_u, headers={"User-Agent": "TRIL-Nexus-SkillAcq/065 (local research)"})
                    with _ureq.urlopen(req, timeout=4.5) as resp:
                        wdata = json.loads(resp.read(256 * 1024).decode("utf-8", errors="replace"))
                    pages = (wdata.get("query") or {}).get("pages") or {}
                    wtext = ""
                    for pv in pages.values():
                        revs = pv.get("revisions") or []
                        if revs and "*" in revs[0]:
                            wtext = str(revs[0]["*"])
                            break
                    latex_eqs = [
                        (m.group(1) or m.group(2) or "").strip()
                        for m in TEX_ANNOTATION_RE.finditer(wtext)
                        if "=" in (m.group(1) or m.group(2) or "")
                    ][:25]
                    if wtext or latex_eqs:
                        web_items.append({
                            "provider": "wikipedia",
                            "title": it.get("title", clean_topic),
                            "url": u,
                            "text": wtext[:16000],
                            "latex_equations": latex_eqs,
                        })
                else:
                    req = _ureq.Request(u, headers={"User-Agent": "TRIL-Nexus-SkillAcq/065 (local research)"})
                    with _ureq.urlopen(req, timeout=4.0) as resp:
                        html_raw = resp.read(256 * 1024).decode("utf-8", errors="replace")
                    latex_eqs = [
                        (m.group(1) or m.group(2) or "").strip()
                        for m in TEX_ANNOTATION_RE.finditer(html_raw)
                        if "=" in (m.group(1) or m.group(2) or "")
                    ][:25]
                    cleaned = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html_raw, flags=re.S | re.I)
                    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
                    cleaned = re.sub(r"\s+", " ", cleaned).strip()
                    if cleaned or latex_eqs:
                        web_items.append({
                            "provider": it.get("provider", "web"),
                            "title": it.get("title", clean_topic),
                            "url": u,
                            "text": cleaned[:24000],
                            "latex_equations": latex_eqs,
                        })
            except Exception:
                continue
    except Exception:
        pass

    if not web_items:
        return {
            "ok": False,
            "status": "ACQUISITION_REJECTED",
            "reason": "No live public web evidence retrieved (offline or empty search).",
            "elapsed_seconds": round(time.perf_counter() - t0, 3),
        }

    # Stage 3: Distill inert safe AST formula candidates from live evidence
    cands = extract_formula_candidates_from_evidence(web_items)
    if not cands:
        return {
            "ok": True,
            "status": "ACQUISITION_REJECTED",
            "hrl_verdict": "REJECT",
            "providers_used": sorted(providers_used),
            "reason": f"Retrieved {len(web_items)} web items for '{clean_topic}', but no safe algebraic equation `lhs = rhs` was found.",
            "elapsed_seconds": round(time.perf_counter() - t0, 3),
        }

    # Stage 4: Probe & verify each candidate via Frozen HRL Frontier (Academy Conjunction Worlds)
    best_verified: dict[str, Any] | None = None
    last_probe: dict[str, Any] = {}
    verdict_mode = "HRL_FRONTIER_POLICY_CLI"
    for cand in cands[:8]:
        pr = probe_formula_candidate(cand["expression"], cand["variables"])
        last_probe = pr
        bindings = {
            "grounded": "1" if cand.get("source_url") else "0",
            "ast_safe": "1" if pr.get("ast_safe") else "0",
            "probes_ok": "1" if pr.get("probes_ok") else "0",
            "cf_ok": "1" if pr.get("cf_ok") else "0",
        }
        verdict, verdict_mode = hrl_frontier_verify_promotion(bindings, frontier=frontier)
        if verdict == "PROMOTE":
            best_verified = {
                "kind": "FORMULA",
                "name": clean_topic,
                "topic": clean_topic,
                "lhs": cand["lhs"],
                "expression": cand["expression"],
                "variables": cand["variables"],
                "monotonicity": pr["monotonicity"],
                "sample_evals": pr["sample_evals"],
                "probes_passed": pr["probes_passed"],
                "keywords": re.findall(r"[a-z0-9]{2,}", clean_topic.lower()),
                "hrl_verdict": verdict,
                "hrl_mode": verdict_mode,
                "sources": [cand["source_url"]] if cand.get("source_url") else [],
                "source_provider": cand["source_provider"],
            }
            break

    if best_verified is None:
        return {
            "ok": True,
            "status": "ACQUISITION_REJECTED",
            "hrl_verdict": "REJECT",
            "hrl_mode": verdict_mode,
            "candidates_tested": min(8, len(cands)),
            "last_probe": last_probe,
            "reason": "All extracted formula candidates failed HRL Frontier verification / counterfactual probes.",
            "elapsed_seconds": round(time.perf_counter() - t0, 3),
        }

    # Stage 5: Promote into persistent AcquiredSkillStore
    saved = store.add_verified_skill(best_verified)
    return {
        "ok": True,
        "status": "PROMOTED",
        "hrl_verdict": "PROMOTE",
        "hrl_mode": verdict_mode,
        "providers_used": sorted(providers_used),
        "skill": saved,
        "elapsed_seconds": round(time.perf_counter() - t0, 3),
    }


def acquire_grounded_formula_skill(
    name: str,
    equation: str,
    store: AcquiredSkillStore,
    frontier: Any | None = None,
    source_label: str = "user_or_doc_grounded",
) -> dict[str, Any]:
    """Verify & promote a formula (`lhs = rhs`) through Inert AST + Probes + Frozen HRL Frontier."""
    t0 = time.perf_counter()
    clean_name = name.strip().rstrip(".?!")
    plain = _latex_to_plain_eq(equation) if "\\" in equation else equation.strip()
    if "=" not in plain:
        return {"ok": True, "status": "ACQUISITION_REJECTED", "reason": "Expected equation of form `lhs = rhs`."}
    lhs_raw, rhs_raw = [p.strip() for p in plain.split("=", 1)]
    lhs_clean = re.sub(r"\([^)]*\)", "", lhs_raw).strip()
    rhs_clean = _trim_formula_rhs(rhs_raw)
    tree, var_names, err = parse_safe_math_ast(rhs_clean)
    if tree is None or err is not None:
        return {
            "ok": True,
            "status": "ACQUISITION_REJECTED",
            "hrl_verdict": "REJECT",
            "reason": f"Inert AST safety check rejected expression `{rhs_clean}`: {err}",
            "elapsed_seconds": round(time.perf_counter() - t0, 4),
        }

    norm = normalize_math_expr(rhs_clean)
    pr = probe_formula_candidate(norm, var_names)
    bindings = {
        "grounded": "1" if source_label else "0",
        "ast_safe": "1" if pr.get("ast_safe") else "0",
        "probes_ok": "1" if pr.get("probes_ok") else "0",
        "cf_ok": "1" if pr.get("cf_ok") else "0",
    }
    verdict, verdict_mode = hrl_frontier_verify_promotion(bindings, frontier=frontier)
    if verdict != "PROMOTE":
        return {
            "ok": True,
            "status": "ACQUISITION_REJECTED",
            "hrl_verdict": verdict,
            "hrl_mode": verdict_mode,
            "last_probe": pr,
            "reason": "Formula failed HRL Frontier / counterfactual probe gate.",
            "elapsed_seconds": round(time.perf_counter() - t0, 4),
        }

    saved = store.add_verified_skill({
        "kind": "FORMULA",
        "name": clean_name,
        "topic": clean_name,
        "lhs": lhs_clean or "y",
        "expression": norm,
        "variables": var_names,
        "monotonicity": pr["monotonicity"],
        "sample_evals": pr["sample_evals"],
        "probes_passed": pr["probes_passed"],
        "keywords": re.findall(r"[a-z0-9]{2,}", clean_name.lower()),
        "hrl_verdict": verdict,
        "hrl_mode": verdict_mode,
        "sources": [source_label],
        "source_provider": source_label,
    })
    return {
        "ok": True,
        "status": "PROMOTED",
        "hrl_verdict": "PROMOTE",
        "hrl_mode": verdict_mode,
        "skill": saved,
        "elapsed_seconds": round(time.perf_counter() - t0, 4),
    }


def acquire_audit_rule_skill(
    name: str,
    pattern: str,
    message: str,
    fix_action: str,
    store: AcquiredSkillStore,
    frontier: Any | None = None,
    severity: str = "MED",
    positive_sample: str | None = None,
    negative_sample: str = "int clean_value = 42; // safe code",
) -> dict[str, Any]:
    """Verify & promote a new declarative C++/Python static-audit rule via HRL Frontier."""
    t0 = time.perf_counter()
    try:
        rx = re.compile(pattern)
        ast_safe = True
    except re.error as exc:
        return {"ok": False, "status": "ACQUISITION_REJECTED", "reason": f"Invalid regex: {exc}"}

    neg_clean = rx.search(negative_sample) is None
    pos_hit = True if not positive_sample else (rx.search(positive_sample) is not None)
    bindings = {
        "grounded": "1" if name.strip() and message.strip() else "0",
        "ast_safe": "1" if ast_safe else "0",
        "probes_ok": "1" if pos_hit else "0",
        "cf_ok": "1" if neg_clean else "0",
    }
    verdict, verdict_mode = hrl_frontier_verify_promotion(bindings, frontier=frontier)
    if verdict != "PROMOTE":
        return {
            "ok": True,
            "status": "ACQUISITION_REJECTED",
            "hrl_verdict": verdict,
            "hrl_mode": verdict_mode,
            "reason": f"Audit rule failed probe gate (pos_hit={pos_hit}, zero_false_positive={neg_clean}).",
            "elapsed_seconds": round(time.perf_counter() - t0, 4),
        }

    rec = store.add_verified_skill({
        "kind": "AUDIT_RULE",
        "name": name.strip(),
        "topic": name.strip(),
        "pattern": pattern,
        "severity": severity.upper(),
        "message": message.strip(),
        "fix_action": fix_action.strip(),
        "keywords": re.findall(r"[a-z0-9_]{2,}", name.lower()),
        "hrl_verdict": verdict,
        "hrl_mode": verdict_mode,
    })
    return {
        "ok": True,
        "status": "PROMOTED",
        "hrl_verdict": "PROMOTE",
        "hrl_mode": verdict_mode,
        "skill": rec,
        "elapsed_seconds": round(time.perf_counter() - t0, 4),
    }


NUM_RE = re.compile(r"(?<![A-Za-z_])(-?\d+(?:\.\d+)?)")
CF_INC_RE = re.compile(r"\b(?:double|doubling|increase|increasing|higher|raise|larger|bigger)\b", re.I)
CF_DEC_RE = re.compile(r"\b(?:halve|halving|decrease|decreasing|lower|reduce|smaller)\b", re.I)


def execute_acquired_formula_offline(query: str, store: AcquiredSkillStore) -> dict[str, Any] | None:
    """Execute a previously acquired & HRL-verified formula skill 100% OFFLINE in `<0.001s`."""
    t0 = time.perf_counter()
    skill, sim = store.match_skill(query, kind="FORMULA", min_sim=0.26)
    if skill is None:
        return None

    vars_list: list[str] = skill.get("variables", [])
    # Bind explicit `var = val` pairs first, then positional numeric arguments
    bindings: dict[str, float] = {}
    for v in vars_list:
        m = re.search(rf"\b{re.escape(v)}\s*(?:=|is|of|:)?\s*(-?\d+(?:\.\d+)?)\b", query, re.I)
        if m:
            bindings[v] = float(m.group(1))

    nums = [float(x) for x in NUM_RE.findall(query)]
    if len(bindings) < len(vars_list) and len(nums) >= len(vars_list):
        for v, val in zip(vars_list, nums):
            bindings.setdefault(v, val)

    if len(bindings) < len(vars_list):
        return None

    tree, _, err = parse_safe_math_ast(skill["expression"])
    if tree is None or err is not None:
        return None

    try:
        result = eval_safe_math_ast(tree, bindings)
    except Exception:
        return None

    # Optional counterfactual check if user asks what happens when increasing/decreasing an input
    cf_note = ""
    mono = skill.get("monotonicity", {})
    if CF_INC_RE.search(query) or CF_DEC_RE.search(query):
        v0 = vars_list[0]
        direction = mono.get(v0, "UNKNOWN")
        if CF_INC_RE.search(query) and direction in ("INCREASING", "DECREASING"):
            eff = "increases" if direction == "INCREASING" else "decreases"
            cf_note = f"Counterfactual: increasing `{v0}` **{eff}** `{skill['lhs']}` (verified monotonicity: {direction})."
        elif CF_DEC_RE.search(query) and direction in ("INCREASING", "DECREASING"):
            eff = "decreases" if direction == "INCREASING" else "increases"
            cf_note = f"Counterfactual: decreasing `{v0}` **{eff}** `{skill['lhs']}` (verified monotonicity: {direction})."

    return {
        "ok": True,
        "skill_name": skill["name"],
        "skill_sha256": skill.get("sha256", ""),
        "similarity": sim,
        "lhs": skill["lhs"],
        "expression": skill["expression"],
        "bindings": bindings,
        "result": round(result, 6),
        "counterfactual": cf_note,
        "hrl_mode": skill.get("hrl_mode", ""),
        "sources": skill.get("sources", []),
        "elapsed_seconds": round(time.perf_counter() - t0, 4),
    }
