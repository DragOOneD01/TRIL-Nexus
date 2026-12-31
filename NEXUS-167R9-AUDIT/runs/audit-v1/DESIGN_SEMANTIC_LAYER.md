# NEXUS-167R9 semantic-layer bounded design (PROPOSAL ONLY)

Status: design proposal from a read-only audit; no semantic layer, training or inference was implemented or executed here. Owner approval is required before implementation. `promotion=NONE`.

## Why an audit first

- R8 is a controlled structural pilot: R6 word concepts are opaque integer IDs, R7 phrases are ordered word-concept tuples, R8 structures are explicit ordered trees with bind nodes; no semantic fields exist in the chain journals. Existing semantic/grounding components live in separate earlier lines (151/152B/157A/166A/166B/167R2/156A/128R1) and are not wired to R8.
- To avoid replacing one hand-coded grammar with a hand-coded semantic switchboard, the semantic layer must: (1) be explicit and transparent, (2) be verified by independent observable/native evidence, (3) keep test oracles separated, (4) preserve a structural-only baseline for separate contribution measurement, and (5) not claim grammar discovery.

## Proposed reuse plan (read-only)

- Structural foundation: frozen R8 `StructureConceptRuntime` artifacts and R5-R8 chain (structure trees, phrases, word concepts) remain read-only; semantic layer is a new versioned module alongside them, not a rewrite.
- Native verification/evidence: reuse/adapt the read-only patterns shown by 151 native VM, 152B grounding/J1-J8, 157A evidence schema/synthesis and 166A ConceptMemory journal/conflict/cold-reload; do not add an isolated classifier or external LLM; no neural encoder/training unless separately approved.
- Preserve HRL/Frontier authority and revisable-hypothesis rule: semantic readings are hypotheses; native/observable evidence can accept, reject or retract them; uncertainty/abstention is valid.
- Do not reintroduce SVAMP/GSM8K training or raw third-party question text in artifacts.

## Bounded Stage-S design (for owner approval)

1. **Grounded semantic lexicon (separate journal)**: attach typed semantic meanings to a transparent subset of learned R6 word concepts (e.g., entity/object/quantity/action-role primitives) through public grounded curriculum examples with observable/native evidence; journal records provenance, conflict fail-closed, consistency, retraction and cold reload; semantics is not derived from spelling or hidden lookup.
2. **Semantic composition over frozen R8 structures**: map an R8 structure tree (phrase leaves, ordered groups, cross-phrase binds) to a typed semantic frame/proposition using the learned lexicon and transparent composition operators; unseen combinations of known words/structures must compose; binds resolve semantic elements across phrases. No claim that syntax or construction schemas are discovered here; that remains a separate NEXUS-168 audit.
3. **Independent verification**: semantic readings are checked against public observable state transitions / native VM or explicit public evidence; wrong readings rejected, insufficient evidence abstains, contradictions can retract a semantic commitment; grader/test oracle separated from runtime.
4. **Separate contribution measurement**: paired arms under equivalent public inputs: (a) structure-only baseline (frozen R8, no semantic lexicon), (b) structure + semantic layer, (c) semantic-layer ablation/lesion, (d) causal ablations of specific lexicon/composition components; semantic tasks are scored separately from structural retention; no claiming gain from fixture/mocks.
5. **Retention**: re-execute frozen Stage L/W/P/C public exams read-only (bit-identical predictions) and verify all frozen artifact SHA-256 unchanged, as in R8.

## Proposed Stage-S exams (proposal only; floors require owner approval)

- S1 grounding acquisition: teach/recall typed semantic meanings for chosen word concepts; conflict fail-closed; unknown/ambiguous abstention; cold reload.
- S2 compositional semantics: new R8 structures composed from known phrases yield correct typed frames/propositions; unseen combinations; semantic bind resolution across phrases.
- S3 native/observable verification: semantic reading matches or is rejected by public state/evidence; insufficient evidence abstains; false-accept bounded.
- S4 semantic reconstruction/repair/contradiction: partial structure + semantic evidence selects/repairs components or retracts; ambiguity abstains.
- S5 contribution comparison: structure+semantic vs structure-only vs semantic-lesioned; gains only on semantic blocks; structural blocks retained; all arms same stream/evaluation.
- S6 retention of L/W/P/C and protocol/integrity/access/retention gates unchanged.

## Explicit non-goals / boundaries

- No grammar discovery claim (grammar/construction discovery remains separate NEXUS-168 audit); no external LLM/teacher at runtime; no hardcoded answers/phrase-to-answer lookup; no test-specific conditions; runtime sees only public inputs/journal/evidence; evaluator gold stays sealed; no semantic authority may veto HRL/Frontier access to evidence.
- New Architecture/training/dependency requires separate owner approval; this audit executes neither.

## Proposed acceptance/rejection (draft)

- Implement only after owner approves this design; Stage S is a new version with fresh paths; all L/W/P/C artifacts read-only; capability_result PARTIAL at most; promotion NONE; protocol gates separate; honest abstention/false-accept reporting; human semantic audit pending.
