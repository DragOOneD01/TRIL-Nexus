# Historical Archive and Version Index

Project founder and maintainer: **Drimbe Dragos Nicolae Petrisor**
(TRIL-Nexus / Project Wall-E). Copyright (c) 2026 Drimbe Dragos Nicolae
Petrisor.

**Status:** documentation index only. This file does not move, rename or edit
any historical implementation, checkpoint, run artifact or manifest.

## Evaluation taxonomy (applies going forward)

New evaluations keep two orthogonal fields separate, as defined in
`DOCS/docs/EVALUATION_TAXONOMY.md`:

- `capability_result`: `PASS` / `PARTIAL` / `FAIL` / `BLOCKED` / `NOT_RUN` /
  `UNKNOWN`;
- `provenance_status`: `VERIFIED` / `UNKNOWN` / `MISMATCH`.

`UNKNOWN` means the capability may exist while the evidence/provenance chain
is unresolved; it is not reported as `FAIL`, and it is distinct from `BLOCKED`
(evaluation could not execute). If provenance is `UNKNOWN` or `MISMATCH`, the
result is non-promotable until resolved. `promotion` remains a separate gate.
Historical reports keep their original labels; the taxonomy is applied to new
entries and analyses from 2026-12-30 onward.

## Preservation rule

TRIL-Nexus uses a flat, immutable version layout:

- version implementations live in their original `NEXUS-###` / `NEXUS-###R#`
  directories;
- historical runs, prepared splits, checkpoints, journals, seals and reports
  remain under their original `runs/` paths;
- scripts, manifests and integrity gates reference those exact relative paths;
- moving old directories into an `Archive/` folder would break imports,
  integrity checks, pinned external evaluations and historical provenance.

The Git history, tagged commits and GitHub releases are the actual archive.
This document is the human-readable index of that history. Older README labels
may say `IMPLEMENTED_NOT_RUN` even when a completed `runs/` report exists; the
run artifacts and reports take precedence when documenting what was actually
executed.

## Current snapshot

