# NEXUS-005R validation

CPU, PyTorch 2.10.0+cpu; no CUDA in authoring container.
- Full-width audit: 18,335,776 parameters in each of 3 arms; finite forward and gradients. Not a learning test.
- Seven new unit/integration tests: identical model parameter counts/causality, fact/prompt split and answer checks, deterministic replay, per-family mastery and retention gate, exact CPU resume, two-gate promotion, self-generated candidate probe accounting.
- Promotion and deterministic rejection/resume integration tests override the gate deliberately for mechanism coverage; not a mastery claim.
- Real small CPU run (width 64, 16 updates/arm, gate every 8): all three stopped at copy as intended, 0/16 Dev at both gates; all exams and report generated. This short run does not estimate target model learning.
- Earlier source files preserved byte-for-byte; full previous 004/005 regression suite included.
- No real CUDA learning run performed; no claim that any lesson is mastered or that FP32 solves the bottleneck.
