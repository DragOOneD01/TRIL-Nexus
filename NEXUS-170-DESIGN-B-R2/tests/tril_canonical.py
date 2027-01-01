"""TRIL-CJ-1 canonical JSON profile and SHA-256 domain helpers (design/test only).

This module is a test/reference implementation, not a native adapter. It
implements the restricted RFC 8785 JSON Canonicalization Scheme profile
specified in CANONICAL_SERIALIZATION_SPEC.md:
- UTF-8; no BOM; no insignificant whitespace; no trailing newline;
- object keys sorted by UTF-16 code units (RFC 8785 / JCS ordering);
- duplicate keys rejected during parsing; lone surrogates rejected;
- arrays preserve order; no Unicode normalization;
- numbers: finite only; NaN/Infinity rejected; integers restricted to
  |n| <= 2^53-1; -0 normalized to 0; integer-valued floats serialize as
  integers (safe range); finite finite-precision floats use shortest round-trip
  decimal form with RFC 8785-style exponent normalization;
- SHA-256 digest representation is lowercase 64 hex;
- domain digest = SHA-256(ASCII(domain) || 0x00 || canonical UTF-8 bytes);
- raw artifact byte digest = SHA-256(exact file bytes), no canonicalization.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

MAX_SAFE_INTEGER = 9007199254740991  # 2^53 - 1
DOMAINS = (
    'tril-state-v1', 'tril-manifest-v1', 'tril-mutable-state-v1',
    'tril-event-v1', 'tril-request-v1', 'tril-response-v1',
    'tril-evidence-v1',
)


class CanonicalError(ValueError):
    pass


def _reject_duplicates(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise CanonicalError('duplicate_key')
        out[key] = value
    return out


def _reject_constant(value):
    raise CanonicalError('non_finite')


def _parse_int(text):
    value = int(text)
    if abs(value) > MAX_SAFE_INTEGER:
        raise CanonicalError('unsafe_integer')
    return value


def _parse_float(text):
    value = float(text)
    if not math.isfinite(value):
        raise CanonicalError('non_finite')
    return value


def parse_json_strict(value):
    """Parse JSON text rejecting duplicate keys, unsafe ints, non-finite."""
    if isinstance(value, (bytes, bytearray)):
        value = bytes(value).decode('utf-8')
    if not isinstance(value, str):
        raise CanonicalError('not_text')
    if value.startswith('\ufeff'):
        raise CanonicalError('bom_not_allowed')
    try:
        return json.loads(
            value,
            object_pairs_hook=_reject_duplicates,
            parse_constant=_reject_constant,
            parse_int=_parse_int,
            parse_float=_parse_float,
        )
    except CanonicalError:
        raise
    except Exception as exc:
        raise CanonicalError('invalid_json:' + type(exc).__name__) from exc


def _escape_string(value):
    if not isinstance(value, str):
        raise CanonicalError('not_string')
    for ch in value:
        code = ord(ch)
        if 0xD800 <= code <= 0xDFFF:
            raise CanonicalError('lone_surrogate')
    # json.dumps gives RFC 8785-compatible shortest escaping for the values
    # used by this profile when ensure_ascii=False (raw non-ASCII UTF-8).
    return json.dumps(value, ensure_ascii=False)


def _number_text(value):
    if isinstance(value, bool):
        raise CanonicalError('not_number')
    if isinstance(value, int):
        if abs(value) > MAX_SAFE_INTEGER:
            raise CanonicalError('unsafe_integer')
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise CanonicalError('non_finite')
        if value == 0:
            return '0'
        if value.is_integer() and abs(value) <= MAX_SAFE_INTEGER:
            return str(int(value))
        text = repr(value).lower()
        if 'e' in text:
            mantissa, exponent = text.split('e', 1)
            exp = int(exponent)
            if mantissa.endswith('.0'):
                mantissa = mantissa[:-2]
            sign = '+' if exp >= 0 else '-'
            return f'{mantissa}e{sign}{abs(exp)}'
        return text
    raise CanonicalError('not_number')


def _sort_key(key):
    return key.encode('utf-16-be')


def _canonical_value(value, depth=0):
    if depth > 128:
        raise CanonicalError('depth_limit')
    if value is None:
        return 'null'
    if value is True:
        return 'true'
    if value is False:
        return 'false'
    if isinstance(value, str):
        return _escape_string(value)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return _number_text(value)
    if isinstance(value, list):
        return '[' + ','.join(_canonical_value(item, depth + 1) for item in value) + ']'
    if isinstance(value, dict):
        for key in value:
            if not isinstance(key, str):
                raise CanonicalError('non_string_key')
        parts = []
        for key in sorted(value, key=_sort_key):
            parts.append(_escape_string(key) + ':' + _canonical_value(value[key], depth + 1))
        return '{' + ','.join(parts) + '}'
    raise CanonicalError('unsupported_type')


def canonicalize(value):
    """Return canonical text for an already-parsed JSON value."""
    return _canonical_value(value)


def canonical_bytes(value):
    return canonicalize(value).encode('utf-8')


def raw_bytes_digest(data):
    if isinstance(data, str):
        data = data.encode('utf-8')
    return hashlib.sha256(bytes(data)).hexdigest()


def raw_file_digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def domain_digest(domain, value):
    if domain not in DOMAINS:
        raise CanonicalError('unknown_domain')
    if not isinstance(domain, str) or not domain.isascii():
        raise CanonicalError('invalid_domain')
    body = canonical_bytes(value)
    return hashlib.sha256(domain.encode('ascii') + b'\x00' + body).hexdigest()


def canonical_json_text_digest(text):
    value = parse_json_strict(text)
    return raw_bytes_digest(canonical_bytes(value))


def normalize_manifest_path(path):
    """Validate/normalize a manifest relative path (POSIX, no traversal)."""
    if not isinstance(path, str) or not path:
        raise CanonicalError('invalid_path')
    if '\\' in path or path.startswith('/') or (len(path) > 1 and path[1] == ':'):
        raise CanonicalError('invalid_path')
    parts = path.split('/')
    if any(part in ('', '.', '..') for part in parts):
        raise CanonicalError('invalid_path')
    if any(ord(ch) < 0x20 for ch in path):
        raise CanonicalError('invalid_path')
    return '/'.join(parts)


def normalize_manifest_paths(paths):
    return sorted(normalize_manifest_path(path) for path in paths)
