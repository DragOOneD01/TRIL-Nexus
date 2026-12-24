# First agent session — takeover v1

## Installation (owner)
Copy AGENTS.md to the actual TRIL-Nexus directory, and copy agent_handoff/ beside it. If those paths already contain files, DO NOT overwrite anything; preserve both and have the agent compare. These files are a handoff, not a new cognitive implementation. Existing source and run directories remain untouched.

## First task for coding agent — read-only
1. Read AGENTS.md and accompanying docs. Inspect repo and local Git status without editing existing code.
2. Inventory available NEXUS source versions, actual checkpoints, summaries, persisted journals and Academy/internet dependencies. Read relevant reports and distinguish validated core from language experiments.
3. Identify the exact best validated post-math IR3 integration, 021R1 competency and whether they can genuinely be reused together. Check 027/027R3 journal compatibility and 028 dependencies. Identify current latest version and any missing files/hash mismatches. Do not blindly choose R6 or 028.
4. Explain what native processing path supports communication now, and which behaviors are implemented vs demonstrated only by fixtures. Examine 028 for correctness, hardcoding, target leakage, parser veto and missing independent HLR path. No code change in this audit.
5. Give owner: actual baseline/version evidence, commands and paths for a real 028 run if possible, blocker list, and one recommended next version with a concise testable scope. No automatic retraining, fallback model or new version until owner accepts direction.

## Copy-paste prompt for initial coding agent
```
Read AGENTS.md and all files in agent_handoff/. Take over development of TRIL-Nexus. First perform the read-only local architecture and artifact audit described in START_HERE_v1.md. Identify the strongest validated integrated post-math baseline, retain all acquired competencies, verify complete checkpoint/source lineage and examine the actual latest 028 code. Distinguish verified facts from hypotheses and failed/partial experiments. Do not edit or overwrite any previous implementation or artifact; every change must use a NEW version, including every bugfix. No external runtime LLM and no hardcoded solutions. Return the audit, any blockers, and a single recommended next milestone with test criteria; wait for my approval before implementing that milestone.
```

## Task handover after approval
Use TASK_TEMPLATE_v1.md for each agreed task. Create a new task record under a new versioned path, never overwrite a prior record. A failed implementation may remain useful as evidence; do not make it the parent without proving competence/compatibility. The coding agent can directly execute approved work inside the local repo under these rules; it must not rely on this assistant's availability or prior chat context.
