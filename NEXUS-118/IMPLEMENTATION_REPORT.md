# NEXUS-118 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared source, probes and the owner
command only; no training, evaluation or checkpoint modification was performed
by the coding agent.

## Reuse

- Frozen NEXUS-115 parse checkpoint and NEXUS-116R1 composed checkpoint.
- `Factor115` / `encode_parse115` baseline from NEXUS-115.
- `study091r4.setup` for device/core integrity and `core.unchanged()`.
- NEXUS-115 open-lexeme probes (`probes115.py`) as frozen OOV-predicate
  retention checks.
- External Phase-3 finding as research context; no external code copied.

## Changes

1. `dynamic118.py`: three inference-time variants with mask proposal and
   parse-with-encoder reproduction. `hybrid_structural` preserves the predicate
   position using template-derived function words and quantity/numeric anchors,
   avoiding a hardcoded verb/entity list.
2. `probes118.py`: 51 frozen diagnostic cases across seen retention, unseen
   entities, unseen entities with OOV predicates, unseen inflection and existing
   open-lexeme probes.
3. `run.py`: owner entry point; sidecar-verified frozen checkpoint loading;
   aggregate and per-category scoring; diagnostic gates; report and archive.
   No training or weight update.

## Expected limitations

- The structural mask proposer is domain-grammar-specific and assumes the
  frozen Semantic Contract v2 template shapes; it is not general open-domain
  tokenization.
- Unseen entities are bound by identity/position, not by semantic meaning.
- No parser abstention/negative-control mechanism is introduced by this
  version.
- Synthetic probes are diagnostic; promotion remains `NONE`.
