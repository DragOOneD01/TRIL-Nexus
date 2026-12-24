"""NEXUS-042: Genuine Neural Code Recognition & Analysis (DeBERTa-v3-small + 1-Bit GrowingLinear).

Trains on REAL code harvested directly from the local Python standard library + diverse idiomatic
PowerShell, JavaScript, C++, SQL, JSON, and tricky English non-code prose (strictly disjoint
train / dev / unseen exam splits, zero leakage, zero foreign LLMs).

Predicts simultaneously:
  1. Language (7 classes): NOT_CODE, PYTHON, POWERSHELL, JAVASCRIPT, CPP, SQL, JSON
  2. Construct kind (7 classes): NON_CODE, LOOP, FUNCTION, CONDITIONAL, CLASS_STRUCT, IMPORT_INCLUDE, EXPRESSION_STMT
Consolidates both LittleBit-2 `GrowingLinear` heads to 1-bit uint8 after training.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path
import random
import re
import sys
import time
from typing import Any

import torch
from torch import nn
from torch.nn import functional as F
from transformers import AutoModel, AutoTokenizer

from nexus.checkpoint import file_hash, load as ckpt_load, save as ckpt_save, write_json
from nexus.growth.model import GrowingLinear
from nexus.learning import device_for, setup
import nexus028r14_model as r14_model

ROOT = Path(__file__).resolve().parent

LANGS = ("NOT_CODE", "PYTHON", "POWERSHELL", "JAVASCRIPT", "CPP", "SQL", "JSON")
KINDS = ("NON_CODE", "LOOP", "FUNCTION", "CONDITIONAL", "CLASS_STRUCT", "IMPORT_INCLUDE", "EXPRESSION_STMT")
LANG_TO_ID = {k: i for i, k in enumerate(LANGS)}
KIND_TO_ID = {k: i for i, k in enumerate(KINDS)}


def _harvest_real_python_stdlib(rng: random.Random, max_per_kind: int = 55) -> list[tuple[str, int, int]]:
    """Harvest real Python lines/headers directly from the local Python standard library."""
    lib_dir = Path(sys.base_prefix) / "Lib"
    buckets: dict[str, list[str]] = defaultdict(list)
    seen: set[str] = set()

    py_files = sorted(p for p in lib_dir.glob("*.py") if p.stat().st_size < 120_000)
    rng.shuffle(py_files)

    for p in py_files[:60]:
        try:
            lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue
        for raw in lines:
            s = raw.strip()
            if not (8 <= len(s) <= 110) or s.startswith("#") or s.startswith(('"""', "'''")):
                continue
            if s in seen:
                continue
            kind = None
            if re.match(r"^(?:for\s+.+\s+in\s+.+:|while\s+.+:)$", s):
                kind = "LOOP"
            elif re.match(r"^(?:async\s+)?def\s+[A-Za-z_]\w*\s*\(.*\)\s*(?:->\s*[^:]+)?:$", s):
                kind = "FUNCTION"
            elif re.match(r"^(?:if|elif)\s+.+:$", s):
                kind = "CONDITIONAL"
            elif re.match(r"^class\s+[A-Za-z_]\w*.*:$", s):
                kind = "CLASS_STRUCT"
            elif re.match(r"^(?:import\s+[A-Za-z_]|from\s+[A-Za-z_\.]+\s+import\s+)", s):
                kind = "IMPORT_INCLUDE"
            elif re.match(r"^[A-Za-z_]\w*\s*=\s*.+$", s) and not s.endswith(":"):
                kind = "EXPRESSION_STMT"
            if kind and len(buckets[kind]) < max_per_kind:
                seen.add(s)
                buckets[kind].append(s)

    out: list[tuple[str, int, int]] = []
    for k, items in buckets.items():
        for s in items:
            out.append((s, LANG_TO_ID["PYTHON"], KIND_TO_ID[k]))
    return out


