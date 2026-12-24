# NEXUS-102R2 — PARTIAL

Production promotion — none.
Base hypothesis generator — frozen NEXUS-100R1 factorized top-k parser (read-only).
Reranker — study-trained listwise model over parse/support/conflict/grounding/realization features.

| Integrated family | Raw greedy | Committed | Grounded | Total | False positives | Abstentions |
|---|---:|---:|---:|---:|---:|---:|
| social_open | 4 | 4 | 4 | 6 | 0 | 2 |
| social_ack | 6 | 4 | 4 | 6 | 0 | 2 |
| social_close | 4 | 4 | 4 | 6 | 0 | 2 |
| identity | 3 | 0 | 0 | 6 | 0 | 6 |
| competency | 5 | 1 | 0 | 6 | 0 | 5 |
| limitations | 5 | 2 | 0 | 6 | 1 | 3 |
| memory | 6 | 3 | 0 | 6 | 0 | 3 |
| correction | 0 | 0 | 0 | 6 | 0 | 6 |
| information | 4 | 1 | 0 | 6 | 0 | 5 |
| contrast | 4 | 3 | 2 | 6 | 1 | 2 |
| composed | 4 | 0 | 0 | 6 | 0 | 6 |
| ambiguous | 0 | 0 | 0 | 6 | 1 | 5 |
| inventory | 5 | 2 | 2 | 6 | 0 | 0 |
| dynamic_claim | 5 | 1 | 0 | 6 | 0 | 5 |

Integrated general grounded rate — 19.4%.
Gates — {'grounded': False, 'families': False, 'multi_frame': False, 'unseen_argument': False, 'dynamic': False, 'isolation': True, 'native_retention': True, 'linguistic_retention': False, 'semantic_false_positives': False, 'abstention': False}.
Calibration — {'threshold': -6.843066215515137, 'width': 8}.
Human independent examination — unavailable.
