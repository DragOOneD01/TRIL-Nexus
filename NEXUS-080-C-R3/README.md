# NEXUS-080-C-R3 — startup wiring correction

Both reported R2 commands stopped in Cognitive.run while forming a cache key. The module used ir3.ident without importing nexus015ir3. R3 explicitly imports it and uses the standard json import for the key serialization. The standalone grader also resolves repository modules before loading the curriculum so its subprocess does not depend on the parent's Python import path.

The learning and native cognition experiment is otherwise the R2 methodology. R3 writes a new run namespace and emits R3-labelled candidate checkpoints. The R2 implementation and run artifacts remain intact.

## Owner-run commands

Paired cognitive baseline

```powershell
..venv-neuralScriptspython.exe -B .NEXUS-080-C-R3un.py --device cuda --mode baseline
```

Bounded pilot and historical retention

```powershell
..venv-neuralScriptspython.exe -B .NEXUS-080-C-R3un.py --device cuda --mode pilot --updates 512 --retention
```

Fresh independent exam

```powershell
..venv-neuralScriptspython.exe -B .NEXUS-080-C-R3un.py --device cuda --mode independent --candidate (Read-Host 'Calea checkpointului R3 .pt') --accept-file (Read-Host 'Calea examenului independent JSONL')
```

## Verification

All six Python files were parsed and checked for undefined global references. No CUDA evaluation, training or retention replay was run. See the R2 research plan and learning audit for the experimental methodology.
