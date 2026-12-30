# NEXUS-126

Structural Competency Utility with frozen **HRL Frontier** reachability over
evidence graphs. Root TRIL-Nexus instructions apply; NEXUS-120..125 and all
earlier artifacts remain read-only.

- **No Python utility ranking and no path-length answer encoding.** Python
  computes observable bounded structural evidence (newly accessible public
  behaviors B, size-reducing public behaviors C, or their tagged union D).
  Candidate-to-evidence edges are supplied to frozen HRL Frontier; HRL predicts
  reachability for every candidate/evidence pair; the candidate with the most
  HRL-predicted reachable evidence items is selected.
- Ties and zero reachable evidence produce `HRL_TIE` / `HRL_NO_REACHABLE_CANDIDATE`
  with no commitment and **no Python fallback choice**.
- Python remains the harness/VM/evidence enumerator and performs the fixed
  readout of HRL outputs; it does not precompute which candidate should win or
  encode ordering into graph path lengths.
- Structural evidence uses public probe inputs `0..4` and bounded expression
  space (`SPACE_MAX_SIZE = 4`); enumeration cost is reported separately and
  included in totals. Fresh transfer tasks (`tasks126.py`) are never passed to
  structural computation or HRL selection.
- Frozen HRL checkpoints (`FrozenFrontierEngine`, R7/R006), zero new
  parameters, zero weight updates, no external LLM, no HRL replacement.
- New outputs use fresh `NEXUS-126/runs` folders. Promotion remains `NONE`.