def _generate_multi_language_corpus(rng: random.Random) -> list[tuple[str, int, int]]:
    """Generate diverse idiomatic snippets for PowerShell, JS, C++, SQL, JSON, and tricky English prose."""
    vars_ = ["x", "item", "val", "num", "row", "entry", "node", "elem", "user", "score", "idx", "count"]
    colls = ["items", "nums", "data", "list", "arr", "records", "users", "values", "lines", "files"]
    funcs = ["process", "compute", "filterData", "getTotal", "parseInput", "validate", "transform", "findMax", "buildMap"]
    types_ = ["int", "double", "std::string", "bool", "long", "float", "size_t"]

    rows: list[tuple[str, int, int]] = []

    def add(text: str, lang: str, kind: str) -> None:
        rows.append((text, LANG_TO_ID[lang], KIND_TO_ID[kind]))

    # 1. PowerShell
    for _ in range(32):
        v, c, f = rng.choice(vars_), rng.choice(colls), rng.choice(funcs)
        add(f"foreach (${v} in ${c}) {{ Write-Output ${v} }}", "POWERSHELL", "LOOP")
        add(f"for ($i = 0; $i -lt ${c}.Count; $i++) {{ ${c}[$i] }}", "POWERSHELL", "LOOP")
        add(f"function {f}([int[]]${c}) {{ return ${c} | Sort-Object }}", "POWERSHELL", "FUNCTION")
        add(f"if (${v} -gt 0 -and ${v} -ne 10) {{ Write-Host ${v} }}", "POWERSHELL", "CONDITIONAL")
        add(f"class {f}Config {{ [string]$Name; [int]$Limit }}", "POWERSHELL", "CLASS_STRUCT")
        add(f"Import-Module {f}Tools -Force", "POWERSHELL", "IMPORT_INCLUDE")
        add(f"${v} = Get-ChildItem -Path . | Where-Object {{ $_.Length -gt 0 }}", "POWERSHELL", "EXPRESSION_STMT")

    # 2. JavaScript
    for _ in range(32):
        v, c, f = rng.choice(vars_), rng.choice(colls), rng.choice(funcs)
        add(f"for (const {v} of {c}) {{ console.log({v}); }}", "JAVASCRIPT", "LOOP")
        add(f"for (let i = 0; i < {c}.length; i++) {{ sum += {c}[i]; }}", "JAVASCRIPT", "LOOP")
        add(f"function {f}({c}) {{ return {c}.filter(x => x > 0); }}", "JAVASCRIPT", "FUNCTION")
        add(f"const {f} = ({v}) => {v} * 2;", "JAVASCRIPT", "FUNCTION")
        add(f"if ({v} !== null && {v} > 0) {{ return true; }}", "JAVASCRIPT", "CONDITIONAL")
        add(f"class {f}Service {{ constructor(cfg) {{ this.cfg = cfg; }} }}", "JAVASCRIPT", "CLASS_STRUCT")
        add(f"import {{ {f} }} from './{c}.js';", "JAVASCRIPT", "IMPORT_INCLUDE")
        add(f"const {v} = {c}.map(e => e * e).reduce((a, b) => a + b, 0);", "JAVASCRIPT", "EXPRESSION_STMT")

    # 3. C++
    for _ in range(32):
        v, c, f, t = rng.choice(vars_), rng.choice(colls), rng.choice(funcs), rng.choice(types_)
        add(f"for (const auto& {v} : {c}) {{ std::cout << {v} << '\\n'; }}", "CPP", "LOOP")
        add(f"for (size_t i = 0; i < {c}.size(); ++i) {{ total += {c}[i]; }}", "CPP", "LOOP")
        add(f"{t} {f}(const std::vector<int>& {c}) {{ return {c}.size(); }}", "CPP", "FUNCTION")
        add(f"if ({v} > 0 && {v} != nullptr) {{ return 1; }}", "CPP", "CONDITIONAL")
        add(f"struct {f}Node {{ {t} {v}; int next; }};", "CPP", "CLASS_STRUCT")
        add(f"#include <{rng.choice(['vector', 'iostream', 'algorithm', 'string', 'map', 'cmath'])}>", "CPP", "IMPORT_INCLUDE")
        add(f"std::vector<{t}> {c} = {{1, 2, 3, 4}};", "CPP", "EXPRESSION_STMT")

    # 4. SQL
    tables = ["users", "orders", "products", "logs", "metrics", "accounts", "sessions"]
    cols = ["id", "name", "price", "created_at", "status", "score", "email"]
    for _ in range(36):
        tb, cl1, cl2 = rng.choice(tables), rng.choice(cols), rng.choice(cols)
        add(f"SELECT {cl1}, {cl2} FROM {tb} WHERE {cl1} > 10 ORDER BY {cl2} DESC;", "SQL", "EXPRESSION_STMT")
        add(f"INSERT INTO {tb} ({cl1}, {cl2}) VALUES (1, 'active');", "SQL", "EXPRESSION_STMT")
        add(f"UPDATE {tb} SET {cl2} = 'done' WHERE {cl1} = 5;", "SQL", "EXPRESSION_STMT")
        add(f"CREATE TABLE {tb} ({cl1} INT PRIMARY KEY, {cl2} VARCHAR(64));", "SQL", "CLASS_STRUCT")

    # 5. JSON
    for _ in range(60):
        k1, k2 = rng.choice(cols), rng.choice(vars_)
        add(f'{{"{k1}": {rng.randint(1, 99)}, "{k2}": "{rng.choice(tables)}", "active": true}}', "JSON", "EXPRESSION_STMT")
        add(f'[{{"id": {rng.randint(1, 50)}, "values": [1, 2, 3]}}]', "JSON", "EXPRESSION_STMT")

    # 6. NOT_CODE (normal English prose, including tricky sentences using words like 'for', 'in', 'if', 'class', 'select')
    prose = [
        "The weather is cold today in the mountains.",
        "Please select a seat near the window for the flight.",
        "If it rains tomorrow, we will stay inside the house.",
        "For each person in the room, bring a glass of water.",
        "The class starts at nine in the morning on Monday.",
        "Can you tell me how far the station is from here?",
        "Water boils at one hundred degrees Celsius at sea level.",
        "I went to the market and bought apples, bread, and milk.",
        "While walking in the park, she saw two friendly dogs.",
        "Return the book to the library before Friday afternoon.",
        "My brother works as an engineer in a large city.",
        "Do you think penguins can survive in warm climates?",
        "This function of the heart is to pump blood through the body.",
        "Import taxes increased on electronics last autumn.",
        "A train leaves the station at noon heading north.",
        "The red car is faster than the blue truck on the highway.",
        "Let us meet for dinner after the conference ends.",
        "The value of patience cannot be measured in money.",
        "Include everyone in the discussion before making a decision.",
        "In general, exercise improves health and reduces stress.",
    ]
    for s in prose:
        add(s, "NOT_CODE", "NON_CODE")
        # Add natural variations
        add("Actually, " + s[0].lower() + s[1:], "NOT_CODE", "NON_CODE")
        add(s.rstrip(".?") + " right now.", "NOT_CODE", "NON_CODE")
        add("I think that " + s[0].lower() + s[1:], "NOT_CODE", "NON_CODE")

    # Deduplicate by exact text
    dedup: dict[str, tuple[str, int, int]] = {}
    for item in rows:
        dedup[item[0]] = item
    return list(dedup.values())


