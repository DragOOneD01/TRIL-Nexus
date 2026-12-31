# NEXUS-168 R12 bounded discovery design (PROPOSAL ONLY)

Status: read-only audit/design; no R12 experiment implemented or executed; owner approval required before implementation; `promotion=NONE`.

## Core methodological warning (from owner/ChatGPT discussion)

- **Discovery != selection.** If Python enumerates all target grammar/construction schemas and HRL/Frontier only picks one, that demonstrates selection + verification, not discovery of a new structure.
- Therefore R12 must explicitly separate: (A) hypothesis GENERATOR (general mechanism over declared primitives, not a list of target schemas), (B) HRL/Frontier SELECTOR (ranks/selects proposals), (C) native/observable VERIFIER (accepts/rejects/retracts). Report counts/metrics for each separately.
- We may declare a general primitive basis (tokens, positions, state predicates, native VM ops) but MUST NOT embed `gave -> transfer(agent,recipient,theme,quantity)` or any target construction in generator/harness.

## Reusable validated components (read-only references)

- 166A/166A-4: acquisition journal, conflict/retraction, ConceptMemory internalization; 166B projection pattern.
- 124-128/156A: abstraction/induction task patterns, HRL Frontier selection, procedural synthesis/abstraction; 144B/145B hypothesis/evidence-loop probes; 152B/157A evidence/justification; 090R1 native access/evidence authority.
- Current L/W/P/C/S/R10/R11 Tier-1..4 foundation: 3000 learned word concepts, 3000 grounded typed semantic atoms, hierarchical structures/binds/claims/reasoning/abstention; retained bit-identically.
- No external LLM/teacher at runtime; no new external solver/neural training/dependency without separate owner approval.

## Proposed bounded domain for R12

- Grounded mini-world of simple transfer/inventory events with public observable before/after states and public sentences over learned word tokens (curriculum only; no raw third-party question text; evaluator gold sealed).
- Example lesson shape (transparent curriculum, not runtime schema): three experiences `X gave Y N objects` each with public before/after entity inventories; one transfer held out with new names/objects/quantities; then a paraphrase family (`Y received N objects from X`) tested for discovered equivalence without supplying the paraphrase rule.
- Unknown-word probe: sentence with unknown verb (e.g. `daxed`) + public inventories requested by TRIL via evidence_need; after observations TRIL proposes/verifies/consolidates a generalization and reuses it, or abstains.
- Public evidence/observations and runtime hypotheses separated from sealed evaluator gold; no evaluator mapping used to build generator or observation queries.

## Mandatory controls / baselines

1. hand-coded schema baseline (shows what comes from our schema vs discovery);
2. selection-only baseline (fixed Python candidate list; isolates selection vs generation);
3. random/shuffled-state control (must not commit/accept);
4. language-only control without observable states (must not invent verified meaning; abstain/evidence_need);
5. causal ablations (remove an experience/role/evidence; measure selective degradation);
6. historical Transformer baseline separate (not in native acquisition; matched independent comparison remains R169).

## Metrics (separate, honest)

- generator: number/coverage of general hypotheses proposed without target-schema leakage;
- selector: HRL/Frontier choice quality vs all proposals;
- verifier: native/observable yes/no/unknown, false commits, abstentions, evidence_need relevance/count;
- transfer: new names/objects/quantities; unseen construction/paraphrase; unknown-word acquisition and reuse;
- contradiction/retraction, rollback, cold reload, retention of all L/W/P/C/S/R10/R11 Tiers;
- resource/scaling metrics and explicit protocol vs capability gates; `promotion=NONE`; human semantic audit pending.

## Explicit non-goals

- No hardcoded target grammar/semantic switchboard; no hidden solver; no external LLM/agent; no uncontrolled internet; no training/new architecture/dependency without separate approval; no claim of discovery from selection-only harness; no semantic authority veto over HRL/evidence.
