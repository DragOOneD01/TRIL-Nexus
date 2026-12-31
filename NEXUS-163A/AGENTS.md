# NEXUS-163A

Separation diagnostic: natural-language grounding vs structured-spec/native
execution competence, plus 162A error decomposition and 8-contract HRL catalog
audit. Root TRIL-Nexus instructions apply; all earlier versions/runs/checkpoints
read-only.

- No training/weight updates; no GSM8K test access; no external LLM. Uses frozen
  162A checkpoint (SHA verified against its summary), frozen 157A native
  synthesizer/evidence serializer (strict gap guard), frozen 152B J1-J8
  justification, frozen 151 slot runtime/native VM.
- Same real ASDiv/MAWPS salt=NEXUS-158A dev/sealed rows:
  - Arm A structured evidence spec: curriculum-derived public evidence graph
    -> native synthesis -> J1-J8 -> native VM execution.
  - Arm B raw language: frozen 162A concept model (encoder+ConceptMemory+
    pointers) on raw question text with its frozen dev precision threshold.
  - Reports dev/sealed single-op and sealed full; error categories for 162A
    (op_wrong / left_pointer_wrong / right_pointer_wrong / swapped / etc).
- Audits `nexus021r1.CATALOG` 8 HRL contracts (recall, soft_feedback,
  acquire_program, typed_binding, verify_repair, frontier, cost_vm, formal_vm)
  and 144B/145B/146 reports; notes 162A used only 4 op prototypes/2 pointers
  without the 8-contract HRL loop/verify_repair/memory.
- Exposed-50 and SVAMP observed regression reported separately; no raw text
  stored; `--license-ack`; honest protocol gates vs capability; `promotion =
  NONE`. Outputs under `NEXUS-163A/runs`.
