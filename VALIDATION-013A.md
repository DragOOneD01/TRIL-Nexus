# Validation NEXUS-013A

- 16 new unit tests passed (including catalog allowlist, schema rejection, missing data, asymmetry, contradiction, budgets, failure without synthetic substitution, tampered replay, question filtering).
- 76 historical focused tests (012 through 012R6) passed in 4.217 s. Full earlier regression not run.
- CPU full-width 1024 audit PASS (random weights; no network).
- CPU small random-weight complete fixture run produced 650 decisions and correctly failed cognitive checks. No learned checkpoints from user available here.
- CPU exact-solver synthetic fixture run: normal 130/130, flip 119/130, missing 57/130, no/single source 130/130 abstentions each; zero incorrect answers; 780/780 extreme-graph predictions exact by construction. The missing case failed the preregistered 50% coverage requirement; 57/130 is not a pass. No threshold relaxed after diagnostic. Fixture differs from geography and cannot establish actual model accuracy.
- CPU exact-solver single question fixture produced answer.json (diagnostic, not real geography).
- Direct live download not tested successfully: DNS resolution of raw.githubusercontent.com failed in container. Public schema documentation consulted. Neither live full-data parse nor actual CUDA inference is validated. Replay tamper rejection tested, full real replay pending. Source host availability and upstream schema may change.
- Four frozen checkpoint hashes checked by existing loader during live/replay; final verification repeats hashes. No new checkpoints or parameter training.
