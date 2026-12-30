# NEXUS-147D pre-registration (fixed before run)

T1: exam_accuracy >= 0.98; false_accept == 0; rule_baseline_accuracy <=
exam_accuracy - 0.05; internet_ablation_accuracy <= exam_accuracy - 0.15;
early stop respected if dev target reached; parameters <= 100000.
T2: per-class accuracy >= 0.85; false_aggregate == 0; native aggregate and
standard answers correct; exact train/exam text overlap == 0; early stop
respected if dev target reached; parameters <= 100000.
All metrics must be recomputable from persisted per-case records. Historical
integrity/native access/retention/HRL frozen gates must pass. PASS requires live
acquisition; snapshot replay is diagnostic only. Labels remain declared
synthetic trust policy (T1) and bounded template/natural-phrase behavior (T2).
