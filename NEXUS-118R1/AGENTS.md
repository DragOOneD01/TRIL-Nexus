# NEXUS-118R1

Revision of NEXUS-118 fixing the duplicate `summary.json` write after a
completed evaluation. Root TRIL-Nexus instructions apply; NEXUS-118 and all
earlier artifacts remain read-only.

- Reuses the frozen NEXUS-118 variants and probe suite read-only; no training,
  optimizer updates, weight changes or checkpoint modifications.
- Evaluates frozen NEXUS-115 parse and NEXUS-116R1 composed checkpoints on the
  same 51 probes, preserving gold isolation and sidecar verification.
- New outputs go under fresh `NEXUS-118R1/runs` folders. Promotion remains
  `NONE`.
