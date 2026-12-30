# NEXUS-126R1

Causal HRL Utility Audit of NEXUS-126. Root TRIL-Nexus instructions apply;
NEXUS-120..126 and all earlier artifacts remain read-only.

- No training, no checkpoint changes, no structural-estimator changes.
- The deterministic direct-edge witness exists **only** as an audit control to
  estimate causal contribution; it is never a production fallback or selector.
- Controls: direct-edge counting equivalence, symbol/candidate identifier
  permutations, duplicate evidence, contradictory evidence, decisive-evidence
  removal, and indirect multi-hop HRL reachability.
- Historical NEXUS-125 selections are evaluated read-only on the fresh
  NEXUS-126 transfer suite without recomputing their ranking or changing the
  selections.
- Frozen HRL Frontier (`FrozenFrontierEngine`, R7/R006) remains the audited
  mechanism; zero new parameters, zero weight updates, no external LLM.
- New outputs go under fresh `NEXUS-126R1/runs` folders. Promotion remains
  `NONE`.
