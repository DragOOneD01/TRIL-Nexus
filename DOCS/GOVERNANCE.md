# Governance

## Maintainer

TRIL-Nexus is founded and currently maintained by **Drimbe Dragos Nicolae
Petrisor** within Project Wall-E. There are no other human contributors at the
time of this release.

## Decision principles

- **Immutability:** released versions are never overwritten or edited in place.
  Every fix or capability is a new version directory with its own run artifacts.
- **Evidence first:** claims require independent, reproducible evidence. Mocks,
  fixtures, training scores or unchanged weights are not promotion evidence.
- **Architecture preservation:** HLR/HRL and Frontier remain the cognitive
  backbone; language outputs are advisory, revisable hypotheses.
- **Bounded resources:** experiments must respect the accessible local hardware
  budget and avoid unnecessary parameter growth.
- **Open research:** code and documentation are released under AGPL-3.0-only;
  privacy, sealed exams, custodian data and third-party licenses are protected.

## Changes and contributions

Routine documentation and bug fixes follow the contribution rules in
`CONTRIBUTING.md`, including Developer Certificate of Origin (DCO) 1.1
sign-off. Contributors retain copyright over their own contributions; no
copyright assignment or separate proprietary licensing rights are required.

Material architecture changes, new dependencies, expanded training or
replacement of an accepted capability require maintainer approval and a new
versioned implementation. No contribution is automatically promoted into the
core.

## Licensing

The project license is **AGPL-3.0-only**. Copyright (c) 2026 Drimbe Dragos
Nicolae Petrisor. There is no dual-licensing or commercial-license alternative.
Third-party components remain under their own licenses; see
`THIRD_PARTY_NOTICES.md`.