| Area | Current reference | Status / note |
|---|---|---|
| Public provenance | commit `9f7b6c44c44ffafa1aca1590526f924d7aa84767` | CRLF bytes restored for six historical artifacts; fresh-clone hashes independently confirmed; provenance issue resolved |
| Public dependency hygiene | separate tracking item | `spacy`/`transformers` legacy import-chain issue reported by the independent evaluation; Engine-078 itself does not instantiate external pretrained models |
| Validated language baseline | NEXUS-116R1 / NEXUS-116R2R1 | strict faithful 110/160; novel 7/8; schema oracle 159/160; 20/20 contrasts; promotion `NONE` |
| Latest exploratory category line | NEXUS-117R1 | mixed diagnostic result; promotion `NONE` |
| Latest failed category revision | NEXUS-117R2 | regression vs R1; preserved as failure evidence; promotion `NONE` |
| OOV entity/OOV predicate language interface | NEXUS-118R1 | hybrid structural parse 47/51 (NEXUS-115) and 46/51 (NEXUS-116R1); unseen entities 15/15; unseen entities + OOV predicates 8/8 and 7/8; seen retention 13/13; promotion `NONE` |
| Continual language acquisition | NEXUS-119 | new_only and replay both selected step 0 (no real updated checkpoint); frozen baseline retained; diagnostic only; promotion `NONE` |
| Bounded synthesis and procedure-library line | NEXUS-120 / NEXUS-121 / NEXUS-122 / NEXUS-123 | no-library 5/8 vs library 8/8 on 8 tasks; order effects at 8 and 16 tasks; deferred recovery sweeps bring all 7 orders to 16/16 using accumulated library; persistence verified; no neural weights; promotion `NONE` |
| Evidence-grounded intermediate competency discovery | NEXUS-124 | unique intermediate procedure discovered for `fourteen_x` with ablation utility and transfer to `twelve_x`; ambiguous `ten_x` and unsolvable `square`/`twenty_x` abstain; isolated symbolic over native 015G VM; promotion `NONE` |
| HRL Frontier-mediated competency selection architecture | NEXUS-125 / NEXUS-126 / NEXUS-127 / NEXUS-128 | frozen HRL Frontier (`FrozenFrontierEngine`, R7/R006) predicts reachability over evidence/relation graphs and selects intermediate procedures; NEXUS-126 removes Python utility ranking/path encoding; NEXUS-127 multi-hop common-anchor graph; NEXUS-128 candidate-local anchors/goals; ties/no reachable -> no commitment with no Python fallback; fresh transfer suites audited; promotion `NONE` |
| Concept-grounded language reference | NEXUS-136R4 direct-frozen step-2048 | four arms x 2048 updates; cold held-out seen-concept exam 96/96 (saturated); direct-frozen best on harder diagnostics NEXUS-137/138; promotion `NONE` |
| Latest contextual binding/library line | NEXUS-139R1 / NEXUS-140 | explicit definition binding 6/6 and 12/12 held-out/cold reload; noisy/multi-definition 16/16, negatives 7/7 fail-closed, chains 16/16, compositions 12/12, 32 aliases; promotion `NONE` |
| Latest consequence-induction line | NEXUS-141 / NEXUS-142R2 / NEXUS-143R1 | effect-class induction; progressive confirmation/narrowing/retraction; attribute/item unique resolution; attribution audit explicit (external hypothesis enumeration, HRL planner scheduling, native VM verification); promotion `NONE` |
| Revision of 128 HRL selection | NEXUS-128R1/R2/R3 | candidate-local HRL Frontier selection reproduces external baseline on all 20 progressive stages (290 calls, frozen config); action/attr queries pass; promotion `NONE` |
| Latest autonomous-hypothesis inventory/loop | NEXUS-144A / NEXUS-144B | 144A read-only inventory of 42 mechanisms and gaps; 144B retrieval-driven hypotheses from public observation worlds + HRL planner (84 calls) + HRL Frontier selection (78 calls) + persistent memory/cold reload, all gates pass; capability_result `PASS` (diagnostic scope), provenance_status `VERIFIED`, promotion `NONE` |
| Independent audit tooling | NEXUS-116R2R2 / R3 / R4 / R5 | binary pilot, two-axis owner self-audit, clean external-reviewer server and offline reviewer archive; no automatic labels |
| External evaluation reference | `DOCS/docs/EXTERNAL_AUDIT_TIRE0011.md` | read-only audit of `tire0011/tril-nexus-evaluation` |
| Frozen native core | `NEXUS-078` / `NEXUS-090R4` / `NEXUS-091R4` lineage | used read-only by current language experiments; integrity-gated |

No research artifact in this repository is a production promotion; `NONE`
remains the promotion status for all diagnostic results.

## Native and formal lineage

| Version(s) | Role | Preserve as |
|---|---|---|
| `NEXUS-005*`, `NEXUS-006`, `NEXUS-007`, `NEXUS-008` | HLR core, controller, learned verifier and graph reasoning | frozen native checkpoints and lineage |
| `NEXUS-009`, `NEXUS-010` | learned repair/recovery and content-addressed episodic memory | native reasoning and memory evidence |
| `NEXUS-011`, `NEXUS-012*` | epistemic/investigation and premise verification | source provenance and epistemic lineage |
| `NEXUS-013*`, `NEXUS-014*` | Academy, source discovery, curriculum and learning-process cartography | native/Academy lineage |
| `NEXUS-015C`–`015L`, `NEXUS-015H`, `NEXUS-015IR1`–`IR3` | formal arithmetic/procedure VM, curriculum discovery, persistent/global investigation | formal VM and historical competency store |
| `NEXUS-016`–`NEXUS-027*` | post-math composition, Academy grounding, translation and epistemic acquisition experiments | partial/failed and bounded findings preserved as evidence |
| `NEXUS-028*`, `NEXUS-029`–`NEXUS-075*` | historical language, research, safety, multimodal and grounding modules | legacy modules; not all are required by current language experiments |
| `NEXUS-076*`, `NEXUS-076-E1` | contextual/premise reconsideration and Academy context validation | frozen native prerequisites |
| `NEXUS-077`, `NEXUS-078` | acquisition reconstruction and bounded grounded acquisition Engine | native acquisition interface and integrity surface |
| `NEXUS-079`, `NEXUS-080*`, `NEXUS-081*` | semantic addressing and related acquisition/composition branches | historical evidence; some branches are failed/partial |
| `NEXUS-083*` | Academy R1/R2/B/C/D/E and cartography experiments | curriculum/grounding lineage; reports preserved |
| `NEXUS-084`–`NEXUS-089R1` | dialogue, compositional execution, acquired frames and memory integration | frozen native dialogue lineage |
| `NEXUS-090`–`NEXUS-090R4` | record/replay recovery, lexical evidence, transactional Frontier and open-vocabulary dialogue | latest native dialogue/runtime lineage |
| `NEXUS-091R4`, `NEXUS-092`, `NEXUS-092R1` | frozen native setup and historical pre-language integration checks | used read-only by language experiments |
| `NEXUS-120`–`NEXUS-128` | bounded typed synthesis/procedure library, deferred recovery, intermediate competency discovery, and frozen HRL Frontier-mediated structural/relational utility selection (`FrozenFrontierEngine`) | bounded competency-discovery and HRL selection architecture reference; promotion `NONE` |
| `NEXUS-116R2R2`–`R5` | human-audit tooling and reviewer packages | evaluation-only tooling; no claim/checkpoint change |

