# NEXUS-102R1

Revision of NEXUS-102 fixing `--prepared` validation for `--mode all`.
All NEXUS-102 modules are imported read-only from `NEXUS-102`; the failed command
did not create a run folder (parser error happened before `mkdir`). The root
TRIL-Nexus instructions apply.

- `--prepared` is optional for `--out` preparation in `all` mode; it remains
  required only for `exam` mode.
- Base parser and historical sources remain pinned; only the reranker learns.
- New outputs use fresh folders under `NEXUS-102R1/runs`; promotion remains `NONE`.
