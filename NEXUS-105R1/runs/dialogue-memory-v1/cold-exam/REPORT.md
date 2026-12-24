# NEXUS-105R1 — PARTIAL

Production promotion — none.
Base parser — frozen NEXUS-100R1 factorized top-k parser (read-only).
Language faculty stage B — plan-context + dialogue-history memory (no transformer growth).

| Integrated family | Raw greedy | Committed | Grounded | Total | False positives | Abstentions |
|---|---:|---:|---:|---:|---:|---:|
| social_open | 4 | 3 | 3 | 6 | 0 | 3 |
| social_ack | 6 | 4 | 4 | 6 | 0 | 2 |
| social_close | 4 | 3 | 3 | 6 | 0 | 3 |
| identity | 3 | 0 | 0 | 6 | 1 | 5 |
| competency | 5 | 1 | 0 | 6 | 0 | 5 |
| limitations | 5 | 4 | 0 | 6 | 1 | 1 |
| memory | 6 | 5 | 0 | 6 | 0 | 1 |
| correction | 0 | 0 | 0 | 6 | 2 | 4 |
| information | 4 | 1 | 0 | 6 | 0 | 5 |
| contrast | 4 | 4 | 3 | 6 | 1 | 1 |
| composed | 4 | 4 | 0 | 6 | 0 | 2 |
| ambiguous | 0 | 0 | 0 | 6 | 2 | 4 |
| inventory | 5 | 2 | 2 | 6 | 0 | 0 |
| dynamic_claim | 5 | 2 | 0 | 6 | 0 | 4 |

Integrated general grounded rate — 18.1%.
Gates — {'grounded': False, 'families': False, 'multi_frame': False, 'unseen_argument': False, 'dynamic': False, 'isolation': True, 'native_retention': True, 'linguistic_retention': False, 'semantic_false_positives': False, 'abstention': False}.
Calibration — {'threshold': 2.0781030133366585, 'width': 8}.
Human independent examination — unavailable.