def build_code_datasets(seed: int = 4201) -> tuple[list[tuple[str, int, int]], list[tuple[str, int, int]], list[tuple[str, int, int]]]:
    rng = random.Random(seed)
    all_rows = _harvest_real_python_stdlib(rng, max_per_kind=55) + _generate_multi_language_corpus(rng)
    rng.shuffle(all_rows)

    # Completely unseen independent exam (including the owner's exact 'for each in n:'!)
    unseen_exam: list[tuple[str, int, int]] = [
        ("for each in n:", LANG_TO_ID["PYTHON"], KIND_TO_ID["LOOP"]),
        ("for item in collection:", LANG_TO_ID["PYTHON"], KIND_TO_ID["LOOP"]),
        ("def compute_area(radius):", LANG_TO_ID["PYTHON"], KIND_TO_ID["FUNCTION"]),
        ("if score >= 90:", LANG_TO_ID["PYTHON"], KIND_TO_ID["CONDITIONAL"]),
        ("import math", LANG_TO_ID["PYTHON"], KIND_TO_ID["IMPORT_INCLUDE"]),
        ("class Vehicle:", LANG_TO_ID["PYTHON"], KIND_TO_ID["CLASS_STRUCT"]),
        ("foreach ($k in $keys) { Write-Host $k }", "POWERSHELL", "LOOP"),
        ("function Get-Status($id) { return $id }", "POWERSHELL", "FUNCTION"),
        ("if ($count -eq 0) { return $false }", "POWERSHELL", "CONDITIONAL"),
        ("for (const k of mapKeys) { console.log(k); }", "JAVASCRIPT", "LOOP"),
        ("const add = (a, b) => a + b;", "JAVASCRIPT", "FUNCTION"),
        ("import React from 'react';", "JAVASCRIPT", "IMPORT_INCLUDE"),
        ("for (int i = 0; i < n; ++i) { sum += a[i]; }", "CPP", "LOOP"),
        ("#include <unordered_map>", "CPP", "IMPORT_INCLUDE"),
        ("struct Point { double x; double y; };", "CPP", "CLASS_STRUCT"),
        ("SELECT name FROM customers WHERE active = 1;", "SQL", "EXPRESSION_STMT"),
        ('{"status": "ok", "count": 42}', "JSON", "EXPRESSION_STMT"),
        ("I am going to the store for some fresh fruit.", "NOT_CODE", "NON_CODE"),
        ("If you finish early, please call me in the evening.", "NOT_CODE", "NON_CODE"),
        ("For every student in the class, read chapter two.", "NOT_CODE", "NON_CODE"),
    ]
    exam_clean = [
        (t, l if isinstance(l, int) else LANG_TO_ID[l], k if isinstance(k, int) else KIND_TO_ID[k])
        for t, l, k in unseen_exam
    ]
    exam_texts = {t.strip().lower() for t, _, _ in exam_clean}
    filtered = [r for r in all_rows if r[0].strip().lower() not in exam_texts]

    split_pt = int(len(filtered) * 0.85)
    return filtered[:split_pt], filtered[split_pt:], exam_clean


