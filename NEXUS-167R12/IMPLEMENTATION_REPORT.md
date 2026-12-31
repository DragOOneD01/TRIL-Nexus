# NEXUS-167R12 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

Implement the bounded R12 discovery pilot approved after `NEXUS-168-AUDIT`,
with generator / selector / verifier separation, declared observable
primitives, fresh bounded transfer + paraphrase discovery + unknown-word
active evidence loop, mandatory controls/ablations, cold reload and retention
of the frozen L/W/P/C/S/R10/R11 Tier-1/2/3/4 chain. No external LLM, network,
training, neural encoder, external adapter, hidden solver or raw third-party
question text; promotion NONE.

## Files (all new, versioned; no earlier file edited)

- `hypothesis_runtime.py`: `DiscoveryRuntime`, `HypothesisGenerator`,
  `ObservableVerifier`, compatibility self-check selector, active
  `observe_acquire`, `retract`, `equivalent`, journal save/load, selfcheck.
  Generator enumerates injective role-position alignments over declared
  observable delta primitives (`lose`/`gain`/`object`/`quantity`); no target
  lexeme table or construction schema in runtime.
- `exams167r12.py`: synthetic public curriculum (3 primary transfer
  experiences + 3 paraphrase experiences + unknown/conflict observations and
  insufficient probes); sealed evaluator gold separate; fresh 52-query suite
  (main transfer 12, paraphrase equivalence 16, unknown-before 4, unknown-
  after 8, unknown-still 4, after-restore 4, insufficient 4) + protocol
  checks; floors; evaluator; selfcheck.
- `controls167r12.py`: hand-coded schema baseline, selection-only fixed
  candidate baseline, random/shuffled-state control, language-only control,
  role/experience/evidence causal ablations, selfcheck.
- `run.py`: frozen parent verification (including Tier-4 and 168-AUDIT
  recorded parent hashes), suite generation, frozen HRL Frontier selector
  setup and use, main discovery + paraphrase discovery, exams, unknown-word
  active evidence loop, conflict/retraction/restore, cold reload child without
  gold, controls/ablations, scaling metrics, frozen L/W/P/C/S/R10/R11
  Tier-1/2/3/4 retention/SHA-256 checks, lineage/core/checkpoints/access/
  retention gates, summary/REPORT/manifest/results.zip.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Acceptance

- Query floors: main transfer >=0.95; paraphrase >=0.95; unknown-before >=0.95;
  unknown-after >=0.90; unknown-still >=0.95; after-restore >=0.90;
  insufficient >=0.95; protocol checks all true.
- Disclosure/control gates: generic generator kind and enumeration counts
  reported; frozen HRL selector kind/calls/checkpoint hashes; hand-coded and
  selection-only baselines recorded separately; random/shuffled no commit;
  language-only no invented events + evidence_need; role ablations selective
  degradation; remove-all/remove-one experience ablation reported honestly;
  unknown-evidence ablation degrades; cold reload final-state predictions
  bit-identical; frozen artifacts/retention/integrity true; no training/LLM/
  network/raw text/semantic veto; promotion NONE.

## Limits

Controlled synthetic grounded mini-world only; generic role-position
alignment plus public-state verification and frozen HRL reachability; not
general natural-language grammar discovery or real-world semantics. Historical
Transformer 164B/166B reference is read-only on a different task; matched
comparison remains R169. Human semantic audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R12\run.py --out .\NEXUS-167R12\runs\r12-discovery-v1
```