Historical report markdown files at repository root (`NEXUS-002.md` through
later root reports) and historical `runs/NEXUS-...` artifacts are part of the
same immutable record. Do not remove them to reduce clutter.

## Language research line (NEXUS-093–NEXUS-117R2)

This is the diagnostic language lineage summarized in
`DOCS/docs/EXPERIMENTS.md`; all results are synthetic and promotion remains
`NONE`.

| Version | Change / role | Key diagnostic result |
|---|---|---|
| `NEXUS-093`–`NEXUS-106` | early learned language/grounding and pre-factorized experiments | historical exploratory lineage; not a validated replacement baseline |
| `NEXUS-107` / `107R2` | factorized semantic translator | 132/132 on narrow seen-template/unseen-vocabulary split |
| `NEXUS-108` / `108R1` | polarity and held-out combinations; flat vs factorized | factorized 120/160; novel 0/40; flat 111/160 |
| `NEXUS-109` / `109R1` | balanced 15/16 factorial study, polarity pairs, invariance | dev parse 149/160; novel parse 0/10 |
| `NEXUS-110` | entity masking, factor-specific attention, contrastive/invariance | parse 160/160, novel 10/10; novel realization 0/10 |
| `NEXUS-111` / `111R1` | staged parse→reverse, frozen parser verifier, beam search | parse 160/160; verifier exploit accepted malformed strings |
| `NEXUS-113` / `113R1` | Semantic Contract v2 generic constraints and `@which_entity` | shifted split parse 160/160; novel realization 0/8 |
| `NEXUS-114` / `114R1` | layered epistemic audit and native evidence bridge | state separation passed; native core unchanged |
| `NEXUS-115` | open-predicate/morphology, argument-only masking, char n-grams | parse 152/160; novel 8/8; unseen inflection 40/48; open lexemes 6/8; beam faithful 105/160; novel 1/8 |
| `NEXUS-116` / `116R1` | decomposed faithful realizer: positive base + learned polarity edit | parse 152/160; novel 8/8; beam faithful 110/160; novel 7/8 |
| `NEXUS-116R2` / `116R2R1` | evaluation-only audit; strict metric + authored schema oracle + contrasts + 57-item human sheet | strict 110/160 (novel 7/8); schema 159/160; contrasts 20/20; human audit pending |
| `NEXUS-117` | initial hierarchical type curriculum attempt | failed before training on metric-name mismatch (`type_category_rate`); preserved as failure |
| `NEXUS-117R1` | category-balanced fix + category heads | diagnostic; curriculum parse 108/120, novel 0/6; direct parse 98/120, novel 6/6; faithful 65.0%/60.8%; promotion `NONE` |
| `NEXUS-117R2` | curriculum schedule + reused NEXUS-116R1 decomposed realizer | regression overall; curriculum parse 91/120, novel 6/6; direct parse 97/120; faithful 50.8%/55.0%; preserved as failure; promotion `NONE` |

