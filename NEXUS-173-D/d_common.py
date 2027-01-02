#!/usr/bin/env python3
"""Shared path, integrity and exclusive-output helpers for NEXUS-173-D."""

from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

D_ROOT = Path(__file__).resolve().parent
DEFAULT_C_ROOT = D_ROOT.parent / "NEXUS-173-C"
DEFAULT_B_ROOT = D_ROOT.parent / "NEXUS-173-B"
DEFAULT_R2_ROOT = D_ROOT.parent / "NEXUS-173-C-R2"
DEFAULT_REPO_ROOT = Path(r"F:\Project Wall-E\components\TRIL-Nexus")


def c_root():
    return Path(os.environ.get("NEXUS_173C_ROOT", str(DEFAULT_C_ROOT)))


def b_root():
    return Path(os.environ.get("NEXUS_173B_ROOT", str(DEFAULT_B_ROOT)))


def r2_root():
    return Path(os.environ.get("NEXUS_173C_R2_ROOT", str(DEFAULT_R2_ROOT)))


def repo_root_default():
    return Path(os.environ.get("TRIL_REPO_ROOT", str(DEFAULT_REPO_ROOT)))


def ensure_c_path():
    root = c_root()
    if not (root / "decision_provenance.py").is_file():
        raise RuntimeError(f"NEXUS-173-C base implementation not found: {root}")
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    return root


def utc_stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def sha256_obj(value):
    text = json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json_exclusive(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True,
                  allow_nan=False, sort_keys=True)
        stream.write("\n")
    return path


def read_jsonl(path):
    rows = []
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line:
            rows.append(json.loads(line))
    return rows
