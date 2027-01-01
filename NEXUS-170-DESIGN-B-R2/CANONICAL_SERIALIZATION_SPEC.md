# NEXUS-170-DESIGN-B-R2 — Canonical Serialization and Hashing Specification

**Status:** `PROPOSED_RESOLUTION` / `REQUIRES_JOINT_APPROVAL` (not jointly
approved; design only). Profile name: **TRIL-CJ-1** (TRIL Canonical JSON v1),
a restricted RFC 8785 JSON Canonicalization Scheme (JCS) profile for the R2
M1 candidate. It is not adopted merely by name; the exact restrictions and
field domains are defined here. Test-only reference implementation:
`tests/tril_canonical.py`; public synthetic vectors:
`CANONICALIZATION_VECTORS.json` (V01–V12).

## 1. Applicability and restrictions relative to RFC 8785

TRIL-CJ-1 uses RFC 8785/JCS property-order, string-escaping and numeric
serialization rules with these explicit restrictions:

- JSON data model only (object, array, string, finite number, boolean, null);
  no NaN, Infinity, -Infinity, undefined, functions, binary or custom types.
- **UTF-8**, no BOM, no trailing newline, no insignificant whitespace, no
  comments or trailing commas. Invalid UTF-8/JSON rejected.
- **Object key ordering:** sorted lexicographically by UTF-16 code units per
  RFC 8785/JCS (not locale, not Python code-point order for astral keys).
- **Array ordering:** preserved exactly; arrays are ordered data, never sorted.
- **Unicode:** strings emitted as UTF-8 raw characters except required JSON
  escapes (quote, backslash, control characters <0x20); no Unicode
  normalization (no NFC/NFD/NFKC transformation); lone UTF-16 surrogates are
  rejected; `\uXXXX` escapes for non-required characters are canonicalized to
  the raw UTF-8 character by parsing then re-serializing.
- **Duplicate key rejection:** the parser MUST reject duplicate object keys
  before canonicalization (first-wins/last-wins is forbidden).
- **Numbers:** finite only. Integers are restricted to the exact IEEE-754 safe
  integer range `|n| <= 9007199254740991` (2^53−1); larger integer literals are
  rejected to prevent silent precision loss. Integer-valued floats within that
  range serialize as decimal integers (`1.0`→`1`); `-0.0`→`0`. Other finite
  binary64 values use RFC 8785/JCS (ECMAScript shortest round-trip) number
  serialization; exponent form uses lowercase `e`, explicit sign for positive
  exponents and no leading zeros in the exponent. Non-finite values are
  rejected.
- **Numeric textual alternatives:** leading `+`, leading zeros, `.5`/`5.`
  without digits, hex, NaN/Infinity, and trailing decimal point are invalid
  JSON; parser rejects them before canonicalization.
- **Empty containers:** `{}` and `[]` with no whitespace.

## 2. Whitespace, encoding and path rules

- Canonical bytes = UTF-8 of the canonical text; no BOM; no spaces/newlines;
  no trailing newline. A file that stores canonical JSON may have its own
  framing newline, but digest inputs are defined over the exact bytes specified
  below, never over implicit line endings.
- **Manifest path normalization:** manifest file paths are relative POSIX paths
  using `/` separators. Reject absolute paths, drive-letter paths (`C:`),
  backslashes, empty segments, `.`/`..` traversal, control characters, and
  symlinks (lifecycle/traversal policy). Path strings are not Unicode-normalized
  or case-folded; exact normalized path is the identity.
- **Manifest ordering:** path lists and manifest `files` object keys are sorted
  by TRIL-CJ-1 order (JCS string order for object keys; sorted normalized paths
  for arrays); file content entries retain exact byte hashes.

## 3. Hashing, domain separation and digest representation

- Digest algorithm: SHA-256; representation lowercase 64 hexadecimal chars.
- **Domain-separated canonical digest:**
  `hex(SHA-256( ASCII(domain) || 0x00 || canonical_utf8_bytes ))`.
  Domain ASCII must match `^[a-z0-9-]+$`; approved domains:
  `tril-state-v1`, `tril-manifest-v1`, `tril-mutable-state-v1`,
  `tril-event-v1`, `tril-request-v1`, `tril-response-v1`,
  `tril-evidence-v1`. A digest from one domain MUST NOT be accepted for
  another. Domain separation is not part of the JCS object; it is the hash
  prefix, so the same JSON object yields different digests in different
  domains (vector V06).
