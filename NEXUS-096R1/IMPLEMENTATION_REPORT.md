# NEXUS-096R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training, examination
or any functional Python command. The owner runs the command in `README.md`.

## Fix

`rerank096.generate_candidates` in NEXUS-096 set:

```python
literals_present = bool(frames) and all(
    literal(word) and word in source for word in flatten(frames))
```

Because frame tags such as `@contact` and `@ask` are not literals, this was
always false. NEXUS-096R1 corrects it to check only literal arguments:

```python
literals_present = bool(frames) and all(
    (not literal(word)) or word in source for word in flatten(frames))
```

The corrected generator is used both by training group construction and by the
reranker wrapper. Base model, features, threshold logic and sealed examination
are otherwise unchanged. Historical 093/094/094R1/094R2/095/095R1/096 sources
are pinned read-only.
