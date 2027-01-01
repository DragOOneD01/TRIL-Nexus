# NEXUS-170-DESIGN-B-R2R2-R1 — Canonical Numeric Closure Report

**Status:** DESIGN ONLY; authored validation `NOT_RUN`; expected
`canonical_numeric_closure=PASS` only after owner-run validator; joint approval
`PENDING`; `native_adapter_authorization=NOT_GRANTED`;
`capability_promotion=NONE`.

## 1. Reported issue and reproduction (R2R1)

Owner-side R2R1 review reported that TRIL-CJ-1 accepted `1e20`, canonicalized
it to `100000000000000000000`, and then rejected that canonical integer literal
on reparse as an unsafe integer. Reference implementation:
`legacy/r2r1/tests/tril_canonical.py` (preserved R2R1 module, read-only);
historical vectors `legacy/r2r1/CANONICALIZATION_VECTORS.json` (byte-identical
to R2R1 `CANONICALIZATION_VECTORS.json`).

Reproduction probe (synthetic, non-cognitive; implemented in
`tests/run_schema_conformance.py` using the preserved R2R1 module):

1. `parse_json_strict('{"n":1e20}')` -> `{"n":1e20}` value `float(1e20)`;
2. `canonicalize(...)` -> `{"n":100000000000000000000}`;
3. `parse_json_strict('{"n":100000000000000000000}')` -> `CanonicalError:
   unsafe_integer` because the integer literal is outside `|n| <= 2^53-1`.

Thus `canonicalize(parse(canonicalize(x)))` fails for admitted `1e20`
(V17 historical expectation accepted). The defect is reproducible by static
reference code; expected reproduction status is recorded by the validator
under `canonical_numeric_closure` / `canonical_numeric_closure_reproduction`.

## 2. Resolution selected: consistent restricted numeric domain

R2R2 keeps safe-interval protection and **narrows** the admitted numeric domain
to close it under canonical parse/reserialize:

> A numeric value `x` is admitted only if it is a finite IEEE-754 binary64
> value whose TRIL-CJ-1 canonical serialization is **not** a bare decimal
> integer token with absolute value greater than `9007199254740991`
> (`2^53-1`). Integer literals are additionally restricted at parse time to
> that safe range. Values whose canonical ECMAScript/JCS form is a decimal
> fraction or exponent form (e.g. `0.000001`, `1e-7`, `1e+21`,
> `1.7976931348623157e+308`) remain admitted. Non-finite numbers are rejected.

Implementation changes in `tests/tril_canonical.py` (R2R2):

- `_number_text(float)` and `parse_json_strict` validate numeric admissibility
  recursively; if canonical text is a bare integer (`^-?(0|[1-9][0-9]*)$`) and
  its absolute value exceeds `MAX_SAFE_INTEGER`, reject with
  `CanonicalError('unsafe_integer')`.
- This applies identically to equivalent lexical spellings by value:
  `1e20` and `100000000000000000000`, `9007199254740992` and
  `9007199254740992.0`, `-1e20` and `-100000000000000000000` are all rejected;
  no silent expansion of accepted wire inputs occurs.
- `1e21` remains admitted: canonical JCS text is `1e+21`, which reparses via
  float token and canonicalizes identically. `1e20` is rejected because its
  canonical JCS text is a bare decimal integer outside the safe interval;
  this is an explicit profile rule, not an arbitrary lexical difference.

**Closure invariant enforced:** for every admitted input `x`,
`canonicalize(parse_json_strict(canonicalize(parse_json_strict(x)))) ==
canonicalize(parse_json_strict(x))` and domain digests are identical; the
canonical output is admissible under the same parser/profile. For rejected
values no canonical serialization is claimed.

## 3. Historical vectors and versioned counterparts

- `CANONICALIZATION_VECTORS.json` V01–V28 remain byte-identical historical
  evidence (also copied to `legacy/r2r1/CANONICALIZATION_VECTORS.json`); they
  are validated against the preserved R2R1 canonical module.
- **Intentional semantic change:** historical `V17` (`1e20` accepted ->
  `100000000000000000000`) changes under R2R2 to rejection
  (`unsafe_integer`). This is a compatibility-impacting narrowing of accepted
  wire inputs and is explicitly marked for joint approval.
- New `CANONICALIZATION_VECTORS_R2R2.json` introduces explicit closure and
  round-trip vectors:
  - `V29` = versioned counterpart of V17 (`1e20` rejected);
  - `V30` canonical bare integer `100000000000000000000` rejected;
  - `V31` `1e21` -> `1e+21` closure/digests;
  - `V32` `0.000001` closure;
  - `V33` `0.0000001` -> `1e-7` closure;
  - `V34` `-0.0` -> `0` closure;
  - `V35` safe integer boundaries closure;
  - `V36`/`V37` equivalent accepted spellings closure;
  - `V38` unsafe integer literal boundary+1 rejected;
  - `V39` `9007199254740992.0` rejected consistently;
  - `V40` `-1e20` rejected;
  - `V41` NaN and `V42` overflow `1e400` rejected as non-finite.
- Accepted canonical outputs/digests for V31–V37 are preserved/independently
  cross-checked against Node.js v26.15.0/V8 ECMAScript `JSON.stringify` and the
  published RFC 8785 Appendix B numeric samples as recorded in the historical
  vectors; V29/V30/V38–V42 are explicit TRIL-CJ-1 restriction rejections.
  Limitation: no separate third-party JCS library is installed locally; the
  Python reference module is not the exclusive source of expected accepted
  value/digest data.

## 4. Differences from unrestricted RFC 8785 and compatibility impact

TRIL-CJ-1 is a **restricted** RFC 8785 profile, not unrestricted compliance:

- unsafe integer literals / bare-integer canonical numeric values outside
  safe interval are rejected (RFC 8785 accepts all IEEE-754 binary64 numbers,
  including 1e20 -> `100000000000000000000`);
- lone UTF-16 surrogates, duplicate object keys, invalid UTF-8/BOM and
  manifest path traversal/backslash rules are rejected/additive restrictions;
- object key ordering, string escaping, arrays, UTF-8 and ECMAScript/JCS
  numeric shortest-round-trip formatting for admitted values conform to
  RFC 8785/JCS.

**Wire compatibility implications:** schema/protocol identifiers stay
`tril-nexus-educational-contract` / `0.4-proposed-joint-m1` /
`tril-cj1-sha256-v1` / `m1_profile=m1-candidate-r2`. No new schema field is
introduced by this clarification. Previously accepted input `1e20` (and other
values whose canonical form is a bare integer outside safe range, e.g.
`9007199254740992.0`) is now rejected; previously non-admitted inputs are not
silently expanded. This narrowing requires explicit joint approval. Historical
V01–V28 are preserved; no historical fixture or expectation was rewritten.

## 5. Regression and remaining limitations

- Current R2R2 canonicalizer validates `CANONICALIZATION_VECTORS_R2R2.json`
  including parse/canonical/reparse closure, canonical byte equality, raw and
  domain digest equality, and rejection controls.
- Preserved R2R1 canonical module validates historical V01–V28 unchanged.
- Numeric boundary `1e20` remains rejected by design; if joint review prefers
  accepting all finite binary64 values with a different application-level
  integer rule, that is a separate profile change requiring new independent
  review/vectors (not silently adopted here).
- No native journal/checkpoint format is modified; no native adapter or
  inference is implemented. Local validation was not executed by the author.
