# NEXUS-012R — External Data Recovery (v0.12.1)

Purpose: complete the blocked real-geography examination from NEXUS-012 without lowering data integrity requirements. No training, network expansion or checkpoint changes. The prior 012 controlled-document exam remains unchanged and is not rerun here.

## Policy

- Retain the original bytes and SHA256. Strict original import remains a comparison arm.
- Parse four-column TSV and continuation rows. Invalid structure or unidentifiable codes abort the whole import. GEOID is the identity; textual labels are observations, not proof of identity.
- Quarantine identifiers with missing/conflicting names or asymmetric adjacency (both endpoints). Record all observed labels and line numbers and all removed edges. No majority vote, guessed corrections or added edges.
- Reject recovery if >1% of nodes or >2% of directed edges are excluded, or no usable graph remains. These are engineering limits chosen for the experiment, not statistical guarantees.
- Accept only explicit induced subgraphs (<=16 GEOIDs) entirely within the recovered graph. A query whose original scope contains a quarantined or unknown node abstains, even if its endpoints are clean. Never silently shrink a requested scope or infer nationwide unreachability.
- Two graph samplings, 6 subgraphs each, 24 ordered pairs per graph, two relation orders and 3 inference configurations: 1,728 predictions. Samples can overlap between seeds. Each full-budget mode must achieve >=95% with zero wrong answers; limited mode must have zero wrong answers. Scope checks must all pass. BFS only scores predictions after inference.
- No learning takes place: recovery is a deterministic data admission policy; the frozen HLR, Frontier and controller perform reasoning on admitted facts. Scope audit covers deliberately rejected queries, not a trained classifier. Cannot recover answers that actually require missing evidence.

## PowerShell (from TRIL-Nexus)

```powershell
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py -m unittest discover -s tests -p test_nexus012r.py -v
& $py .\nexus012r.py --audit-only --snapshot .\runs\NEXUS-012\county_adjacency2010.txt --run .\runs\NEXUS-012R-AUDIT
& $py .\nexus012r.py --device cuda --snapshot .\runs\NEXUS-012\county_adjacency2010.txt --run .\runs\NEXUS-012R
& $py .\nexus012r.py --device cuda --live --run .\runs\NEXUS-012R-LIVE
```

Each output directory must be new. Snapshot mode tests the previously downloaded bytes, not a new internet connection. If the file is absent, extract it from the 012 report ZIP or use the explicitly authorized live command. Live retains the original fixed HTTPS gateway. No resume. Four original cognitive checkpoints must match 009's hashes; parser 011 is not needed for the structured TSV exam. Report includes raw input, provenance, strict result, recovery audit, scope decisions, predictions, summary and source hashes.
