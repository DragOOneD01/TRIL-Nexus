# NEXUS-153A — Plan for NEXUS-153B (real-language baseline/training precursor)

Status: proposal only; requires separate owner approval after 153A audit.

## 153B-0: zero-shot reality baseline (no training)

- Take the approved sealed real evaluation set (e.g., SVAMP if license/policy
  approved; or owner-chosen independent real set).
- Run frozen current system zero-shot (149FR1/150/151/slot + 152C extractor +
  152B justifier) as appropriate, without training or selecting on eval rows.
- Report honestly: correct, wrong, active/passive abstentions, evidence_need,
  per-subset accuracy; expect low/zero; no tuning to result.
- The exposed 50 GSM8K diagnostic is not used for choosing this run.

## 153B-1: independent real-language curriculum (only after approval)

- Source options:
  1. Owner-approved public non-GSM8K corpus (e.g., ASDiv if CC BY-NC terms
     acceptable and overlap with sealed eval is excluded; other licensed
     sources after audit);
  2. Human-authored/validated independent problems;
  3. Diverse independent multilingual/paraphrase generation validated by
     humans (not external LLM runtime/teacher).
- Build clean train/dev split disjoint from sealed real eval and GSM8K;
  record licenses/hashes/row provenance.
- Extend/retrain evidence extractor + program model on real-language corpus;
  keep justification layer J1-J8 and contrast/gap gates; do not use gold
  equations at runtime; no hidden symbolic solver; no external LLM.
- Bounded budget (GPU 6GB, fixed step cap, early stop dev only); fresh
  checkpoints/runs; all history read-only; promotion NONE pending audit.

## 153B-2: sealed evaluation and reporting

- Freeze model/selection first; then evaluate sealed real set once and report
  exact correct/wrong/abstentions; apply gates for integrity, discipline,
  retention, no leakage; no post-hoc fitting.
- If score remains 0, report honestly; only after robust independent real
  performance discuss official GSM8K test (remains sealed now).
