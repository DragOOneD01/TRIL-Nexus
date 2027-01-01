"""TRIL-CJ-1 canonical JSON profile and SHA-256 domain helpers (design/test only).

This module is a test/reference implementation, not a native adapter. It
implements the restricted RFC 8785 JSON Canonicalization Scheme profile
specified in CANONICAL_SERIALIZATION_SPEC.md:
- UTF-8; no BOM; no insignificant whitespace; no trailing newline;
- object keys sorted by UTF-16 code units (RFC 8785 / JCS ordering);
- duplicate keys rejected during parsing; lone surrogates rejected;
- arrays preserve order; no Unicode normalization;
- numbers: finite only; NaN/Infinity rejected; integer literals are
  restricted to |n| <= 2^53-1; -0 normalized to 0; admitted finite binary64
  values use ECMAScript/JCS shortest round-trip number text (including the
  decimal/exponent thresholds: 0.000001 decimal, 1e-7 exponent, 1e21 exponent,
  etc.) with lowercase e, explicit exponent sign and no leading exponent zeros;
  **R2R2 numeric-domain closure:** a finite binary64 value whose canonical
  serialization is a bare decimal integer token outside |n| <= 2^53-1 (for
  example 1e20 -> 100000000000000000000 or 9007199254740992.0) is NOT admitted
  and is rejected with unsafe_integer; canonical output is always re-admissible
  under this same parser/profile;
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
    'tril-state-v1', 'tril-admin-state-v1', 'tril-manifest-v1',
    'tril-mutable-state-v1', 'tril-snapshot-manifest-v1', 'tril-event-v1',
    'tril-request-v1', 'tril-response-v1', 'tril-evidence-v1',
    'tril-continuation-v1',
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


def _validate_unicode_value(value):
    if isinstance(value, str):
        for ch in value:
            code = ord(ch)
            if 0xD800 <= code <= 0xDFFF:
                raise CanonicalError('lone_surrogate')
        return
    if isinstance(value, list):
        for item in value:
            _validate_unicode_value(item)
        return
    if isinstance(value, dict):
        for key, item in value.items():
            _validate_unicode_value(key)
            _validate_unicode_value(item)


def _is_bare_integer_text(text):
    body = text[1:] if text.startswith('-') else text
    return bool(body) and body.isdigit() and (body == '0' or not body.startswith('0'))


def _validate_numeric_value(value):
    if value is None or isinstance(value, bool):
        return
    if isinstance(value, int):
        if abs(value) > MAX_SAFE_INTEGER:
            raise CanonicalError('unsafe_integer')
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise CanonicalError('non_finite')
        text = _es6_number_text(value)
        if _is_bare_integer_text(text) and abs(int(text)) > MAX_SAFE_INTEGER:
            raise CanonicalError('unsafe_integer')
        return
    if isinstance(value, list):
        for item in value:
            _validate_numeric_value(item)
        return
    if isinstance(value, dict):
        for item in value.values():
            _validate_numeric_value(item)


def parse_json_strict(value):
    """Parse JSON text rejecting duplicate keys, unsafe ints/unsafe canonical
    bare-integer floats, non-finite numbers, invalid UTF-8 and lone UTF-16
    surrogates in keys or values."""
    if isinstance(value, (bytes, bytearray)):
        try:
            value = bytes(value).decode('utf-8')
        except UnicodeDecodeError as exc:
            raise CanonicalError('invalid_utf8') from exc
    if not isinstance(value, str):
        raise CanonicalError('not_text')
    if value.startswith('\ufeff'):
        raise CanonicalError('bom_not_allowed')
    try:
        parsed = json.loads(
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
    _validate_unicode_value(parsed)
    _validate_numeric_value(parsed)
    return parsed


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


def _es6_number_text(value):
    """ECMAScript Number::toString-compatible shortest binary64 serialization.

    Uses Python's shortest round-trip `repr` digits and applies the RFC 8785
    / ECMAScript decimal-vs-exponent thresholds and exponent normalization,
    so admitted finite binary64 values match JCS number text (including
    0.000001 -> 0.000001, 1e-7 -> 1e-7, 1e20 decimal, 1e21 -> 1e+21).
    """
    if value == 0:
        return '0'
    negative = value < 0
    text = repr(abs(value)).lower()
    if 'e' in text:
        mantissa, exponent = text.split('e', 1)
        exp10 = int(exponent)
    else:
        mantissa, exp10 = text, 0
    if '.' in mantissa:
        int_part, frac_part = mantissa.split('.', 1)
    else:
        int_part, frac_part = mantissa, ''
    raw = int_part + frac_part
    stripped_lead = raw.lstrip('0')
    leading_zero_count = len(raw) - len(stripped_lead) if stripped_lead else len(raw)
    digits = stripped_lead.rstrip('0')
    if not digits:
        return '0'
    point_pos = len(int_part) - leading_zero_count
    n = point_pos + exp10
    k = len(digits)
    if k <= n <= 21:
        body = digits + ('0' * (n - k))
    elif 0 < n <= 21:
        body = digits[:n] + '.' + digits[n:]
    elif -6 < n <= 0:
        body = '0.' + ('0' * (-n)) + digits
    else:
        exponent_value = n - 1
        exp_sign = '+' if exponent_value >= 0 else '-'
        if k == 1:
            body = digits + 'e' + exp_sign + str(abs(exponent_value))
        else:
            body = digits[0] + '.' + digits[1:] + 'e' + exp_sign + str(abs(exponent_value))
    return ('-' + body) if negative else body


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
        text = _es6_number_text(value)
        if _is_bare_integer_text(text) and abs(int(text)) > MAX_SAFE_INTEGER:
            raise CanonicalError('unsafe_integer')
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
            _escape_string(key)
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
