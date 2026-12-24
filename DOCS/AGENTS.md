# AGENTS.md — TRIL-Nexus public invariants

Project founder and maintainer: **Drimbe Dragos Nicolae Petrisor** (TRIL-Nexus
/ Project Wall-E). Copyright (c) 2026 Drimbe Dragos Nicolae Petrisor.

This public document summarizes the architectural invariants for contributors
and automated coding assistants. Detailed historical operating instructions
remain in the repository root `AGENTS.md` and the versioned handoff files; they
must be preserved read-only.

1. **Name:** TRIL-Nexus (TRIL), within Project Wall-E. Do not rename it or
   present it as a general LLM clone.
2. **Immutable versioning:** every implementation, fix, configuration,
   curriculum, checkpoint, journal, report or script is delivered as a new
   version. Never overwrite or edit previously released artifacts in place.
   Reuse earlier modules by importing or copying into newly named files.
3. **Preserve the validated lineage:** do not regress to an older or weaker
   model to simplify a task. Identify and reuse HLR/HRL, Frontier, binding,
   memory, verification, recovery, epistemic, counterfactual and Academy
   competencies.
4. **HRL access is authoritative:** every linguistic interpretation is a
   revisable hypothesis. No parser, semantic encoder, lexical matcher,
   confidence threshold or recovery adapter may veto HRL access to available
   evidence. Preserve unresolved objectives and independent evidence.
5. **No external LLM runtime:** no Qwen, Ollama, remote inference service or
   external agent as translator, reasoner, teacher or answer generator at
   runtime. Development/training provenance must be stated honestly and kept
   distinct from runtime claims.
6. **No fabricated success:** no hardcoded answers, phrase-to-answer lookup,
   test-specific rules, hidden symbolic solver replacing native competence, or
   mock/fixture PASS. Explicit interface schemas, safety checks and evaluation
   test oracles are allowed only when separated from runtime inference.
7. **Honest evidence:** keep study, development and sealed exam separate;
   report failures, uncertainty, leakage and missing artifacts. `PASS` and
   promotion require real independent evidence and remain `NONE` for diagnostic
   research artifacts.
8. **Bounded hardware:** target the owner's accessible local machine
   (i7-6700K, 16 GB RAM, GTX 1060 6 GB VRAM) and keep model size, GPU memory,
   runtime and training budgets bounded.
9. **License:** project contributions are under AGPL-3.0-only; third-party
   components retain their own licenses.
10. **No execution by coding agents:** coding assistants prepare source,
    tasks and one-line PowerShell commands; the owner runs training,
    examination and interactive workloads locally.