class CodeAnalyzer042(nn.Module):
    """DeBERTa-v3-small + TWO LittleBit-2 GrowingLinear heads (Language + Construct Kind)."""

    def __init__(self, frozen_heads: int = 0, active_heads: bool = True):
        super().__init__()
        self.encoder = AutoModel.from_pretrained(r14_model.DEBERTA_ID)
        hidden = self.encoder.config.hidden_size
        self.dropout = nn.Dropout(0.15)
        self.lang_head = GrowingLinear(hidden, len(LANGS), rank=64, frozen=frozen_heads, active=active_heads)
        self.kind_head = GrowingLinear(hidden, len(KINDS), rank=64, frozen=frozen_heads, active=active_heads)

    def freeze_bottom(self, unfreeze_top: int = 2) -> None:
        for p in self.encoder.parameters():
            p.requires_grad_(False)
        for layer in self.encoder.encoder.layer[-unfreeze_top:]:
            for p in layer.parameters():
                p.requires_grad_(True)

    def consolidate_heads(self) -> None:
        self.lang_head.consolidate()
        self.kind_head.consolidate()

    def forward(self, input_ids: torch.Tensor, attention_mask: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        out = self.encoder(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state
        mask = attention_mask.unsqueeze(-1).float()
        pooled = self.dropout((out * mask).sum(dim=1) / mask.sum(dim=1).clamp_min(1.0))
        return self.lang_head(pooled), self.kind_head(pooled)


@torch.no_grad()
def eval_code_analyzer(model: CodeAnalyzer042, tok, rows: list[tuple[str, int, int]], device: torch.device, bs: int = 32) -> dict[str, Any]:
    model.eval()
    lang_ok = kind_ok = both_ok = 0
    errors = []
    for i in range(0, len(rows), bs):
        chunk = rows[i : i + bs]
        texts = [t for t, _, _ in chunk]
        enc = tok(texts, padding=True, truncation=True, max_length=96, return_tensors="pt").to(device)
        l_logits, k_logits = model(enc["input_ids"], enc["attention_mask"])
        lp = l_logits.argmax(-1).cpu().tolist()
        kp = k_logits.argmax(-1).cpu().tolist()
        for (t, yl, yk), pl, pk in zip(chunk, lp, kp):
            lo = int(pl == yl)
            ko = int(pk == yk)
            lang_ok += lo
            kind_ok += ko
            both_ok += int(lo and ko)
            if not (lo and ko):
                errors.append({"text": t[:80], "exp": (LANGS[yl], KINDS[yk]), "got": (LANGS[pl], KINDS[pk])})
    n = max(1, len(rows))
    return {
        "total": len(rows),
        "lang_correct": lang_ok,
        "lang_acc": lang_ok / n,
        "kind_correct": kind_ok,
        "kind_acc": kind_ok / n,
        "both_acc": both_ok / n,
        "errors": errors[:12],
    }


def save_code_analyzer(model: CodeAnalyzer042, path: Path, meta: dict[str, Any]) -> None:
    ckpt_save(
        path,
        {
            "schema": "nexus042_code_analyzer_v1",
            "langs": list(LANGS),
            "kinds": list(KINDS),
            "frozen_heads": len(model.lang_head.frozen),
            "active_heads": model.lang_head.plastic is not None,
            "model": {k: v.detach().cpu().clone() for k, v in model.state_dict().items()},
            "meta": meta,
        },
    )


def load_code_analyzer(path: Path, device: torch.device) -> tuple[CodeAnalyzer042, Any]:
    ck = ckpt_load(path)
    model = CodeAnalyzer042(frozen_heads=int(ck["frozen_heads"]), active_heads=bool(ck["active_heads"]))
    model.load_state_dict(ck["model"], strict=True)
    tok = AutoTokenizer.from_pretrained(r14_model.DEBERTA_ID, use_fast=True)
    return model.to(device).eval(), tok


def train_code_analyzer(device_str: str = "cuda", epochs: int = 10, seed: int = 4201, out_root: Path = ROOT / "runs" / "NEXUS-042-CODE-ANALYZER") -> Path:
    device = device_for(device_str)
    setup(seed, device)
    t0 = time.perf_counter()
    out_dir = out_root / str(time.time_ns())
    out_dir.mkdir(parents=True, exist_ok=True)

    train_rows, dev_rows, exam_rows = build_code_datasets(seed)
    tok = AutoTokenizer.from_pretrained(r14_model.DEBERTA_ID, use_fast=True)
    model = CodeAnalyzer042().to(device)
    model.freeze_bottom(unfreeze_top=2)

    trainable = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(
        [
            {"params": [p for p in model.encoder.parameters() if p.requires_grad], "lr": 6e-5},
            {"params": [p for p in model.lang_head.parameters() if p.requires_grad], "lr": 1.5e-3},
            {"params": [p for p in model.kind_head.parameters() if p.requires_grad], "lr": 1.5e-3},
        ],
        weight_decay=0.01,
    )

    print(f"NEXUS-042 Code Analyzer Training | train={len(train_rows)} dev={len(dev_rows)} exam={len(exam_rows)} | device={device}", flush=True)
    rng = random.Random(seed)
    best_score = (-1.0, -1.0)
    best_state = None
    mastery_streak = 0
    history = []

    for ep in range(1, epochs + 1):
        model.train()
        rng.shuffle(train_rows)
        loss_sum = 0.0
        steps = 0
        for i in range(0, len(train_rows), 32):
            chunk = train_rows[i : i + 32]
            texts = [t for t, _, _ in chunk]
            yl = torch.tensor([l for _, l, _ in chunk], device=device, dtype=torch.long)
            yk = torch.tensor([k for _, _, k in chunk], device=device, dtype=torch.long)
            enc = tok(texts, padding=True, truncation=True, max_length=96, return_tensors="pt").to(device)
            opt.zero_grad(set_to_none=True)
            ll, kl = model(enc["input_ids"], enc["attention_mask"])
            loss = F.cross_entropy(ll, yl) + 0.7 * F.cross_entropy(kl, yk)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(trainable, 1.0)
            opt.step()
            loss_sum += float(loss.item())
            steps += 1

        dev_res = eval_code_analyzer(model, tok, dev_rows, device)
        rec = {
            "epoch": ep,
            "loss": round(loss_sum / max(1, steps), 4),
            "dev_lang_acc": round(dev_res["lang_acc"], 4),
            "dev_kind_acc": round(dev_res["kind_acc"], 4),
        }
        history.append(rec)
        print(
            f"  epoch {ep:2d}/{epochs} | loss={rec['loss']:.4f} "
            f"| dev_lang={dev_res['lang_correct']}/{dev_res['total']} ({rec['dev_lang_acc']:.3f}) "
            f"| dev_kind={dev_res['kind_correct']}/{dev_res['total']} ({rec['dev_kind_acc']:.3f})",
            flush=True,
        )
        sc = (dev_res["lang_acc"], dev_res["kind_acc"])
        if sc >= best_score:
            best_score = sc
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        if dev_res["lang_acc"] >= 0.985 and dev_res["kind_acc"] >= 0.96:
            mastery_streak += 1
        else:
            mastery_streak = 0
        if mastery_streak >= 2:
            print(f"  MASTERY EARLY-STOP at epoch {ep}!", flush=True)
            break

    model.load_state_dict(best_state, strict=True)
    # Consolidate both LittleBit-2 GrowingLinear heads to 1-bit uint8!
    model.consolidate_heads()
    model.eval()

    exam_res = eval_code_analyzer(model, tok, exam_rows, device)
    ckpt_path = out_dir / "code_analyzer.pt"
    save_code_analyzer(model, ckpt_path, {"best_dev": best_score, "exam": exam_res})

    summary = {
        "version": "NEXUS-042-CODE-ANALYZER",
        "status": "PASS" if exam_res["lang_acc"] >= 0.90 else "PARTIAL_OR_FAIL",
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "train_size": len(train_rows),
        "dev_size": len(dev_rows),
        "unseen_exam": exam_res,
        "history": history,
        "checkpoint": {"path": str(ckpt_path), "sha256": file_hash(ckpt_path)},
    }
    write_json(out_dir / "summary.json", summary)
    print(
        f"\nNEXUS-042 Unseen Exam: lang={exam_res['lang_correct']}/{exam_res['total']} ({exam_res['lang_acc']:.4f}), "
        f"kind={exam_res['kind_correct']}/{exam_res['total']} ({exam_res['kind_acc']:.4f}) | errors={exam_res['errors']}",
        flush=True,
    )
    print(f"Code Analyzer saved: {ckpt_path}", flush=True)
    return ckpt_path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--epochs", type=int, default=10)
    ap.add_argument("--seed", type=int, default=4201)
    args = ap.parse_args()
    train_code_analyzer(device_str=args.device, epochs=args.epochs, seed=args.seed)


if __name__ == "__main__":
    main()
