# NEXUS-167R5-AUDIT — design: independent orthographic exams L1–L4

Status: **proposal only; no implementation/training in this audit.** Floors
must be approved by the owner before the first Stage-L exam run. Existing
masked-character benchmark keeps historical threshold `0.40` and remains a
separate diagnostic, not the sole proof of letter mastery.

## Principle

Separate the competences that masked-character completion currently mixes:

1. letter identity/form discrimination;
2. position/order binding;
3. compositional order construction/discrimination;
4. orthographic memory, evidence-sufficient reconstruction, verify & repair;
5. masked-character prediction under ambiguity (historical benchmark).

The audit investigates reusing 166A/Academy/binding/HRL patterns before
introducing any new architecture.

## L1 — Letter identity and discrimination

- Input: letter/form pair (controlled alphabet; optional explicit upper/lower
  form-equivalence table declared as public evidence).
- Query: same/different or identify the matching form.
- Output: label / identity.
- Verifier: exact comparison against declared target (transparent orthographic
  oracle; not native-VM semantic authority).
- Metrics: identity accuracy, discrimination accuracy, false-accept rate.
- Proposed floor: >= 0.95 (owner approval required before run).
- Separated from masked prediction: yes.

## L2 — Position/order binding

- Input: sequence + query letter or query position (including repeated letters,
  unseen sequences, held-out real-word sequences).
- Output: exact position(s) / exact letter, or no-commitment on ambiguity.
- Verifier: exact index/symbol comparison.
- Metrics: binding exact, order exact, abstention-on-ambiguity.
- Proposed floor: >= 0.90 (owner approval required).
- Separated from masked prediction: yes.

## L3 — Composition and order discrimination

- Input: source sequence + explicit operation (copy/reverse/rotate/permutation)
  or two sequence forms.
- Output: exact composed sequence or same-order/different-order label.
- Includes `CAT` / `ACT` / `TAC` / `ATC` and novel sequences that are not real
  words; synthetic-sequence results are reported separately from real-word
  results and never alone justify general competence.
- Verifier: exact sequence/order comparison.
- Metrics: compose exact, order discrimination accuracy, false-accept rate.
- Proposed floor: >= 0.90 (owner approval required).
- Separated from masked prediction: yes.

## L4 — Orthographic memory, sufficient reconstruction, verify & repair

- (a) Recall previously taught sequences after cold reload.
- (b) Reconstruct only when public evidence is sufficient (explicit candidate
  set/cue); ambiguous `_at`-style probes must abstain with `evidence_need`.
- (c) Verify/repair corruption when evidence suffices; detect/repair errors;
  fail closed otherwise.
- Verifier: exact sequence comparison + explicit evidence-sufficiency guard.
- Metrics: memory recall exact, reconstruction exact, repair exact, false-accept
  rate, abstention on insufficient evidence.
- Proposed floor: >= 0.90 (owner approval required).
- Separated from masked prediction: yes.

## Historical masked-character benchmark

Keep the 167R3/R4 all-position single-mask evaluation and threshold `0.40`
unchanged for historical comparison. It measures joint identity + position +
memory + prediction under ambiguity (e.g. `_at` has multiple valid answers), so
it cannot alone establish or refute learned letter competence.

## Audit question for implementation

Before building anything: verify whether 166A acquisition/ConceptMemory/
binding can operate on character surfaces. Audit target files and expected
symbols are in `audit.py`; no new `LetterConceptMemory` architecture is
implemented in this version. Owner review of this design and feasibility matrix
is required before NEXUS-167R5 implementation.
