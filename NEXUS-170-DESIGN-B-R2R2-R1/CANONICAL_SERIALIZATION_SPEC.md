# NEXUS-170-DESIGN-B-R2R2-R1 — Canonical Serialization and Hashing Specification

**Status:** `PROPOSED_RESOLUTION` / `REQUIRES_JOINT_APPROVAL` (not jointly
approved; design only). Profile name: **TRIL-CJ-1** (TRIL Canonical JSON v1),
a **restricted RFC 8785 JSON Canonicalization Scheme (JCS) profile** for the
R2/R2R1/R2R2 M1 candidate. This document corrects R2 numeric serialization
(`0.000001`→`0.000001`, not `1e-6`), R2R2 numeric-domain closure (see
`CANONICAL_NUMERIC_CLOSURE_REPORT.md`) and R2R2 cognitive-content identity
(see `COGNITIVE_IDENTITY_CONTINUITY_REPORT.md`). It is not adopted merely by
name; exact restrictions and field domains are defined here. Test-only
reference implementation: `tests/tril_canonical.py`; historical vectors
`CANONICALIZATION_VECTORS.json` (V01–V28 byte-identical R2R1 evidence);
R2R2 closure vectors `CANONICALIZATION_VECTORS_R2R2.json` (V29–V42).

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
- **Numbers — admitted values (R2R2 closed domain):** only finite IEEE-754
  binary64 values whose TRIL-CJ-1 canonical serialization is **not** a bare
  decimal integer token outside the safe integer range `|n| <= 9007199254740991`
  (2^53−1) are admitted. Integer *literals* are restricted at parse time to
  that safe range; additionally a finite value whose canonical text is a bare
  integer literal with absolute value > 2^53−1 is rejected with
  `unsafe_integer` (so `1e20`→intended canonical `100000000000000000000` is
  rejected as an inadmissible bare integer, and `9007199254740992.0` is
  rejected consistently; equivalent lexical spellings share value/canonical
  admissibility). Integer-valued floats within safe range serialize as decimal
  integers (`1.0`→`1`); `-0.0`/`-0` normalize to `0` (V05/V19/V20). Admitted
  finite binary64 values use ECMAScript/RFC 8785 shortest round-trip number
  serialization based on shortest decimal digits that round-trip to the same
  binary64 value, with:
  - decimal form when `-6 < n <= 21` for digit length `k` and decimal-point
    exponent `n` (so `0.000001`→`0.000001` (V13/V14/V32), `0.0000001`→`1e-7`
    (V15/V16/V33), `1e21`→`1e+21` (V18/V31); `1e20` is rejected by the
    closed-domain rule above (R2R2 V29; historical V17 preserved));
  - exponent form uses lowercase `e`, an explicit sign (`e+`/`e-`), and no
    leading zeros in the exponent;
  - no plus sign for positive numbers; negative values keep one leading `-`.
- **Numbers — rejected/unsupported:** non-finite values, unsafe integer
  literals/unsafe bare-integer canonical values, leading `+`, leading zeros,
  `.5`/`5.` without digits, hex, `NaN`/`Infinity`, trailing decimal point and
  other invalid JSON spellings are rejected. No float value is silently rounded
  to a decimal other than its shortest round-trip form.
- **Numeric-domain closure invariant:** for every admitted JSON input `x`,
  `canonicalize(parse_json_strict(canonicalize(parse_json_strict(x)))) ==
  canonicalize(parse_json_strict(x))`; the canonical bytes are admissible under
  the same profile and parse/reserialize to identical canonical bytes and
  identical domain digests. Rejected inputs have no claimed canonical form.
- **Equivalent spellings:** numeric spellings that parse to the same admitted
  value canonicalize identically (`1`, `1.0`, `1e0`; `1E+2`, `100.0`, `1e2`;
  `0.000001`, `1e-6`; `1e21`, `10e20`, `1e+21`; V25/V26/V36/V37).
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
  - `tril-state-v1` — **persistent cognitive content identity only** (state
    schema version + acquired knowledge, learner commitments, evidence
    associations, persistent educational memory content). **Excludes all
    ownership/experimental identity fields (`experiment_id`, `learner_id`,
    `run_id`, `session_id`, `arm_id`, `seed`), snapshot/lifecycle ids,
    administrative protocol state, evaluator state and transient cognition.**
    Stable across authorized cold-reload session changes; changes with actual
    persistent cognitive content changes.
  - `tril-admin-state-v1` — administrative protocol state (event ledger,
    request correlation, replay/deduplication records, transport bookkeeping,
    lifecycle transaction metadata, verified continuation records); never a
    source of educational knowledge.
  - `tril-manifest-v1` — frozen-component manifest.
  - `tril-mutable-state-v1` — mutable snapshot-binding manifest projection:
    stable ownership scope (`experiment_id`, `learner_id`, `run_id`, `arm_id`,
    `seed`), state schema version, content digest `tril-state-v1`, admin ledger
    digest, per-component raw journal byte hashes, capability profile. Excludes
    transport `session_id`/snapshot ids (carried by snapshot/lifecycle binding).
  - `tril-snapshot-manifest-v1` — full snapshot artifact manifest/digest
    including snapshot_id, session_id, full identity tuple and all file/
    sub-manifest digests.
  - `tril-event-v1` — educational event semantics for idempotency (excludes
    transport retry metadata).
  - `tril-request-v1` / `tril-response-v1` — message correlation digests.
  - `tril-evidence-v1` — evidence item/accounting provenance content.
  - `tril-continuation-v1` — authorized cold-reload continuation record binding
    ownership scope, old/new session ids, snapshot id and content/frozen/admin
    digests; identical content digest alone does not authorize restoration.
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

