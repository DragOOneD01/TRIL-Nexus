# NEXUS-152A — Read-only review of René's independent evaluation repository

Repository: `external/tire0011-evaluation` (remote `origin/main` reviewed at
commit `fffa189`; local working tree was behind/diverged, analytics read via
git objects read-only). No experiments were re-executed; review is of docs,
code and recorded results.

## Key verified/claimed findings

- Phase 6/7A/8/9 independent evaluation of older TRIL snapshots: native formal
  VM executes/verifies/persists procedures, but native hypothesis
  generation/induction and revision are absent in tested `nexus015g` probes;
  upstream NEXUS-120–128 and 136R4–143R1 generation was external Python/harness.
- Phase 7A: frozen learned HRL Frontier is a genuine reasoner on answer-free
  reachability graphs (100% on 256 cells, 2 seeds, permutation/irrelevant/
  subgraph robustness), but classical BFS is ~1000–1500× faster and Frontier
  is capped at 16 nodes. Reachability is training distribution; incomplete
  evidence is subgraph, not missing-edge inference; irrelevance test has noted
  size/padding confound. Non-reachability utility/ranking selection remains
  untested.
- Phase 8: integrated cvc5 + Stitch + native VM cycle works on narrow family
  `f_c(x)=c·x`; Stitch autonomously rediscovers `double(x)=x+x` from
  solved-so-far programs (179× at c=32) while hand-supplied `double` gives
  919×; automatic library has redundant aliases/bloat; no utility filter yet;
  scaling arm uses `{x,0,1,+,−}` and ratios, primary integrated arm restricted
  `{x,0,1,+}`; curried/higher-order Stitch abstractions need conversion and
  `no_curried_bodies`; conversions fidelity-checked; native-only config E
  synthesis FAIL; attribution separates external discovery from native
  execution/verification/persistence.
- Phase 9: adaptive utility selection (manually built 8-abstraction library;
  utility learned on 8 tasks; probes mul_48/64/add_40; single seed/single runs;
  hard timeout) prevents complete-library degradation (0.007→0.106s vs flat
  ~0.007–0.010s); random selection can timeout; type-only equals complete
  within Int sort; spec-conditioned selection open. Transfer: Int→Int positive
  (`double` reused for `x+2y`), BitVec sort mismatch rejected, lists
  unrepresentable/not executed. Revision is minimal orchestration-level TMS
  (JTMS-inspired), not native TRIL; native VM correct but ~92× slower than
  plain Python on the tested procedure. Cross-domain claims bounded by
  sort/representation.
- Licensing/third-party: cvc5 BSD-3, stitch-core MIT, MiniGrid Apache-2.0;
  SyGuS benchmark repo has no LICENSE (flagged); upstream TRIL AGPL-3.0-only;
  no LLM at runtime.

## Relevance to TRIL semantics

- These results validate a **hybrid external-synthesis pipeline**, not native
  cognitive autonomy; they do not solve semantic grounding of natural language
  to formal specifications.
- Useful methodological exports: capability × provenance taxonomy, answer-free
  fixtures, B-vs-C control, negative controls, adaptive utility selection,
  dependency/TMS revision attribution, and interaction-environment direction.
- Do not route simple reachability through Frontier (BFS dominates); do not
  claim external cvc5/Stitch discovery as native; do not confuse formal
  synthesis from a spec with understanding the spec.

## What we can offer / ask

- Our NEXUS-151A audit as a concrete structural-vs-semantic failure case
  (30 accepted: 1 correct, 29 wrong; runtime used no HRL binding/frontier/
  epistemic layer; single correct used 5/15 quantities by coincidence).
- Audit protocol per-case trace, certification predicates, exposed-diagnostic
  rule, unseen-set requirement, evidence-gap active abstention schema.
- Potential artifact/checkpoint sharing for his E4/E7 only with owner approval.
- Bounded joint direction: formal spec/evidence interface vs cvc5/Stitch;
  test whether TRIL evidence justification can gate synthesis and whether
  utility/TMS components improve TRIL competency library; no runtime oracle.
