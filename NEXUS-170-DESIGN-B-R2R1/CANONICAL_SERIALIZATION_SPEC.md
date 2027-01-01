# NEXUS-170-DESIGN-B-R2R1 — Canonical Serialization and Hashing Specification

**Status:** `PROPOSED_RESOLUTION` / `REQUIRES_JOINT_APPROVAL` (not jointly
approved; design only). Profile name: **TRIL-CJ-1** (TRIL Canonical JSON v1),
a **restricted RFC 8785 JSON Canonicalization Scheme (JCS) profile** for the
R2/R2R1 M1 candidate. This document corrects the R2 numeric serialization
defect (notably `0.000001` must serialize as `0.000001`, not `1e-6`). It is
not adopted merely by name; the exact restrictions and field domains are
defined here. Test-only reference implementation: `tests/tril_canonical.py`;
public synthetic vectors: `CANONICALIZATION_VECTORS.json` (V01–V12 preserved
from R2; V13–V28 added in R2R1).

## 1. Applicability and restrictions relative to RFC 8785

TRIL-CJ-1 uses RFC 8785/JCS property-order, string-escaping and numeric
serialization rules for the admitted JSON data model, with these explicit
restrictions. **Because integer literals outside the IEEE-754 safe range and
lone UTF-16 surrogates are rejected, and manifest path rules are layered on
top, TRIL-CJ-1 is a restricted profile and is not described as accepting
every JSON document RFC 8785 could accept.**

- **Data model:** JSON object, array, string, finite number, boolean and null
  only; no NaN, Infinity, -Infinity, undefined, functions, binary or custom
  types. Non-finite numbers are rejected.
- **Encoding / whitespace:** **UTF-8** output with no BOM, no trailing
  newline, no insignificant whitespace, no comments and no trailing commas;
  invalid UTF-8 input is rejected. Input framing whitespace is ignored only by
  parsing.
- **Object key ordering:** sorted lexicographically by **UTF-16 code units**
  per RFC 8785/JCS, not locale and not Python code-point order for astral
  keys (for example `z` < `é` < `😀`, V23). The serializer must not rely on
  JavaScript object enumeration for integer-looking keys; it sorts keys
  directly by UTF-16 code units.
- **Array ordering:** preserved exactly; arrays are ordered data, never sorted.
- **Unicode:** strings are emitted as raw UTF-8 characters except required
  JSON escapes (quote, backslash, control characters < 0x20); no Unicode
  normalization (no NFC/NFD/NFKC/NFKD transformation); `\uXXXX` escapes for
  non-required characters are canonicalized to the raw UTF-8 character by
  parsing then re-serializing. **Lone UTF-16 surrogates are rejected** in keys
  and values (V10, V24); valid surrogate pairs decode to their scalar value.
- **Duplicate object keys:** **duplicate keys MUST be rejected during parsing**
  before canonicalization; first-wins/last-wins is forbidden (V07).
- **Numbers — admitted values:** only finite IEEE-754 binary64 values are
  admitted. Integer *literals* are restricted to the exact safe integer range
  `|n| <= 9007199254740991` (2^53−1); larger integer literals are rejected to
  prevent silent precision loss (V09/V22). Integer-valued floats within that
  range serialize as decimal integers (`1.0`→`1`); `-0.0`/`-0` normalize to
  `0` (V05/V19/V20). Other finite binary64 values use ECMAScript/RFC 8785
  shortest round-trip number serialization based on the shortest decimal
  digit string that round-trips to the same binary64 value, with:
  - decimal form when `-6 < n <= 21` for digit length `k` and decimal-point
    exponent `n` (so `0.000001`→`0.000001` (V13/V14), `0.0000001`→`1e-7`
    (V15/V16), `1e20`→`100000000000000000000` (V17), `1e21`→`1e+21` (V18));
  - exponent form uses lowercase `e`, an explicit sign (`e+`/`e-`), and no
    leading zeros in the exponent;
  - no plus sign for positive numbers; negative values keep one leading `-`.
- **Numbers — rejected/unsupported:** non-finite values, unsafe integer
  literals, leading `+`, leading zeros, `.5`/`5.` without digits, hex,
  `NaN`/`Infinity`, trailing decimal point and other invalid JSON spellings
  are rejected. A numeric literal with a fractional part/exponent that parses
  to a finite binary64 value (including large-magnitude doubles such as
  `1e20`) is serialized by the admitted binary64 rule above; no float value is
  silently rounded to a decimal other than its shortest round-trip form.
