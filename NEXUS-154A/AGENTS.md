# NEXUS-154A

Head-to-head comparison pilot: pre-René method (frozen NEXUS-151 synthetic
slot-program method) vs current method (frozen NEXUS-153CR3R1 real-corpus
checkpoint if its run exists). Root TRIL-Nexus instructions apply; all earlier
versions/runs/checkpoints read-only.

- Pre-René arm: frozen `NEXUS-151/runs/slot-v1/models/slot151.pt` verified SHA
  `fee0a1...`; original 151 synthetic covered signatures loaded read-only from
  `NEXUS-151/runs/slot-v1/summary.json`; no evidence-graph/J1-J8 layer, no
  real-corpus training. This is exactly our method before the René review /
  152A semantic-grounding pivot.
- Current arm: frozen `NEXUS-153CR3R1` checkpoint auto-detected under
  `NEXUS-153CR3R1/runs/*/models/real153cr3.pt` or supplied via
  `--current-ckpt`; if absent, reported honestly as unavailable and the
  comparison stays incomplete.
- Both arms evaluated on the SAME new salted split (`salt=NEXUS-153CR3`,
  train/dev/sealed_eval from approved ASDiv/MAWPS source corpus in SVAMP
  checkout), exposed-50 diagnostic regression, and SVAMP observed regression.
  Same runtime slot/planner/verification and same dev-only safety calibration
  (`wrong <= correct`, fallback abstain-all). Pre arm also reports metrics at
  its original threshold 0.8.
- No training/optimization/weight updates; no SVAMP challenge training; no
  GSM8K training/test access; official GSM8K test sealed; exposed-50 excluded
  from training and only regression; no raw third-party text in artifacts; no
  external LLM; `--license-ack` required; `promotion = NONE`.
- New outputs under `NEXUS-154A/runs`.