### Audit and reviewer artifacts

- `NEXUS-116R2R1/runs/audit-v1/` contains the historical 57-item audit sheet.
- `NEXUS-116R2R2/` contains the first local binary `ACCEPT`/`REJECT` HTML audit
  interface; its CSV is a **pilot/draft** (binary labels were hard to apply
  consistently to semantic vs literal distinctions).
- `NEXUS-116R2R3/` separates semantic fidelity (`EQUIVALENT`, `PARTIAL`,
  `AMBIGUOUS`, `INCORRECT`) from linguistic correctness (`GRAMMATICAL`,
  `MALFORMED`). Its completed CSV is recorded as an **owner preliminary
  self-audit by a non-native English reviewer with limited English
  proficiency**, not independent human ground truth.
- `NEXUS-116R2R4/` is the local-server clean reviewer package (anonymous IDs,
  no owner labels/scores/groups).
- `NEXUS-116R2R5/` is the no-install offline HTML reviewer package for an
  independent fluent/native English reviewer; reviewer results are pending.

## Concept-grounded acquisition, competency discovery and semantic induction line (NEXUS-118–NEXUS-144B)

All entries are diagnostic, read-only over the validated frozen core and
NEXUS-136R4 direct-frozen checkpoint unless stated otherwise; promotion is
`NONE` throughout.

### Current layered working architecture (NEXUS-136R4–NEXUS-143R1)

- **Frozen native foundation (read-only):** NEXUS-078/085/086/090R3 runtime
  lineage, frozen HRL/contract composer (`nexus021r1`), native formal VM
  (`015IR3`/`015G`), epistemic/memory components; enforced by
  `core.unchanged()`, 11 NEXUS-090R1 access regressions, native retention and
  read-only checkpoint sidecars.
- **Frozen HRL Frontier selection architecture (NEXUS-125–128):**
  `nexus039_frontier_core.FrozenFrontierEngine` (R7/R006 reachability)
  selects intermediate procedures over evidence/relation graphs; no Python
  fallback; bounded symbolic VM domain; currently not integrated with the
  NEXUS-136R4 language model.
- **Concept-grounded language model (NEXUS-136R4 `direct-frozen`):** 128-dim,
  2-layer Transformer encoder (4 heads, FF 256, dropout 0.10, max_len 32),
  learned `ConceptMemory` over 22 concept IDs + lexical association +
  action/item/attribute concept heads + owner/quantity copy pointers;
  checkpoint step-2048 with direct curriculum, frozen native core and no
  trainable adapter.
- **External diagnostic harness (NEXUS-139R1–143R1):** isolated lexical/
  progressive JSON journals; Python harness enumerates/updates hypotheses;
  frozen model parses substituted utterances; native VM/Frontier executes and
  verifies. In NEXUS-142R2 the HRL contract planner only scheduled
  `probe -> reconcile -> finalize` in the `hrl_planned` arm (72 controller
  calls); hypothesis generation remained external and results matched the
  external arm exactly.
- Diagrams and a detailed architecture legend are in
  `DOCS/docs/CURRENT_ARCHITECTURE.md`.

```mermaid
flowchart TD
    subgraph EXT["External diagnostic harness (NEXUS-139R1–143R1; Python)"]
        P["Structured observations"] --> H["Hypothesis enumeration / progressive update"]
        H --> J["Isolated JSON journals (no answer keys)"]
        J --> Q["Query evaluation / consensus / cold reload"]
    end
    subgraph LM["Frozen NEXUS-136R4 direct-frozen model"]
        M["Concept-grounded Transformer + ConceptMemory<br/>lexical association + role heads + copy pointers"]
        S["select_objective frozen top-1"]
        M --> S
    end
    subgraph CORE["Frozen native core (read-only, integrity-gated)"]
        VM["Native VM / Frontier execution<br/>core.unchanged(), 11 access regressions, retention"]
    end
    H -- "substituted utterance/query" --> M
    S -- "candidate objective" --> VM
    VM -- "native verification/answer" --> H
    S --> Q
    VM --> Q
    subgraph HRLP["NEXUS-142R2 attribution arm only"]
        HP["Frozen HRL contract planner schedules<br/>probe -> reconcile -> finalize (72 calls)<br/>no hypothesis generation"]
    end
    H -. "scheduled operations" .-> HP
    HP -. "same implementations/results" .-> H
```

