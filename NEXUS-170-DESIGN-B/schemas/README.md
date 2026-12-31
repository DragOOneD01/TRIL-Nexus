# NEXUS-170-DESIGN-B schemas — PROPOSAL PENDING JOINT APPROVAL

`joint_contract.v0_2.proposal.schema.json` is a design-only Draft 2020-12
joint candidate reconciling learner-side NEXUS-170-DESIGN-A
(`tril-educational-interface/0.2-proposed`) and evaluator-side Phase 14C
(`tril-nexus-educational-contract` `0.1-draft`).

**Not accepted/final; not implemented; not conformance-tested.** JSON Schema
validates structure/field names and limited conditionals only; it is not proof
of semantic isolation, referential integrity, state-hash equality, replay
rejection, session/arm isolation, snapshot identity, or read-only enforcement.
Those require lifecycle/evaluator controls described in
`EXAMINATION_ISOLATION_CONTRACT.md` and `JOINT_CONTRACT_PROPOSAL.md`.

Key proposal markers:
- `protocol='tril-nexus-educational-contract'`
- `version='0.2-proposed-joint'`
- `schema_version='tril-educational-interface/0.2-proposed-joint'`
- explicit protocol/cognitive outcome separation; evidence accounting;
  commitment-linked feedback; world_state vs surface_text observation; raw
  English unsupported/abstain; read-only examination hashes.

No implementation or native conformance is authorized until joint review and
explicit owner approval. `promotion=NONE`.
