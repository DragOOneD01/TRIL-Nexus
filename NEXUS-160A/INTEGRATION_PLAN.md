# NEXUS-160A integration plan (design only; no implementation yet)

Goal: recover the pre-seq2seq cognitive architecture that produced 100% on the
136R4 formal-inventory cold exam and the 144B/145B/146 frozen HRL/VM loop, and
adapt it to math word problems without pretending that synthetic formal
inventory equals SVAMP/GSM8K.

## Facts from repository audit (160A reads them)

- `Factor136` (136R3 + 136R4): word-token `TransformerEncoder` + concept memory
  prototype bank + pointer queries for action/item/attribute/owner/quantity +
  optional `HRLAdapter`; encoder-only, no decoder, small bounded
  formal-inventory curriculum.
- 136R4 cold exam 32/32 and 100% objective exact / answer correct on all four
  arms (`concept_first/direct x frozen/trainable`), each 2048 updates.
- 144B/145B-R1/146R2 reuse `direct-frozen/step-2048.pt`
  (`32540e9f...`) with frozen HRL contract planner/Frontier + native VM +
  lexical memory/cold reload; 144B is DIAGNOSTIC (no training, gates true,
  evidence queries 1/2 with retracted refused/retained correct, memory 3/3
  before/after); 145B-R1/146R2 are PASS/VERIFIED.
- 149C/149FR1/150/151 and all later 155/158/159 replaced this with
  encoder-decoder seq2seq (CharMathSeq2Seq); 151A audit proved historical
  HRL/Frontier/binding/memory/epistemic were not in that answer path.
- 158A/159A plateau: train exact 97-98% vs dev ~68-70%; SVAMP ~12% exact;
  capacity small vs large made little difference; lex surface augment +3% dev.

## Integration phases (future versions, separate owner approval)

### Phase 0 — audit + frozen baselines (160A)
- Static inventory, hashes, checkpoint sidecars, architecture contrast;
  no training/inference. Done by this script.

### Phase 1 — math concept/role interface (proposed 161A, design/curriculum only)
- Define transparent math roles as concepts for ConceptMemory/pointer queries:
  quantity roles (initial/change/group/per-group/whole/part/remainder/
  distractor), operation roles (`add/sub/mul/div/frac_of`), goal roles
  (total/remaining/per-group/difference), entity/item references.
- Reuse transparent `quantities151.extract_quantities`, `slot_runtime151`
  structural verification and native VM/planner150; no parser veto.
- Build a **bounded formal math curriculum** first (structured spec/role
  graphs like 152B/156A, but with quantities+operations as public evidence) to
  test whether Factor136-style pointer concept architecture learns math roles
  and composes programs; report separately from raw-language evaluation.
- Also mine real teacher-language distribution from approved ASDiv/MAWPS train
  only (audit158a approach: OOV/structural coverage); SVAMP observed
  diagnostic only, never training/selection; official GSM8K test sealed.

### Phase 2 — HRL-planned native math loop (proposed 162A)
- Use 144B/145B/146 pattern: retrieval/lexical memory -> candidate hypotheses
  -> HRL contract planner -> FrozenFrontierEngine selection/reconciliation ->
  native VM/stepwise planner execution/verification -> active abstention with
  `evidence_need` -> persistent journal + cold reload.
- Model output is advisory/proposal only; semantic/native verification remains
  authority. Track attribution separately: external harness vs model vs HRL
  vs native core; do not claim native autonomy where 144A identified harness
  gaps.
- Measure HRL/Frontier benefit vs BFS/random/complete controls; Frontier is
  capped at 16 nodes and was BFS-dominated on reachability (152A/René review).

### Phase 3 — real-language interface (only after Phase 1-2 evidence)
- Train/adapt the concept-grounded encoder (or a small isolated extractor) on
  real teacher-language surface annotations derived from approved real train
  data; keep structured-spec and raw-language metrics separate.
- If real-language grounding stays weak, report honestly and do not promote;
  avoid returning to generic char/token seq2seq program generation unless
  evidence supports it.

## Acceptance / rejection for future pilots
- Must show retained historical competence (native access 11/11, retention
  match, lineage checkpoints unchanged) and zero false accepts on discipline/
  contrast/gap probes.
- Must report separate metrics: formal/structured spec vs raw real language;
  correct/wrong/active abstentions; evidence_need; cold reload; attribution.
- No training on SVAMP/GSM8K; official GSM8K test sealed; no external LLM or
  hidden runtime solver; `promotion = NONE` pending human semantic audit.

## Known risks (must not be hidden)
- 136R4's 100% is on small synthetic formal inventory, not arithmetic word
  problems; transfer is unproven.
- 144A inventory: hypothesis generation/enumeration in 144B/145B was external
  Python harness; native hypothesis induction/revision not demonstrated;
  lexical memory is harness JSON.
- 152A/René review: Frontier reachability dominated by BFS, 16-node cap;
  external cvc5/Stitch are symbolic synthesis tools from formal specs, not
  natural-language grounding.
- Data bottleneck seen in 158/159: ~2k real examples gave ~70% dev and ~12%
  SVAMP exact; architecture change alone may not remove the need for more
  varied real teacher data.
