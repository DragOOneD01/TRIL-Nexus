# Third-Party Notices Addendum — NEXUS-147C

## CellBoundary (principle-level inspiration)

- **Project referenced:** CellBoundary (author cited by project owner as Glen).
- **Revision/commit mentioned by owner analysis:** `c5b0a640`.
- **License reported by owner analysis:** MIT. Exact upstream `LICENSE` and
  `CITATION.cff` copyright/attribution lines were not present in this local
  workspace and must be read from the upstream repository before any code is
  copied or redistributed.
- **Use in TRIL-Nexus:** principle-level design inspiration only, documented in
  `NEXUS-147A/DESIGN.md`, `NEXUS-147B-1/AGENTS.md`, `NEXUS-147B-2/DESIGN.md`
  and `NEXUS-147C`:
  - turning unknown/insufficient evidence into an investigation objective
    (HRL Frontier remains cognitive authority; no deterministic Python priority
    imported as authority);
  - evidence integrity beyond SHA-256 (`VERIFIED`, `UNVERIFIED`, `MISSING`,
    `INVALID`, authenticity separate from internal consistency);
  - reproducibility audit of saved results;
  - gate-validity protocol and gate families.
- **Code status:** no CellBoundary source code has been copied into TRIL-Nexus,
  and CellBoundary is not a dependency. If any code is adapted directly in a
  later version, preserve the upstream MIT copyright/license notice verbatim in
  `THIRD_PARTY_NOTICES.md` and `licenses/`, record the reviewed commit, and add
  SPDX/derived-file attribution notes. Do not invent the exact copyright holder
  line from memory.

## Other attributions

Existing project and upstream notices remain in the repository root
`THIRD_PARTY_NOTICES.md` and `licenses/`; this addendum does not replace them.