- **Equivalent spellings:** numeric spellings that parse to the same admitted
  value canonicalize identically (`1`, `1.0`, `1e0`; `1E+2`, `100.0`, `1e2`;
  `0.000001`, `1e-6`; V25/V26).
- **Empty containers:** `{}` and `[]` with no whitespace.

## 2. Whitespace, encoding and manifest path rules

- Canonical bytes = UTF-8 of the canonical text; no BOM; no spaces/newlines;
  no trailing newline. A file that stores canonical JSON may have its own
  framing newline, but digest inputs are defined over the exact bytes specified
  below, never over implicit line endings.
- **Manifest path normalization:** manifest file paths are relative POSIX paths
  using `/` separators. Reject absolute paths, drive-letter paths (`C:`),
  backslashes, empty segments, `.`/`..` traversal, control characters, and
  symlinks (lifecycle/traversal policy). Path strings are not Unicode-normalized
  or case-folded; exact normalized path is the identity; manifests additionally
  reject case-insensitive collisions to avoid Windows/case-insensitive host
  ambiguity.
- **Manifest ordering:** path lists and manifest `files` object keys are sorted
  by TRIL-CJ-1 order (JCS string order for object keys; sorted normalized paths
  for arrays); file content entries retain exact byte hashes.

## 3. Hashing, domain separation and digest representation

- Digest algorithm: SHA-256; representation lowercase 64 hexadecimal chars.
- **Domain-separated canonical digest:**
  `hex(SHA-256( ASCII(domain) || 0x00 || canonical_utf8_bytes ))`.
  Domain ASCII must match `^[a-z0-9-]+$`; approved domains:
  - `tril-state-v1` — persistent cognitive learner state only (acquired
    knowledge, learner commitments, evidence associations, persistent
    educational memory). **Excludes administrative protocol state, evaluator
    state and transient cognition.**
  - `tril-admin-state-v1` — administrative protocol state (event ledger,
    request correlation, replay/deduplication records, transport bookkeeping,
    lifecycle transaction metadata, verified continuation records); never a
    source of educational knowledge.
  - `tril-manifest-v1` — frozen-component manifest.
  - `tril-mutable-state-v1` — mutable-state manifest (persistent state digest,
    admin ledger digest, per-component raw journal byte hashes, identity,
    capability profile).
  - `tril-snapshot-manifest-v1` — full snapshot artifact manifest/digest.
  - `tril-event-v1` — educational event semantics for idempotency (excludes
    transport retry metadata).
  - `tril-request-v1` / `tril-response-v1` — message correlation digests.
  - `tril-evidence-v1` — evidence item/accounting provenance content.
  - `tril-continuation-v1` — authorized cold-reload continuation record.
  A digest from one domain MUST NOT be accepted for another; domain separation
  is the hash prefix, so the same JSON object yields different digests in
  different domains (V06, V28).
- **Raw artifact byte digest:** plain `SHA-256(exact file bytes)` (no domain
  prefix, no canonicalization, no newline normalization). Used for native
  checkpoint, component journal and artifact files. A canonical manifest
  records these raw byte digests; CRLF vs LF bytes remain distinct.
- Native checkpoint/journal binary or text formats are **not rewritten** to
  obtain canonical serialization; exact original bytes are preserved and
  hashed. Separately agreed canonical state representation is used only for
  state semantic digest where applicable (`state_hashes.algorithm =
  "tril-cj1-sha256-v1"`).

## 4. Exact digest field domains (included / excluded)

### `tril-state-v1` (mutable persistent cognitive learner state)
- **Included:** `state_schema_version`, full learner/experiment identity tuple
  (`experiment_id, learner_id, run_id, session_id, arm_id, seed`),
  acquired-knowledge canonical content (schemas/concepts/associations per
  native component), learner-owned commitments/hypotheses that were committed,
  evidence associations/provenance needed to interpret knowledge, and
  persistent educational journals' semantic content.
- **Excluded:** **administrative protocol state** (request correlations,
  replay protection, event-deduplication ledger, transport bookkeeping,
  lifecycle transaction metadata, continuation records — covered separately by
  `tril-admin-state-v1`), transient cognition (working hypotheses, temporary
  reasoning structures, intermediate computations, temporary investigation
  plans), evaluator audit logs/gold/scoring/examination records, transport
  framing/request retry metadata, host absolute paths, timestamps used only
  for logging, HRL/frozen mechanism bytes (covered by frozen manifest, not
  learner state).
