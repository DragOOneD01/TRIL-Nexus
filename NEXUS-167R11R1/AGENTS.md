# NEXUS-167R11R1

Fresh fix for NEXUS-167R11 `NameError: name 'subprocess' is not defined` in
`_run_cold_child`. Root TRIL-Nexus instructions apply; all earlier versions/
runs/artifacts read-only; no earlier file edited.

- Root cause: `NEXUS-167R11/run.py` used `subprocess.run` in the cold-reload
  child launch but omitted `import subprocess`; error occurred after all Tier-1
  lexicon/exam/baseline work, at child launch.
- R11R1 `run.py` wrapper reads `NEXUS-167R11/run.py` read-only, injects
  `import subprocess` exactly once in memory, switches HERE/VERSION to
  R11R1, and delegates to main; local `tier1_runtime`/`exams167r11` resolve
  read-only from NEXUS-167R11; works for both main and `--mode infer` child.
- No changes to Tier-1 curriculum, 100-concept lexicon, exams, baseline
  comparison, scaling metrics, Transformer reference, retention or limits.
- Fresh outputs under `NEXUS-167R11R1/runs`; status/capability/provenance/
  promotion semantics unchanged; `promotion=NONE`.