```mermaid
flowchart LR
    E["Public probe evidence / behavior-relation graph"] --> G["Host builds evidence/relation graph"]
    G --> F["Frozen HRL Frontier<br/>FrozenFrontierEngine (R7/R006 reachability)"]
    F --> SEL["HRL predicted reachability counts<br/>tie/no reachable -> no commitment"]
    SEL --> H["Selected intermediate procedure h"]
    H --> VM["Native 015G formal VM"]
    VM --> U["Utility/ablation/fresh transfer (scoring only)"]
    A["Direct-edge / BFS witnesses<br/>audit-only, no fallback"] -.-> SEL
```

| Version(s) | Change / role | Key diagnostic result |
|---|---|---|
| `NEXUS-118` / `NEXUS-118R1` | dynamic entity binding with OOV predicate preservation; R1 fixed duplicate `summary.json` write | hybrid structural parse 47/51 on NEXUS-115 and 46/51 on NEXUS-116R1; unseen entities 15/15; unseen entities + OOV predicates 8/8 and 7/8; seen retention 13/13; unseen inflection 5/7; frozen checkpoints unchanged; promotion `NONE` |
| `NEXUS-119` | continual language acquisition new lesson with/without replay, hybrid structural mask, frozen NEXUS-115 baseline | both `new_only` and `replay` selected step 0 (no real updated checkpoint: `selected_has_real_checkpoint=False`); frozen baseline 47/51 probes; diagnostic only; promotion `NONE` |
| `NEXUS-120` | bounded typed synthesis + procedure library on native 015G formal VM; no neural weights | `no_library` 5/8 tasks / holdout 20/32; `library` 8/8 / holdout 32/32 with 8 whole-root procedures; search nodes 1145 vs 162; persistence verified; promotion `NONE` |
| `NEXUS-121` | acquisition-order experiment on same 8 tasks/grammar/library | `simple_to_complex` 8/8 and `random_3` 8/8; `random_1/2` 7/8; `complex_to_simple` 5/8; up to 6 later tasks reused earlier verified procedures; persistence verified; promotion `NONE` |
| `NEXUS-122` | 16-task whole-root procedure library, 7 fixed acquisition orders | `simple_to_complex` 16/16 holdout 64/64; `random_4` 14/16; `random_1/2` 13/16; `random_3` 12/16; `random_5` 10/16; `complex_to_simple` 6/16; all libraries persisted; promotion `NONE` |
| `NEXUS-123` | deferred competency acquisition with recovery sweeps using only accumulated whole-root library | all 7 orders reached 16/16 / holdout 64/64 after recovery; recovered 10 tasks in `complex_to_simple`, 2–6 in random orders, 0 in `simple_to_complex`; persistence verified; promotion `NONE` |
| `NEXUS-124` | evidence-grounded intermediate competency discovery over native 015G VM; no HRL integration yet | unique intermediate `h` discovered for `identifiable_fourteen_x` with ablation utility and transfer to `twelve_x`; `ambiguous_ten_x` -> `AMBIGUOUS_HYPOTHESES`; `square`/`twenty_x` -> `ABSTAIN_NO_HYPOTHESIS`; isolated bounded symbolic; promotion `NONE` |
| `NEXUS-125` | competency utility selection integrated with frozen HRL Frontier (`FrozenFrontierEngine`, R7/R006 reachability); host encodes observable utility profiles as contract-graph path lengths; no Python fallback | unique and multi cases `HRL_SELECTED_AND_SOLVED` with utility true; `abstain_twenty_x` -> `ABSTAIN_NO_HYPOTHESIS`; 34 controller calls; no new parameters/weights; promotion `NONE` |
| `NEXUS-126` | structural competency utility with frozen HRL Frontier reachability over evidence graphs; no Python utility ranking/path-length answer encoding; arms B/C/D | all arms select/solve unique case; multi cases selected/solved in B/D, `HRL_TIE` in C (abstain, no fallback); abstain case no commit; 900 Frontier calls; fresh transfer partial (2/3); promotion `NONE` |
| `NEXUS-127` | relational multi-hop compression utility over frozen HRL Frontier; common union of C anchors + actual one-step public-probe behavior relations; direct/BFS audit only | all non-ambiguous cases `HRL_RELATIONAL_SELECTED_AND_SOLVED`; `abstain_twenty_x` abstains; transfer `3/3` unique, `0/3` multi ten/eleven, `2/3` multi thirteen; 364 Frontier calls; no fallback; promotion `NONE` |
| `NEXUS-128` | candidate-local relational utility over frozen HRL Frontier; each candidate uses own C anchors/own B goals; direct/BFS audit only | all non-ambiguous cases `HRL_LOCAL_SELECTED_AND_SOLVED`; `abstain_twenty_x` abstains; transfer 2/3 in each case (baseline already solved one target); 763 Frontier calls; no new parameters/weights; promotion `NONE` |
| `NEXUS-132` | Semantic Contract v3, eight fine-grained possession/containment relations | 448/448 in-domain parse/realization; 16/16 held-out composition; promotion `NONE` |
| `NEXUS-133R1` | transfer diagnostics for contract v3 | in-contract retention 100%; unseen lexeme relation 15/60; benign paraphrase full parse 0/8; forced commitments; promotion `NONE` |
| `NEXUS-134` | real HRL/Frontier handoff probes | 11/11 native access regressions; 9/9 handoff probes with raw utterance and independent objective; 0 wrong unconditional commits; promotion `NONE` |
| `NEXUS-135` | autonomous objective grounding localization | `L132` 2/6 candidates / 0 selected; `N090` 2/6; `BOTH` 4/6 candidates / 2/6 selected; arm D reference 8/8; no wrong unconditional commits; promotion `NONE` |
| `NEXUS-136` → `NEXUS-136R4` | fix lineage (R1 corpus surface fix, R2/R3/R4 tensor/attention-pooling fixes); concept-grounded model + learned ConceptMemory + lexical association + copy pointers + optional trainable HRL adapter; 4 arms x 2048 updates | all 4 arms 96/96 on cold held-out seen-concept exam (saturated); historical core unchanged; promotion `NONE` |
| `NEXUS-137` | harder diagnostics on all 16 NEXUS-136R4 checkpoints | `direct-frozen` best: 15/20 at step 512, 14/20 at 2048; paraphrase 5/6; multi-clause 3/4; all arms context-introduced lexeme 0/4 and justified abstention 0/4; promotion `NONE` |
| `NEXUS-138` | larger harder confirmation on 16 checkpoints | `direct-frozen` best from step 512 onward: 25/38; multi-clause 6/8; paraphrase 7/10; context lexeme 0/8 and abstention 0/6 all arms; promotion `NONE` |
| `NEXUS-139` / `NEXUS-139R1` | Steps A/B/C: read-only inventory; explicit definition contextual lexical binding; bounded alias-library reuse; R1 fixed cold-reload Path/string bug | Step B 6/6 bindings; held-out 12/12 before/after cold reload; Step C chain 5/5 and composition 8/8 before/after reload; integrity/access/retention gates pass; promotion `NONE` |
| `NEXUS-140` | harder explicit binding + fail-closed negatives + larger library | noisy/multi-definition 16/16 bound; negatives 7/7 expected fail-closed statuses (ambiguous/unresolved/conflict), library unchanged; held-out 16/16 before/after reload; chains 16/16; compositions 12/12; 32 aliases; promotion `NONE` |
| `NEXUS-141` | consequence-based action-effect induction (no explicit definitions) | `daxes` compatible `{gets,receives}` `add`; `blorps` `{eats,loses}` `sub`; `zaps`/`plinks` inconsistent no commit; induced queries 6/6 vs baseline 3/6; cold reload 6/6; effect-only claim; promotion `NONE` |
| `NEXUS-142` → `NEXUS-142R2` | progressive cumulative evidence, confirmation/retraction, pipeline-vs-HRL attribution; R1 fixed diagnostics `emit` collision/archive duplicate; R2 fixed `maves-obs-1` arithmetic (7+2=9) | `maves` underdetermined→partial `add`→confirmed→contradiction `inconsistent` + retracted; `vorns` consistent `sub`; `zaps` inconsistent; external vs HRL-planned identical on 8 stages (HRL planner 72 controller calls, external 0); recency-only control flips as expected; provisional queries 4/4; final `maves` refused and `vorns` 3/3; cold reload matches; journal no answer keys; promotion `NONE` |
| `NEXUS-143` / `NEXUS-143R1` | role-aware progressive differentiation across attributes, items and actions; R1 fixed quill worlds exceeding native inventory VM 4-group limit | `zorb` attribute: underdetermined→partial `{blue,green}`→resolved unique `{blue}`→contradiction retracted; `quill` item: underdetermined→partial `{boxes,cups}`→resolved unique `{cups}` retained; `blims` action: `effect_resolved add {gets,receives}` then contradiction retracted (synonymy ceiling); recency-only controls match flips; stage-1 partial queries diverge/no commitment 2/2; stage-2 resolved 2/2; final retracted `zorb` refused and retained `quill` correct; cold reload matches; all gates pass; promotion `NONE` |
| `NEXUS-144A` | read-only inventory + design input for autonomous hypothesis generation | 42 components scanned; all interface markers found; 16 checkpoint sidecars unchanged; cognitive flow map of existing mechanisms vs gaps across observation, retrieval, hypothesis generation, verification planning, native execution, HRL selection, acquire/revise/abstain, persistent memory; no inference/training/network; `capability_result=INVENTORY_ONLY`, `provenance_status=VERIFIED`, promotion `NONE` |
| `NEXUS-144B` | bounded autonomous-hypothesis loop after 144A | evidence streams `vora` (attribute) and `shen` (item): candidates retrieved from public observation worlds, progressive partial→resolved/confirmed/retracted; HRL contract planner 84 controller calls scheduling retrieve→propose→verify→select/reconcile; frozen HRL Frontier 78 calls; evidence queries: retracted `vora` refused, retained `shen` correct; memory aliases `zeph/lorp/frin` acquired 3/3 and memory probes 3/3 before/after cold reload; all integrity/access/retention gates pass; **limitation clarified: semantic role (attribute vs item) was supplied by harness probes and was NOT discovered autonomously**; `capability_result=PASS` (bounded diagnostic), `provenance_status=VERIFIED`, promotion `NONE` |

