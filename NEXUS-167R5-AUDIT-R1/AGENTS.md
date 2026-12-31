# NEXUS-167R5-AUDIT-R1

Fresh fix for NEXUS-167R5-AUDIT `AUDIT_PARTIAL` due static wrapper symbol
false-positive. Root TRIL-Nexus instructions apply; all earlier versions/runs/
checkpoints read-only.

- Root cause: audit scanned `NEXUS-167R2/curriculum167.py` with AST; that file
  is a runtime reexport wrapper, so `concept_vector`, `stage_subsets`,
  `word_type_split` are not top-level `def` statements and appeared missing.
- R1 wrapper executes audit source read-only with the target corrected:
  audit NEXUS-167/curriculum167.py for those symbols and expect only
  `selfcheck` in NEXUS-167R2/curriculum167.py.
- Audit remains read-only: no training/inference/network/raw corpus text/new
  architecture; masked-character 0.40 preserved as historical; `promotion=NONE`.
