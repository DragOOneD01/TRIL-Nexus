# NEXUS-120 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared source, task oracle, native
VM synthesis, library learning, persistence check and owner command only; no
execution or training was performed by the coding agent.

## Files

| File | Responsibility |
|---|---|
| `tasks120.py` | frozen 8-task unary integer oracle with visible and holdout examples |
| `synth120.py` | typed expression grammar, native VM execution, search, library add/save/load |
| `run.py` | matched `no_library`/`library` arms, persistence verification, report/archive |
| `AGENTS.md`, `README.md`, `DESIGN.md` | scope, run command and design |

## Reused components

- `nexus015g.py` native formal VM (`VM`, `Selector`, AST format) read-only.
- Native `add` prelude AST supplied in isolated memory; `S` is built-in.
- No neural checkpoints or frozen neural weights are loaded by this version;
  previous NEXUS-115/116/118/119 artifacts remain untouched.

## Expected result to inspect

- `no_library`: can synthesize small tasks within size 5; expected to fail
  higher-size tasks such as `triple_plus_one`/`four_x`/`double_plus_three`.
- `library`: should reuse learned procedures (`learned_shift2`, `double`,
  `triple`, etc.) and solve those tasks with small expressions and fewer
  search nodes.
- Holdout examples are scored only after selection; persistence reload checks
  that the saved library reproduces visible and holdout behavior.

This is a bounded synthetic diagnostic; promotion remains `NONE`.
