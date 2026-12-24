# NEXUS-100R1 — PARTIAL

Production promotion — none.
Parent — NEXUS-093 owner-run step 2048.
Model — factorized top-k parser (canonical skeleton + topic head + slot pointers).
Corpus — NEXUS-099 offline paraphrase study; dev and sealed exam unchanged from NEXUS-094R1.

| Integrated family | Raw greedy | Committed | Grounded | Total | False positives | Abstentions |
|---|---:|---:|---:|---:|---:|---:|
| social_open | 4 | 3 | 3 | 6 | 0 | 3 |
| social_ack | 6 | 4 | 4 | 6 | 0 | 2 |
| social_close | 4 | 3 | 3 | 6 | 0 | 3 |
| identity | 3 | 0 | 0 | 6 | 1 | 5 |
| competency | 5 | 1 | 0 | 6 | 0 | 5 |
| limitations | 5 | 4 | 0 | 6 | 1 | 1 |
| memory | 6 | 5 | 1 | 6 | 0 | 1 |
| correction | 0 | 0 | 0 | 6 | 2 | 4 |
| information | 4 | 1 | 1 | 6 | 0 | 5 |
| contrast | 4 | 4 | 3 | 6 | 1 | 1 |
| composed | 4 | 4 | 0 | 6 | 0 | 2 |
| ambiguous | 0 | 0 | 0 | 6 | 2 | 4 |
| inventory | 5 | 2 | 2 | 6 | 0 | 0 |
| dynamic_claim | 5 | 2 | 0 | 6 | 0 | 4 |

Integrated general grounded rate — 20.8%.
Gates — {'grounded': False, 'families': False, 'multi_frame': False, 'unseen_argument': False, 'dynamic': False, 'isolation': True, 'native_retention': True, 'linguistic_retention': False, 'semantic_false_positives': False, 'abstention': False}.
Calibration — {'threshold': 2.0781030133366585, 'width': 8}.
Top-k coverage — {'total': 72, 'oracle_at_k': {'1': 50, '4': 57, '8': 58, '12': 58, '16': 58}, 'top_k': 8}.
Human independent examination — unavailable.
