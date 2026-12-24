# NEXUS-013A v0.13.0 — Bounded Autonomous Knowledge Acquisition

First controlled live acquisition experiment. No new parameters or training. The frozen NEXUS-009 core, frontier head and adaptive controller are used; the historical verifier is loaded and hash-checked with the core but is not called by this graph task. R3/R5/R6 evidence and investigation policies are **not** used to score real-world claims: their synthetic calibrations and witness schemas have not been validated on these sources. No broad web search, arbitrary URL fetching, natural-language web parsing, or promotion of weights.

## Sources and provenance
- https://github.com/mledoze/countries (JSON, `cca2`, `cca3`, `borders`), https://mledoze.github.io/countries/
- https://github.com/geodatasource/country-borders (CSV, `country_code,country_name,country_border_code,country_border_name`), https://www.geodatasource.com/resources/tutorials/what-is-the-country-borders-data/
- Both downloads use fixed public raw.githubusercontent.com paths. Distinct publishers do not establish independent upstream provenance. No claim of certified truth. Preserve publisher attribution and review source licenses before redistributing snapshots. Source snapshots are downloaded by the user, not embedded in this release.
- SHA256 detects changes relative to a recorded manifest, not publisher identity beyond TLS or a maliciously rewritten entire manifest. Replay is local and cannot establish fresh retrieval or signed provenance.

## Policy
A deterministic catalog controller requests another authorized source when uncertainty remains, maximum 2 requests per run, with reuse across questions. The source order is fixed; this is bounded acquisition, not learned web navigation. For each undirected pair, each publisher must supply reciprocal rows for a positive claim and covered endpoint rows with neither direction for a negative claim. Both publishers must agree to accept presence/absence within the selected scope. Conflicts, missing rows and nonreciprocal rows remain unknown. Unknown never becomes absent. Inference considers two extreme graphs: confirmed edges only and confirmed plus all unknown edges. For unweighted shortest-path distance, monotonicity means equal exact distances at both extremes imply the same distance in all intermediate graphs, conditional on correct accepted facts and correct solver outputs. If the neural outputs disagree or abstain, abstain; when no pair is resolved, do not invoke the neural solver. Empty graphs use the trivial structural result; other graphs use frozen neural reasoning. No conventional BFS fallback in live inference.

Memory stores raw snapshots, timestamps, ETag/Last-Modified if supplied, hashes, parsed claims and source record locations. It is reloaded and compared with raw snapshots before inference. Separate run directories preserve historical versions; no automatic overwrite or training. This is a persistent evidence ledger, not the learned semantic memory of a future stage.

## Exam
Three fixed scopes (12, 9, 8 countries; mixed scope deliberately spans continents). All 130 unordered nonidentical pairs per scenario. Answers are number of land-border edges **within the selected induced scope**, not road distance, political advice or unrestricted real-world travel feasibility. Curated reference is separate and loaded after predictions are written; labels are human-curated limited-scope geography, not an independently downloaded certified oracle. Five scenarios: normal; reciprocal flip AT–DE in one publisher; missing AT coverage in one publisher; no evidence; only one publisher. The last four are offline interventions on downloaded data, not assertions about real publisher quality. 650 decisions; up to 780 extreme-graph predictions in the three evidence-bearing scenarios. Shared snapshots and scopes mean the decisions are correlated, not 650 independent knowledge questions. The flip is a disagreement stress, not necessarily a false statement unless the original pair matches reference.

Pass (live only): both sources parsed; >=95% correct normal; zero wrong across scenarios; >=99% bound-graph solver accuracy in each applicable scenario; no/single source always abstain; >=50% correct in each recovery scenario; reachable and unreachable normal cases; budget respected; memory roundtrip; original model hashes unchanged. Fixture diagnostic cannot pass live. Replay has a separate replay_pass flag and cannot establish live access.

## PowerShell (from TRIL-Nexus root)
```
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py -m unittest discover -s tests -p test_nexus013a.py -v
& $py .\nexus013a.py --device cuda --audit-only
& $py .\nexus013a.py --device cuda --live --run .\runs\NEXUS-013A
& $py .\nexus013a.py --device cuda --replay-from .\runs\NEXUS-013A --run .\runs\NEXUS-013A-REPLAY
& $py .\nexus013a.py --device cuda --replay-from .\runs\NEXUS-013A --ask central_europe AT RO --run .\runs\NEXUS-013A-ASK
```
Each --run must be a new directory. No resume. Live reports NEXUS-013A_report_*.zip in runs. Ask mode writes answer.json rather than exam report, without reading reference labels. Endpoint codes must be within scope. See SCOPES in nexus013a.py. For no-network technical diagnostic: `--fixture --small --oracle-worlds --device cpu` (uses synthetic source data and exact solver, never live PASS). The four original NEXUS-009 checkpoint paths and hashes are enforced for live/replay. Audit-only instantiates random full-width architecture and performs no network request.
