# NEXUS-167R5

Stage-L-only explicit **LetterConceptSpace** + independent orthographic exams
L1-L4, per owner-approved audit decisions. Root TRIL-Nexus instructions apply;
all earlier versions/runs/checkpoints read-only; no earlier files edited.

- **No external adapter**: no binding140/166A alias adapter, no new neural
  encoder, no training, no LLM/network. Letter concepts and operations live
  inside this version (`letter_runtime.py`).
- **Explicit letter concept space**: 26 orthogonal letter prototypes + a
  learned associative form→concept journal (lowercase/uppercase forms) with
  bound/consistent/conflict/unknown fail-closed handling and cold reload.
- **Independent exams L1-L4** (`exams167r5.py`; public inputs separated from
  sealed expected answers/gold):
  - L1 identity/discrimination/unknown fail-closed (`0.95`);
  - L2 position binding / order (`0.90`);
  - L3 composition/order discrimination, incl. CAT/ACT/TAC/ATC + novel/real
    heldout sequences (`0.90`);
  - L4 memory recall, evidence-sufficient reconstruction, verify/repair,
    abstention on ambiguity/insufficient evidence (`0.90`), false-accept <=0.05;
  - approved floors fixed as above; masked-character benchmark 0.40 kept as
    historical reference only (not rerun, not sole mastery proof).
- Runtime receives only public inputs; grader/gold separate; cold reload child
  receives public inputs + journals, no gold.
- Real ASDiv/MAWPS train word types used for L2/L3/L4 heldout/taught sequences
  with `--license-ack`; no raw question text stored; journals store concept IDs.
- Strictly **no Stage W/P/C**; historical core/lineage/checkpoints/access/
  retention checked read-only; `promotion=NONE`; `capability_result` PARTIAL
  only if exams mastered else FAIL.
