# Remediation note — historical NEXUS-156A syntax defect

**Read-only design note; no old file edited and no new functional
implementation is authorized by this design task.**

## Defect

`NEXUS-156A/synthesis156a.py` (historical source) fails static parsing:

```text
SyntaxError: unmatched ')' at line 356 (historical selfcheck block)
```

The audit `NEXUS-170-AUDIT-R1R2` records this explicitly as
`native_synthesis_156a` / `NEXUS-156A/synthesis156a.py` with its exact
`parse_error`. It is a historical source syntax defect, not evidence of a
current R12/R12R1/HRL interface failure.

## Policy for future implementations

- Do **not** import or call `NEXUS-156A/synthesis156a.py` as a functional
  dependency in any new version.
- If a future approved implementation needs that synthesis/justification
  pattern, create a **new corrected file under the fresh version directory**
  (never edit `NEXUS-156A` in place), fix the selfcheck parenthesis/string
  syntax, compile/AST-check it, run its selfcheck, and record its SHA-256 and
  provenance in that version's manifest/gap inventory.
- The current design mapping (`native_operation_mapping.json`) records the
  defect under `defective_historical_dependency` with status
  `NON_FUNCTIONAL_DEPENDENCY_PROHIBITED`; `validate_design.py` enforces no
  functional reference to it.
- This design task stops at the design specification; remediation code is an
  implementation item requiring joint contract review/owner approval in a
  future version.