- **Examination invariant:** read-only examination may legitimately create
  administrative records (event/replay/transaction metadata) without changing
  persistent cognitive knowledge; `tril-state-v1` MUST remain unchanged while
  `tril-admin-state-v1`/`event_ledger_sha256` may change and must be explicitly
  accounted separately. Lifecycle recomputes this digest from actual learner
  state; a schema-valid but incorrect claimed hash is rejected (reference cases
  L06/L07, M15).
- **Administrative state cannot become educational knowledge:** the adapter
  must never expose admin ledger entries as evidence/teaching input to native
  learner mechanisms; doing so is forbidden and synthetic negative case S05
  exists.

### `tril-admin-state-v1` (administrative protocol state)
- **Included:** durable event ledger records (event_id, identity tuple,
  canonical event digest, original request id, outcome/response references,
  status), request correlation records, replay/deduplication metadata,
  transport bookkeeping, lifecycle transaction metadata and verified
  cold-reload continuation records.
- **Excluded:** acquired knowledge, learner commitments/evidence associations,
  evaluator gold/scoring, transient cognition. Must survive save/cold reload
  as a verified consistent pair with cognitive state, and must not alter
  persistent cognitive state digest by itself.

### `tril-manifest-v1` (frozen component manifest)
- **Included:** `manifest_schema_version`, profile, baseline identifier,
  `core_hash`/`core_hashes`, component names, and raw byte SHA-256 for each
  frozen code/checkpoint/artifact file (keyed by normalized relative path),
  plus frozen artifact dependency/version identifiers.
- **Excluded:** mutable learner state, administrative state, transient
  cognition, evaluator logs, timestamps/host paths, transport IDs.

### `tril-mutable-state-v1` (mutable state manifest)
- **Included:** full identity tuple, `state_schema_version`, persistent
  cognitive state digest (`tril-state-v1`), per-component raw journal byte
  SHA-256 (normalized paths), administrative ledger digest
  (`tril-admin-state-v1` / `event_ledger_sha256`), capability profile name.
- **Excluded:** frozen mechanism bytes, transient cognition, evaluator logs,
  sealed examination material.

### `tril-snapshot-manifest-v1` (full snapshot artifact manifest)
- **Included:** full snapshot manifest object (identity tuple, snapshot id,
  state/core/frozen identity, manifest digest fields, normalized file
  inventory with raw byte hashes/scope). The manifest digest is stored outside
  the hashed object or with an explicit exclusion rule defined by the
  contract, never inferred from a mutable self-reference.

### `tril-event-v1` (durable event identity for idempotency)
- **Included:** `event_id`, full identity tuple, `op`, canonical operation
  payload, and request digest of the event semantics; excludes transport
  `request_id` and retry-of metadata so retries with a new transport request
  map to the same event digest, while conflicting duplicate same `event_id`
  with different semantic digest is detected (cases I01–I16; original
  L01–L04 preserved). Evidence digest is carried separately for evidence
  conflict detection; same event identity with different evidence fails
  closed (`duplicate_event_identity_conflicting_evidence`).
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

## 5. Public synthetic vectors and independent verification

`CANONICALIZATION_VECTORS.json` provides V01–V28. **V01–V12 are preserved
unchanged from R2** (key ordering, array order, raw UTF-8/emoji, string
escaping, numeric normalization, nested objects/domain separation,
duplicate-key rejection, non-finite rejection, unsafe-integer rejection,
lone-surrogate value rejection, manifest path normalization and traversal
rejection). **V13–V27** add the R2R1 numeric and Unicode edge cases:
`0.000001` decimal threshold, `0.0000001` exponent threshold, `1e20`, `1e21`,
`-0.0`/`-0`, safe integer boundaries, unsafe integer literal rejection,
UTF-16 key ordering, lone surrogate in key rejection, equivalent spellings,
and published RFC 8785 Appendix B numeric samples. **V28** checks the new
separate digest scopes over one canonical object.

Independent verification performed for R2R1:

- Accepted outputs/digests for V13–V27 were cross-checked with **Node.js
  v26.15.0 / V8 ECMAScript `JSON.stringify`** on the admitted inputs and with
  the published RFC 8785 Appendix B number samples; expected canonical strings
  and digests are recorded as frozen fixture data. V28 domain digests were
  computed independently over the literal canonical bytes.
- **Limitation:** no separate third-party JCS library was installed; rejected
  inputs (duplicate keys, unsafe integer literals, lone surrogates) follow the
  explicit TRIL-CJ-1 restrictions and are checked by the reference suite. The
  Python reference module is not the exclusive source of expected accepted
  values. All expected digests and this profile require joint approval before
  implementation.