### Recent report paths

- `NEXUS-118R1/runs/dynamic-v2/REPORT.md`
- `NEXUS-119/runs/continual-v1/REPORT.md`
- `NEXUS-120/runs/synthesis-v1/REPORT.md`
- `NEXUS-121/runs/order-v1/REPORT.md`
- `NEXUS-122/runs/whole-root-v1/REPORT.md`
- `NEXUS-123/runs/deferred-v1/REPORT.md`
- `NEXUS-124/runs/discovery-v1/REPORT.md`
- `NEXUS-125/runs/utility-v1/REPORT.md`
- `NEXUS-126/runs/structural-v1/REPORT.md`
- `NEXUS-127/runs/relational-v1/REPORT.md`
- `NEXUS-128/runs/local-relational-v1/REPORT.md`
- `NEXUS-136R4/runs/concept-acquisition-v1/REPORT.md`
- `NEXUS-137/runs/harder-diagnostics-v1/REPORT.md`
- `NEXUS-138/runs/harder-confirmation-v1/REPORT.md`
- `NEXUS-139R1/runs/steps-abc-v1/REPORT.md`
- `NEXUS-140/runs/steps-abc-v1/REPORT.md`
- `NEXUS-141/runs/induction-v1/REPORT.md`
- `NEXUS-142R2/runs/progressive-v1/REPORT.md`
- `NEXUS-143R1/runs/roles-v1/REPORT.md`
- `NEXUS-144A/runs/inventory-v1/REPORT.md`
- `NEXUS-144B/runs/loop-v1/REPORT.md`

