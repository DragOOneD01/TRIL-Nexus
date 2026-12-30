# Evaluation Taxonomy — capability results vs evidence provenance

Status: documentation policy. Historical reports remain read-only and keep
their original status labels; this taxonomy applies to new evaluations and
cross-references from the archive.

## Two separate axes

Evaluation results must keep **what was observed about the capability** separate
from **whether the evidence/provenance chain is verified**.

### Capability result (`capability_result`)

| Value | Meaning |
|---|---|
| `PASS` | Evaluated against the declared criteria and passed within the stated scope (does not imply production promotion) |
| `PARTIAL` | Passed some criteria/cohorts but not all; details must be reported |
| `FAIL` | Evaluated and did not meet the declared criterion |
| `BLOCKED` | Evaluation could not be executed for operational/environment reasons (missing dependency, unavailable device/service, access blocked) |
| `NOT_RUN` | Evaluation was not attempted |
| `UNKNOWN` | Capability may exist, but the evidence/provenance chain is unresolved; not a capability failure and not an execution block |

### Evidence / provenance status (`provenance_status`)

| Value | Meaning |
|---|---|
| `VERIFIED` | Hashes/manifests/bytes/lineage verified for the evaluated artifacts and inputs |
| `UNKNOWN` | Provenance or evidence chain cannot be verified (e.g. hash mismatch cause unresolved, missing/ambiguous manifest, line-ending ambiguity not yet classified) |
| `MISMATCH` | Verification was performed and did not match the expected receipt/identity |

## Rules

1. **Do not conflate provenance with capability.** A missing/unresolved evidence
   chain must not be reported as `FAIL` of the capability, and it must not be
   silently treated as `VERIFIED` or promoted.
2. **`UNKNOWN` vs `BLOCKED`:** `BLOCKED` means the evaluation could not execute;
   `UNKNOWN` means the capability may exist while the evidence chain is
   unresolved (e.g. CRLF/LF normalization investigation before a fresh clone
   confirmed original bytes).
3. **Fail closed on promotion:** if `provenance_status` is `UNKNOWN` or
   `MISMATCH`, the result is non-promotable until resolved, regardless of any
   observational result.
4. **Promotion is separate:** `capability_result = PASS` is a scoped evaluation
   result; `promotion` remains its own gate (historically `NONE` unless
   independent acceptance/human audit is complete).
5. **Preserve history:** do not rewrite historical reports; when summarizing
   older artifacts, preserve their original status and note the two-axis
   classification separately where useful.
6. **Required fields going forward:** new reports/summaries include
   `capability_result`, `provenance_status`, `promotion`, and evidence/hash
   notes, with failures, partials, blocks and unknowns visible.

## Example (line-ending provenance case)

- capability result observed on a clone: preserved separately as originally
  reported;
- initial hash check: evidence chain unresolved (`provenance_status = UNKNOWN`
  or `MISMATCH`, depending on the exact check);
- fresh clone after correcting CRLF/LF diagnosis: `provenance_status = VERIFIED`;
- promotion remains independent and does not automatically change.
