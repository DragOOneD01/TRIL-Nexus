#!/usr/bin/env python3
"""Shared static/owner-run utilities for NEXUS-173-C-R2 validation tooling.

This module does not modify NEXUS-173-B, NEXUS-173-C, NEXUS-173-C-R1, the
frozen baseline or the active repository. It only resolves existing paths,
writes fresh exclusive output artifacts and computes integrity hashes when
invoked later by the owner.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

R2_ROOT = Path(__file__).resolve().parent
STAGING_ROOT = R2_ROOT.parent
DEFAULT_C_ROOT = STAGING_ROOT / "NEXUS-173-C"
DEFAULT_B_ROOT = STAGING_ROOT / "NEXUS-173-B"
DEFAULT_R1_ROOT = STAGING_ROOT / "NEXUS-173-C-R1"
DEFAULT_REPO_ROOT = Path(r"F:\Project Wall-E\components\TRIL-Nexus")
DEFAULT_CHECKPOINTS = DEFAULT_REPO_ROOT / "runs"


def c_root():
    return Path(os.environ.get("NEXUS_173C_ROOT", str(DEFAULT_C_ROOT)))


def b_root():
    return Path(os.environ.get("NEXUS_173B_ROOT", str(DEFAULT_B_ROOT)))


def r1_root():
    return Path(os.environ.get("NEXUS_173C_R1_ROOT", str(DEFAULT_R1_ROOT)))


def repo_root_default():
    return Path(os.environ.get("TRIL_REPO_ROOT", str(DEFAULT_REPO_ROOT)))


def ensure_base_sys_path():
    """Make the preserved NEXUS-173-C modules importable without copying them."""
    root = c_root()
    if not (root / "decision_provenance.py").is_file():
        raise RuntimeError(f"NEXUS-173-C base implementation not found: {root}")
    root_s = str(root)
    if root_s not in sys.path:
        sys.path.insert(0, root_s)
    return root


def utc_stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def create_unique_dir(parent, prefix):
    parent = Path(parent)
    parent.mkdir(parents=True, exist_ok=True)
    name = f"{prefix}-{utc_stamp()}-{uuid.uuid4().hex[:8]}"
    target = parent / name
    target.mkdir(parents=False, exist_ok=False)
    return target


def canonical_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False)


def sha256_obj(value):
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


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


def write_text_exclusive(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text)
        if not text.endswith("\n"):
            stream.write("\n")
    return path


def read_jsonl(path):
    records = []
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line:
            records.append(json.loads(line))
    return records


def first_prior_schema(comparison):
    """Derive the public bootstrap prior schema used by evaluator reference E."""
    controls = comparison.get("controls") or {}
    for cid in ("D", "C", "A", "B", "F"):
        result = controls.get(cid) or {}
        if result.get("execution_status") != "COMPLETED":
            continue
        schemas = result.get("bootstrap_prior_schemas") or []
        if len(schemas) == 1:
            return (schemas[0].get("schema"),
                    result.get("bootstrap_prior_contexts") or ["default"],
                    cid)
    return None, None, None


def public_payload_has_forbidden_keys(value, forbidden=None, path="$"):
    """Static public-fixture guard for validation preparation tests."""
    if forbidden is None:
        forbidden = {
            "gold", "gold_answer", "gold_answer_key", "expected",
            "expected_answer", "expected_event", "expected_outcome",
            "desired_decision", "evaluator", "evaluator_private",
            "answer_key", "sealed_answer", "reference_answer",
            "correct_outcome",
        }
    hits = []
    if isinstance(value, dict):
        for key, item in value.items():
            low = str(key).lower()
            if low in forbidden:
                hits.append(f"{path}.{key}")
            hits.extend(public_payload_has_forbidden_keys(
                item, forbidden, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            hits.extend(public_payload_has_forbidden_keys(
                item, forbidden, f"{path}[{index}]"))
    return hits
