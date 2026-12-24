# NEXUS-116

Conservative mutual parser/reverse learning. Root TRIL-Nexus instructions apply.

- NEXUS-115 and earlier artifacts remain read-only. Initial active model and frozen anchor parser are loaded from the NEXUS-115 chosen checkpoints.
- Study is reused read-only; fresh dev/exam surfaces exclude study and prior NEXUS-115 prepared surfaces; held-out combination remains `(@statement, @containment, @there_in, @negative)`.
- Mutual cycle: active reverse proposes study-frame paraphrases; frozen NEXUS-115 anchor parser accepts only semantic-exact, frame-faithful (<=2) and near-top (gap <=1.0) candidates; accepted pairs train both active parser and reverse.
- No dev/exam target is used in training; semantic labels are study gold labels only.
- No external LLM, no binary abstain head; 128x2; frozen core checked unchanged; promotion remains `NONE`.
- New outputs use fresh folders under `NEXUS-116/runs`.
