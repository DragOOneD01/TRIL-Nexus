# NEXUS-131R2 design — semantic information preservation audit

## Motivation

NEXUS-131R1 showed parser hybrid contract accuracy improves to 35/38, but its
roundtrip metric cannot prove semantic fidelity when contract v2 collapses
fine relations. For example, `grasps` and `possesses` both map to `@possession`.
The audit tests whether information is lost between text, internal frame
representation, and generated text.

## Method

- Correct reverse baseline: NEXUS-115 `reverse-step-0512.pt` (not the
  parse-selected checkpoint).
- Contrastive pairs keep the same contract frame (relation/roles/quantity)
  while changing fine relation:
  ownership vs keeping; ownership vs physical contact; physical contact vs
  holding; keeping vs holding; containment vs storage/housing/enclosure.
- For each checkpoint:
  - parser contract exact (original/hybrid);
  - whether parser frames distinguish pair members (`representation_distinct`);
  - greedy/beam reverse output;
  - exact lexeme preservation;
  - fine-relation preservation using an **evaluation-only** ontology;
  - strict surface fidelity (`frame_mismatch <= 1`);
  - contract roundtrip exact (reported as internal consistency, not semantic
    proof).
- Writes `semantic-preservation-human-audit.csv` with pending human labels.

## Limits

- Fine-relation ontology is an audit rubric, not ground truth; human semantic
  audit is pending and remains separate.
- Contract v2 cannot represent fine relation distinctions; failures may be
  representational, not parser/realizer faults.
- No training, no checkpoint changes, promotion `NONE`.
