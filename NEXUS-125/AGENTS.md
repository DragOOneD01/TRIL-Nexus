# NEXUS-125

Competency Utility Selection integrated with the frozen **HRL Frontier**.
Root TRIL-Nexus instructions apply; NEXUS-120, NEXUS-122, NEXUS-123, NEXUS-124
and all earlier artifacts remain read-only.

- Do not create a parallel Python selector. Selection among valid intermediate
  procedures must pass through the existing frozen HRL Frontier models
  (`nexus039_frontier_core.FrozenFrontierEngine`, R7/R006 reachability).
- The host builds a contract graph from observable decision-time utility
  profiles; frozen HRL Frontier predicts reachability distances from candidate
  capability nodes to the goal; minimum reachable predicted distance selects
  the candidate. If Frontier reports no reachable candidate, the system
  abstains — no Python fallback chooses for it.
- Utility profiles use only target visible examples, current library/VM
  behavior and execution metrics; **transfer tasks are never passed to the
  selector**. No future-transfer leakage.
- No new parameters, no weight updates, no external LLM, no HRL concatenation
  into a new cognitive engine. The intermediate procedure remains a bounded
  macro competency.
- Reuses frozen NEXUS-124 seed/candidate/evidence helpers and NEXUS-120
  whole-root library primitives read-only. New outputs go under fresh
  `NEXUS-125/runs` folders. Promotion remains `NONE`.
