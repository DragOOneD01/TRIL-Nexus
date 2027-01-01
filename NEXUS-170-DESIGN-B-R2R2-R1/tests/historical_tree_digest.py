"""Deterministic historical tree-digest and Git provenance helpers (design/test only).

Implements the algorithms specified in HISTORICAL_TREE_DIGEST_SPEC.md:
- tril-tree-digest-checkout-v1: historical aggregate digest over local checkout
  bytes (SHA-256 per file) for all included regular files, sorted by Unicode
  casefold of relative POSIX path with exact UTF-8 bytes as tie-break.
- tril-tree-digest-git-blob-v1: separate versioned source-provenance aggregate
  over exact Git blob content bytes (for Git LFS files this is the pointer).
- tril-git-object-id-v1: separate deterministic ordering over Git object IDs.

No native learner is imported/executed. No historical file is modified.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

CHECKOUT_ALGORITHM_ID = 'tril-tree-digest-checkout-v1'
GIT_BLOB_ALGORITHM_ID = 'tril-tree-digest-git-blob-v1'
GIT_OBJECT_ID_ALGORITHM_ID = 'tril-git-object-id-v1'


class TreeDigestError(ValueError):
    pass


def validate_relative_path(raw):
    if not isinstance(raw, str) or not raw:
        raise TreeDigestError('invalid_path')
    if raw.startswith('/') or raw.endswith('/') or '\\' in raw:
        raise TreeDigestError('invalid_path')
    if len(raw) > 1 and raw[1] == ':':
        raise TreeDigestError('invalid_path')
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in raw):
        raise TreeDigestError('invalid_path')
    try:
        raw.encode('utf-8')
    except UnicodeEncodeError as exc:
        raise TreeDigestError('invalid_utf8_path') from exc
    parts = raw.split('/')
    if any(part in ('', '.', '..') for part in parts):
        raise TreeDigestError('invalid_path')
    return raw


def is_excluded_path(relative_posix_path):
    """Historical exclusion: any file inside a directory named runs.

    Matches the existing R2/R2R1 implementation exactly:
    rel.startswith('runs/') or '/runs/' in rel.
    """
    return (relative_posix_path.startswith('runs/')
            or '/runs/' in relative_posix_path)


def _normalize_entries(entries):
    """Return list of (path, bytes) with validation; reject duplicates/symlinks."""
    seen = set()
    out = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise TreeDigestError('invalid_entry')
        path = validate_relative_path(entry.get('path'))
        if path in seen:
            raise TreeDigestError('duplicate_path')
        seen.add(path)
        if entry.get('is_symlink'):
            raise TreeDigestError('symlink_not_allowed')
        data = entry.get('data', b'')
        if isinstance(data, str):
            raw = data.encode('utf-8')
        elif isinstance(data, (bytes, bytearray)):
            raw = bytes(data)
        else:
            raise TreeDigestError('invalid_file_bytes')
        if not is_excluded_path(path):
            out.append((path, raw))
    # Historical ordering: ascending Unicode casefold of the full relative
    # POSIX path, with exact UTF-8 bytes as deterministic tie-break. This
    # reproduces the historical WindowsPath sorted order that produced the
    # recorded R1R1/R2/R2R1 digests; plain byte order would put uppercase
    # names before lowercase names and would NOT reproduce the historical
    # digest (e.g. FIELD_RECONCILIATION_MATRIX.md vs
    # field_reconciliation_matrix.json).
    out.sort(key=lambda item: (item[0].casefold(), item[0].encode('utf-8')))
    return out


def _compute_digest(items, algorithm_id):
    records = []
    preimage_parts = []
    per_file = []
    for path, raw in items:
        digest = hashlib.sha256(raw).hexdigest()
        record = path.encode('utf-8') + b'\n' + digest.encode('ascii') + b'\n'
        records.append(record)
        preimage_parts.append(record)
        per_file.append({'path': path, 'sha256': digest, 'bytes': len(raw)})
    preimage = b''.join(preimage_parts)
    return {
        'algorithm': algorithm_id,
        'file_count': len(items),
        'per_file': per_file,
        'ordered_records_utf8': [record.decode('utf-8') for record in records],
        'preimage_hex': preimage.hex(),
        'preimage_sha256': hashlib.sha256(preimage).hexdigest(),
    }


def compute_checkout_digest_from_entries(entries):
    return _compute_digest(_normalize_entries(entries), CHECKOUT_ALGORITHM_ID)


def compute_git_blob_digest_from_entries(entries):
    return _compute_digest(_normalize_entries(entries), GIT_BLOB_ALGORITHM_ID)


def compute_git_object_id_digest(object_id_entries):
    """Deterministic aggregate over (path, 40-hex Git object id) pairs."""
    seen = set()
    normalized = []
    for entry in object_id_entries:
        path = validate_relative_path(entry.get('path'))
        if path in seen:
            raise TreeDigestError('duplicate_path')
        seen.add(path)
        oid = entry.get('git_object_id')
        if (not isinstance(oid, str) or len(oid) != 40
                or any(ch not in '0123456789abcdef' for ch in oid)):
            raise TreeDigestError('invalid_git_object_id')
        if is_excluded_path(path):
            continue
        normalized.append((path, oid))
    normalized.sort(key=lambda item: (item[0].casefold(), item[0].encode('utf-8')))
    preimage = b''.join(
        path.encode('utf-8') + b'\n' + oid.encode('ascii') + b'\n'
        for path, oid in normalized)
    return {
        'algorithm': GIT_OBJECT_ID_ALGORITHM_ID,
        'file_count': len(normalized),
        'ordered_records_utf8': [
            path + '\n' + oid + '\n' for path, oid in normalized],
        'preimage_hex': preimage.hex(),
        'preimage_sha256': hashlib.sha256(preimage).hexdigest(),
    }


def collect_checkout_entries(root):
    """Collect regular files under root for the historical checkout digest.

    Rejects any symlink anywhere under root; excludes paths under runs/
    directories; does not read or normalize text/line endings.
    """
    root = Path(root).resolve()
    if not root.is_dir():
        raise TreeDigestError('root_missing')
    entries = []
    for dirpath, dirnames, filenames in os.walk(root, topdown=True,
                                                followlinks=False):
        current = Path(dirpath)
        for name in list(dirnames) + list(filenames):
            candidate = current / name
            if candidate.is_symlink():
                rel = candidate.relative_to(root).as_posix()
                raise TreeDigestError('symlink_not_allowed:' + rel)
        for name in filenames:
            candidate = current / name
            rel = candidate.relative_to(root).as_posix()
            if is_excluded_path(rel):
                continue
            validate_relative_path(rel)
            entries.append({
                'path': rel,
                'data': candidate.read_bytes(),
                'is_symlink': False,
            })
    return entries


def compute_checkout_tree_digest(root):
    entries = collect_checkout_entries(root)
    result = compute_checkout_digest_from_entries(entries)
    # Keep entry list separately for provenance checks; strip raw data.
    result['entry_count_collected'] = len(entries)
    return result