### `tril-state-v1` (persistent cognitive-content identity only)
- **Included:** `state_schema_version` and persistent cognitive content:
  acquired-knowledge canonical content (schemas/concepts/associations per
  native component), learner-owned commitments/hypotheses that were committed,
  evidence associations/provenance needed to interpret knowledge, and
  persistent educational journals' semantic content.
- **Excluded:** **all ownership/experimental identity fields**
  (`experiment_id, learner_id, run_id, session_id, arm_id, seed` — bound
  independently in request/snapshot/continuation and verified by lifecycle; see
  `COGNITIVE_IDENTITY_CONTINUITY_REPORT.md`), snapshot/lifecycle transaction
  ids (snapshot_id/continuation_id), **administrative protocol state**
  (request correlations, replay protection, event-deduplication ledger,
  transport bookkeeping, lifecycle transaction metadata, continuation records —
  covered separately by `tril-admin-state-v1`), transient cognition (working
  hypotheses, temporary reasoning structures, intermediate computations,
  temporary investigation plans), evaluator audit logs/gold/scoring/examination
  records, transport framing/request retry metadata, host absolute paths,
  timestamps used only for logging, HRL/frozen mechanism bytes (covered by
  frozen manifest, not learner state).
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

### `tril-mutable-state-v1` (mutable snapshot-binding manifest)
- **Included:** stable ownership/experimental scope (`experiment_id`,
  `learner_id`, `run_id`, `arm_id`, `seed`), `state_schema_version`,
  persistent cognitive-content digest (`tril-state-v1`), per-component raw
  journal byte SHA-256 (normalized paths), administrative ledger digest
  (`tril-admin-state-v1` / `event_ledger_sha256`), capability profile name.
- **Excluded:** transport `session_id`, `snapshot_id`/`continuation_id`
  (snapshot/lifecycle transaction identity, verified separately and covered by
  `tril-snapshot-manifest-v1`/`tril-continuation-v1`), frozen mechanism bytes,
  transient cognition, evaluator logs, sealed examination material.

### `tril-snapshot-manifest-v1` (full snapshot artifact manifest)
- **Included:** full snapshot manifest object (full identity tuple including
  `snapshot_id` and `session_id`, ownership scope, state/core/frozen identity,
  manifest digest fields, normalized file inventory with raw byte hashes/scope).
  The manifest digest is stored outside the hashed object or with an explicit
  exclusion rule defined by the contract, never inferred from a mutable
  self-reference. It authorizes snapshot identity together with ownership/scope
  and continuation checks; it does not replace content digest `tril-state-v1`.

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

`CANONICALIZATION_VECTORS.json` provides **V01–V28 preserved byte-identically
as historical R2/R2R1 evidence** (also copied to
`legacy/r2r1/CANONICALIZATION_VECTORS.json`; validated with the preserved
`legacy/r2r1/tests/tril_canonical.py`). R2R2 `CANONICALIZATION_VECTORS_R2R2.json`
adds closure/round-trip vectors V29–V42 (see
`CANONICAL_NUMERIC_CLOSURE_REPORT.md`): historical V17 counterpart `V29`
rejects `1e20`; `V30` rejects canonical bare integer `100000000000000000000`;
`V31` `1e21`→`1e+21` closure; `V32` `0.000001` closure; `V33` `0.0000001`→`1e-7`
closure; `V34` `-0.0`→`0` closure; `V35` safe boundaries; `V36`/`V37`
equivalent accepted spellings; `V38`/`V39`/`V40` unsafe bare-integer cases
rejected; `V41`/`V42` non-finite/overflow rejected. **R2R2 intentionally
narrows previously accepted input `1e20` (historical V17) and marks it for
joint approval.**

Independent verification:

- Accepted outputs/digests for V01–V28 and R2R2 V31–V37 are supported by
  Node.js v26.15.0/V8 ECMAScript `JSON.stringify` checks and published RFC 8785
  Appendix B numeric samples (historical V13–V27 independently cross-checked
  in R2R1); V28/V31–V37 domain digests computed independently over literal
  canonical bytes. V29/V30/V38–V42 are explicit TRIL-CJ-1 restriction
  rejections.
- **Limitation:** no separate third-party JCS library is installed locally;
  the Python reference module is not the exclusive source of expected accepted
  values. TRIL-CJ-1 differs explicitly from unrestricted RFC 8785 by rejecting
  unsafe/bare-large-integer values (`1e20` etc.), lone surrogates, duplicate
  keys and invalid UTF-8/BOM/paths; all expected digests/profile changes
  require joint approval before implementation.