### Attribution and evidence limitations (cumulative)

- NEXUS-139R1/140 are explicit-definition lexical alias binding and alias-
  library reuse, not DreamCoder-scale program synthesis or general concept
  induction. Compatible surfaces are retained non-exclusively.
- NEXUS-125–NEXUS-128 form the existing bounded architecture in which the
  frozen HRL Frontier (`FrozenFrontierEngine`) actually mediates selection
  among candidate intermediate procedures via predicted reachability over
  observable evidence/relation graphs, with no Python fallback and with
  abstention on ties/no reachability. This is distinct from NEXUS-141–143,
  where hypothesis enumeration/update remained external Python capability code.
  A future run may test whether the newer acquisition/induction questions can
  be routed through the NEXUS-128 candidate-local HRL architecture.
- NEXUS-144B retrieved candidate values inside a role supplied by the
  experiment harness (`attribute` for `vora`, `item` for `shen`); autonomous
  discovery of the semantic category was NOT tested. Category-hypothesis
  discovery is the proposed next step (NEXUS-145 inventory/design).
- NEXUS-141/142R2/143R1 observations are structured independent evidence
  (world/query substitution + observed answer, or initial state + action
  utterance + observed final); unconstrained natural-conversation extraction
  is not demonstrated.
- Hypothesis enumeration and hypothesis-set update logic remains external
  Python capability code. In NEXUS-142R2 the frozen HRL contract planner
  schedules capability operations (`nexus021r1.graph` + composer paths) and the
  frozen model/native VM parse/execute/verify; native HRL did **not** enumerate
  hypotheses. NEXUS-143R1 does not claim native core hypothesis generation.
