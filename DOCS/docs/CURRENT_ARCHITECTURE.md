# Current Architecture Diagrams

This document is documentation only. It summarizes the architecture used by
the recent read-only experiments and the separate NEXUS-125–128 HRL Frontier
selection architecture. No runtime behavior is changed by this file.

## 1. Current layered architecture (NEXUS-136R4–NEXUS-143R1)

```mermaid
flowchart TD
    subgraph EXT["External diagnostic harness (NEXUS-139R1–143R1; Python)"]
        P["Probes / structured independent observations<br/>world + utterance + observed answer/final"]
        H["Hypothesis enumeration and progressive update<br/>(external Python capability code)"]
        J["Isolated JSON journals<br/>lexical aliases / induced effect hypotheses<br/>(no answer keys)"]
        Q["Query evaluation / consensus / cold reload"]
        P --> H
        H --> J
        J --> Q
    end

    subgraph LM["Frozen concept-grounded language model (NEXUS-136R4 direct-frozen step-2048)"]
        M["128-dim 2-layer Transformer encoder<br/>(4 heads, FF 256, dropout 0.10, max_len 32)<br/>ConceptMemory (22 concepts) + lexical association<br/>action/item/attribute heads + owner/quantity copy pointers"]
        S["select_objective: frozen top-1 candidate"]
        M --> S
    end

    subgraph CORE["Frozen native core (read-only, integrity-gated)"]
        VM["Native VM / Frontier execution<br/>try_native, native inventory planning<br/>core.unchanged(), 11 access regressions, retention"]
    end

    H -- "substituted utterance/query" --> M
    S -- "candidate objective" --> VM
    VM -- "native status / answer / evidence verification" --> H
    S -- "query objective" --> Q
    VM -- "native execution/answer" --> Q

    subgraph HRLP["NEXUS-142R2 attribution arm only"]
        HP["Frozen HRL contract planner<br/>nexus021r1.graph + composer.paths<br/>schedules probe -> reconcile -> finalize<br/>72 controller calls; no hypothesis generation"]
    end
    H -. "scheduled operations (hrl_planned arm)" .-> HP
    HP -. "same capability implementations/results" .-> H
```

### Layer roles and attribution

- **Frozen native core**: executes and verifies candidate objectives on
  structured worlds/observations; never modified by current experiments.
- **Frozen concept-grounded model**: parses substituted utterances/queries
  into candidate objectives; `direct-frozen` checkpoint uses direct curriculum
  and no trainable adapter.
- **External harness**: owns hypothesis enumeration/update, journal
  persistence and query consensus. This is where NEXUS-141/142R2/143R1
  hypothesis generation lives; it is not claimed as a native core competence.
- **NEXUS-142R2 HRL-planned arm**: only schedules the external capability
  operations through the frozen composer; results matched the external arm.

## 2. Separate bounded architecture: NEXUS-125–NEXUS-128 HRL Frontier selection

```mermaid
flowchart LR
    E["Public probe evidence / behavior-relation graph<br/>(bounded symbolic domain)"] --> G["Host builds evidence/relation graph"]
    G --> F["Frozen HRL Frontier<br/>FrozenFrontierEngine (R7/R006 reachability)"]
    F --> SEL["HRL predicted reachability counts<br/>select max; tie / no reachable -> no commitment"]
    SEL --> H["Selected intermediate procedure h"]
    H --> VM["Native 015G formal VM<br/>execution / holdout verification"]
    VM --> U["Utility, ablation and fresh transfer<br/>(scoring only; hidden from selection)"]
    A["Direct-edge / BFS witnesses<br/>audit-only, never production fallback"] -.-> SEL
```

- In this lineage, candidate selection is genuinely mediated by the frozen
  HRL Frontier over evidence/relation graphs; there is no Python fallback
  ranking or path-length answer encoding in NEXUS-126–128.
- NEXUS-125 used host contract graphs built from observable utility profiles;
  NEXUS-126/127/128 progressively moved to structural, common-anchor relational
  and candidate-local relational evidence graphs.
- This is a bounded symbolic VM architecture, separate from the NEXUS-136R4
  language model and **not yet integrated** with it.

## 3. Potential next integration (proposed, not implemented)

```mermaid
flowchart TD
    L["NEXUS-136R4 direct-frozen language/evidence model"] -. "substituted utterances + verified observations" .-> HARNESS["Acquisition/progressive harness"]
    HARNESS -. "candidate hypotheses / evidence graph" .-> HRL["NEXUS-128 candidate-local HRL Frontier selection"]
    HRL -. "HRL-selected hypothesis / no commitment" .-> VM["Native VM execution / verification"]
    VM -. "integrity gates + results" .-> REPORT["Diagnostic reports (promotion NONE)"]
```

This third diagram is a proposed research direction only (e.g., a future
NEXUS-144/NEXUS-129-style run); it is not an implemented path and is kept
visually separate from the validated NEXUS-136R4–143R1 architecture.
