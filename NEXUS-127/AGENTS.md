# NEXUS-127

Relational multi-hop compression utility over frozen **HRL Frontier**.
Root TRIL-Nexus instructions apply; NEXUS-120..126R1 and all earlier
artifacts remain read-only.

- Reuses NEXUS-126 structural estimator unchanged; changes only the evidence
  graph: common union of C-evidence anchors plus actual one-step public-probe
  behavior relations (S, doubling, add with public leaves/seed library).
- Candidate→anchor edges are direct; anchor→anchor edges are local semantic
  operations; frozen HRL Frontier predicts multi-hop reachability from each
  candidate to every common goal.
- Candidate with the most HRL-predicted reachable common goals is selected;
  ties or zero reachable goals produce no commitment and no Python fallback.
- Direct-edge and BFS witnesses are audit-only controls, never production
  fallback or selection.
- Fresh independent transfer suite (`tasks127.py`) is never visible to graph
  construction or HRL selection.
- No new parameters, no checkpoint changes, no external LLM. New outputs use
  fresh `NEXUS-127/runs` folders. Promotion remains `NONE`.