- Native action lexicon represents only quantity `add`/`sub` effects
  (`gets`/`receives`, `loses`/`eats`); quantity evidence cannot distinguish
  lexical synonyms within the same effect class. Attribute/item native
  semantics are distinguishable and can resolve unique surfaces.
- NEXUS-136R4 did not establish `concept_first` superiority (all arms 100% on
  saturated exam); training-method research remains open and separate from the
  no-weight-update continual-learning line.
- No production promotion is claimed; human semantic audit remains pending.

## Provenance and external evaluation record

- Public fixes:
  - `runs/NEXUS-015H-CURRICULUM-DISCOVERY/formal_memory.json` and
    `notation_map.json`;
  - `runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION/formal_memory.json` and
    `notation_map.json`;
  - `NEXUS-086R1/runs/1797858871160117600/operations.jsonl`;
  - `NEXUS-088/runs/1797871399427487700/transformations.jsonl`.
- The six artifacts were restored to their original CRLF byte representation
  in commit `9f7b6c44`; no historical manifest or checkpoint was modified.
- External repository: <https://github.com/tire0011/tril-nexus-evaluation>.
- External reports preserved for review:
  - Phase 1–5 consolidated evaluation;
  - `TASK1-PROVENANCE-INVESTIGATION.md` (earlier root-cause conclusion,
    subsequently corrected by the independent evaluator after the CRLF/LF
    confirmation);
  - Phase 3 dynamic entity binding and language generalization;
  - Phase 4 incremental concept learning;
  - Phase 5 autonomous competency acquisition;
  - Task 3 integrated Engine verification (initialization/integrity only, not
    behavioral competence).

See `DOCS/docs/EXTERNAL_AUDIT_TIRE0011.md` for the read-only audit summary.

## External reference clone

`external/` is intentionally local-only and gitignored. It is not part of the
public version archive and must not be committed.

## How to archive going forward

- Keep `NEXUS-###` and `runs/` paths stable.
- Record new results in a new version folder and new `runs/` directory.
- Use Git tags/releases for milestone snapshots; do not force-push or rewrite
  history.
- Add new entries to this index when a new validated or failed lineage stage
  is completed.
