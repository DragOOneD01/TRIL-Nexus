# NEXUS-146R3 design — first-contact repair

## Diagnosis of NEXUS-146R2 first_contact failure

Observed transcript:

1. `Hellom I am Dragos, your creator. Who am I? And what can you say about
   you?` -> refused as `unsupported question form`; extractor notes show
   unrecognized sentences. Correct fail-closed behavior for the narrow template
   parser, but not a real first-contact interface.
2. `I have 10 boxes and 10 pinguins. How many items I have in total?` ->
   `no world facts for owner 'in'`; custom parser only accepts
   `<owner> has <number> <color> <item>` and known corpus vocabulary; it cannot
   parse first-person `I`, omitted colors, or unfamiliar item names.

The deeper design mistake: R2 `first_contact.py` reused only the narrow
NEXUS-136R4 direct-frozen concept model and did not reuse the already validated
historical NEXUS-090R4 open-vocabulary dialogue stack, which exists precisely
for first-person inventory claims, unpredictable item names, corrections,
definitions, contextual questions and persistent sessions.

## R3 approach

`NEXUS-146R3/first_contact.py` is a thin versioned live wrapper that:

- loads `NEXUS-090R4/run.py` read-only via importlib and calls `verify()`;
- hashes the frozen checkpoint `NEXUS-090R1/runs/train-.../recovery-032.pt`
  against the manifest before and after the session;
- calls `setup(device)` and `dialogue090r4.Dialogue(core, base, out)`;
- passes raw user text unchanged to `Dialogue.speak(text)` (no parser veto, no
  hidden rewrite, no external LLM, no hardcoded answers);
- prints the Dialogue response; optional `--verbose` prints compact JSON;
- writes its own `transcript.jsonl`, `summary.json`, `LIVE_REPORT.md` next to
  the Dialogue session snapshots and `conversation.jsonl`;
- checks `core.unchanged()` at start and end;
- reports taxonomy: `capability_result=NOT_RUN` (exploratory live, not a sealed
  exam), `provenance_status=VERIFIED` if manifest/checkpoint/core integrity
  pass, `promotion=NONE`.

Commands `/help`, `/examples`, `/state` (verified world, turn, folder),
`/about` (harness metadata only), `/quit`.

## What is intentionally not faked

- Identity/self-model: no component in the validated lineage provides a learned
  self or speaker identity. R3 does not add a phrase-to-answer lookup for
  `Who am I?`; `/about` is transparent harness metadata, not cognition.
- Cross-item aggregate counts (`how many items in total` across different item
  types): the validated operation schema queries by item/attribute/owner; there
  is no aggregate-items operation. R3 leaves such input unresolved with the
  Dialogue explanation rather than adding a hidden symbolic solver. Per-item
  queries and same-item attribute sums remain the supported route.
- Any statement outside the validated conversational grammar stays unresolved;
  no fabricated answer.

## Guardrails

- Historical stack and checkpoints read-only; no training; no external LLM;
  no internet; no hardcoded answer lookup; HRL/Frontier remains authority.
- New outputs only under `NEXUS-146R3/runs/` in a fresh folder.
- `promotion=NONE`; human semantic audit pending.