- **Raw artifact byte digest:** plain `SHA-256(exact file bytes)` (no domain
  prefix, no canonicalization, no newline normalization). Used for native
  checkpoint, component journal and artifact files. A canonical manifest
  records these raw byte digests.
- Native checkpoint/journal binary or text formats are **not rewritten** to
  obtain canonical serialization; exact original bytes are preserved and
  hashed. Separately agreed canonical state representation is used only for
  state semantic digest where applicable.

## 4. Exact digest field domains (included / excluded)

### `tril-state-v1` (mutable persistent learner semantic state)
- **Included:** `state_schema_version`, full learner/experiment identity tuple
  (`experiment_id, learner_id, run_id, session_id, arm_id, seed`),
  acquired-knowledge canonical content (schemas/concepts/associations per
  native component), learner-owned commitments/hypotheses that were committed,
  evidence associations/provenance needed to interpret knowledge, persistent
  educational journals' semantic content, and required event-deduplication
  state (`event_ledger` semantic content) when part of durable learner state.
- **Excluded:** transient cognition (working hypotheses, temporary reasoning
  structures, intermediate computations, temporary investigation plans),
  evaluator audit logs, evaluator gold/scoring, transport framing/request
  retry metadata not committed to learner state, host absolute paths,
  timestamps used only for logging, HRL/frozen mechanism bytes (covered by
  frozen manifest, not learner state).
- Lifecycle recomputes this digest from actual learner state; a schema-valid
  but incorrect claimed hash is rejected (reference case L06/L07).

### `tril-manifest-v1` (frozen component manifest)
- **Included:** `manifest_schema_version`, profile, baseline identifier,
  `core_hash`/`core_hashes`, component names, and raw byte SHA-256 for each
  frozen code/checkpoint/artifact file (keyed by normalized relative path),
  plus frozen artifact dependency/version identifiers.
- **Excluded:** mutable learner state, transient cognition, evaluator logs,
  timestamps/host paths, transport IDs.

### `tril-mutable-state-v1` (mutable state manifest)
- **Included:** full identity tuple, `state_schema_version`, state digest
  (`tril-state-v1`), per-component raw journal byte SHA-256 (normalized
  paths), event ledger byte/semantic digest, capability profile name.
- **Excluded:** frozen mechanism bytes, transient cognition, evaluator logs,
  sealed examination material.

### `tril-event-v1` (durable event identity for idempotency)
- **Included:** `event_id`, full identity tuple, `op`, canonical operation
  payload, and request digest of the event semantics; excludes transport
  `request_id` and retry-of metadata so retries with a new transport request
  map to the same event digest, while conflicting duplicate same `event_id`
  with different semantic digest is detected (lifecycle cases L01–L04).
- **Excluded:** `request_id`, `retry_of_request_id`, transport framing.

### `tril-request-v1` / `tril-response-v1`
- Request domain includes all request envelope fields (including `request_id`,
  `retry_of_request_id`, payload); response domain includes response envelope
  fields including correlating echoes. Used for optional response
  `request_content_sha256` correlation recomputation; excluded from durable
  event semantic digest when transport retry changes request ID.

### `tril-evidence-v1`
- Evidence item/accounting record semantic content/provenance digest;
  excludes evaluator-only gold/scoring and local filesystem timestamps.

## 5. Public synthetic vectors and cross-platform edge cases

`CANONICALIZATION_VECTORS.json` provides V01–V12: key ordering, array order,
raw UTF-8/emoji, string escaping, numeric normalization, nested objects/domain
separation, duplicate-key rejection, non-finite rejection, unsafe-integer
rejection, lone-surrogate rejection, manifest path normalization and traversal
rejection. Expected raw and domain digests are frozen values; they must
reproduce on Windows/Linux/macOS with the same UTF-8 bytes. Cross-platform
edge cases to cover in future expansion: CRLF vs LF file bytes (raw artifact
byte hash must treat them as distinct bytes; canonical JSON digest ignores
insignificant whitespace only after parsing), case-sensitive paths,
Unicode normalization not applied, non-BMP sorting by UTF-16 code units, and
file system case-insensitivity risks (manifest path checks do not rely on
host path case semantics). All expected digests and this profile require joint
approval before implementation.
