# NEXUS-099 — PARTIAL

Production promotion — none.
Parent — NEXUS-093 owner-run step 2048.
Model — compact 4-layer/dim-192 transformer transducer trained from scratch.
Corpus — NEXUS-099 large offline paraphrase corpus; dev and sealed exam unchanged from NEXUS-094R1.

| Integrated family | Raw greedy | Committed | Grounded | Total | False positives | Abstentions |
|---|---:|---:|---:|---:|---:|---:|
| social_open | 4 | 0 | 0 | 6 | 0 | 6 |
| social_ack | 6 | 1 | 1 | 6 | 0 | 5 |
| social_close | 5 | 1 | 1 | 6 | 0 | 5 |
| identity | 4 | 0 | 0 | 6 | 0 | 6 |
| competency | 4 | 0 | 0 | 6 | 0 | 6 |
| limitations | 5 | 3 | 0 | 6 | 0 | 3 |
| memory | 6 | 3 | 0 | 6 | 0 | 3 |
| correction | 0 | 0 | 0 | 6 | 0 | 6 |
| information | 3 | 1 | 0 | 6 | 0 | 5 |
| contrast | 4 | 2 | 2 | 6 | 0 | 4 |
| composed | 2 | 0 | 0 | 6 | 0 | 6 |
| ambiguous | 0 | 0 | 0 | 6 | 0 | 6 |
| inventory | 4 | 2 | 2 | 6 | 0 | 0 |
| dynamic_claim | 4 | 0 | 0 | 6 | 0 | 6 |

Integrated general grounded rate — 5.6%.
Gates — {'grounded': False, 'families': False, 'multi_frame': False, 'unseen_argument': False, 'dynamic': False, 'isolation': True, 'native_retention': True, 'linguistic_retention': False, 'semantic_false_positives': True, 'abstention': True}.
Calibration — {'threshold': 1.2009625993669033, 'width': 3}.
Human independent examination — unavailable.
