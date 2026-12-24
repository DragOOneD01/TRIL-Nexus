# NEXUS-095R1

Revision of NEXUS-095 fixing the legacy replay reverse OOV crash in arms A and
C. The root TRIL-Nexus instructions apply. All historical 093/094/094R1/094R2/
095 files remain read-only.

- No hardcoding, no phrase-to-answer table, no external LLM.
- Translator remains advisory and never vetoes `request_access`, Frontier,
  evidence or native execution.
- Options D and E remain excluded.
- Replay reverse targets that contain legacy tokens outside the vocabulary and
  source are mapped to the existing `@unk` row during training only; study
  supervision remains strict. No runtime behavior is hardcoded.
- New outputs use fresh folders under `NEXUS-095R1/runs`; promotion remains
  `NONE`.
