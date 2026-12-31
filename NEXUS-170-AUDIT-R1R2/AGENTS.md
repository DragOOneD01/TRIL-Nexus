# NEXUS-170-AUDIT-R1R2 — Cognitive Educational Interface Inventory (parse reporting fix)

Revision of `NEXUS-170-AUDIT-R1`/`R1R1`; all earlier files/runs read-only; no
earlier file edited. Root TRIL-Nexus instructions apply.

- **Root cause identified**: `NEXUS-156A/synthesis156a.py` (historical
  reference component) is syntactically invalid in the frozen source:
  `SyntaxError: unmatched ')'` at line 356 (`    )`), in the historical
  selfcheck block. R1R1 collapsed all parse errors to
  `components_parsed=False` without naming file/cause.
- **Fix (wrapper only)**: `R1R2/audit.py` reads `R1/audit.py` read-only,
  applies the R1R1 string-literal fix plus in-memory audit logic updates:
  explicit `parse_errors` list (id/relative/error) in summary/inventory and
  both reports; marks `native_synthesis_156a` as `reference_only` historical
  source issue; gates required components parse cleanly while documenting the
  historical reference syntax defect honestly (not hidden, not blamed on
  current architecture, and not fixed in place).
- **No source modification**: `NEXUS-156A/synthesis156a.py` remains untouched
  as historical read-only evidence; no architecture change.
- **Scope/verification unchanged**: cognitive educational interface
  inventory; R12R1/audit169/R169-A + 63 recorded parent hashes + 4 HRL
  checkpoint hashes; static AST only; no project imports/execution;
  `capability_result=INVENTORY_ONLY`, provenance `VERIFIED`, `promotion=NONE`.
- **Fresh outputs**: `NEXUS-170-AUDIT-R1R2/runs/...`; R1/R1R1 failures preserved.
