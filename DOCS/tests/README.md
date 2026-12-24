# Public Tests

Project founder and maintainer: **Drimbe Dragos Nicolae Petrisor**
(TRIL-Nexus / Project Wall-E). Copyright (c) 2026 Drimbe Dragos Nicolae
Petrisor.

This directory is reserved for public, reproducible tests of TRIL-Nexus
contracts and components.

Current release status:

- No sealed exam, custodian record, evaluator-private file or credential is
  published here; pinned non-sealed run artifacts/checkpoints are included in
  the public research snapshot according to the release manifest.
- Training and sealed examination are run locally by the founder and
  maintainer, Drimbe Dragos Nicolae Petrisor, not by coding assistants.
- Tests added here must be deterministic, self-contained and free of hidden
  test-specific rules in runtime code. Test oracles and interface schemas must
  remain explicitly separated from runtime inference.

Planned public test categories:

1. **Protocol and layout checks** — verify immutable versioning rules, required
   documentation files and absence of private artifacts/secrets.
2. **Contract and verifier tests** — synthetic semantic contract constraints,
   polarity/quantity/owner/item/relation contrast cases and malformed-candidate
   rejection.
3. **Epistemic status tests** — unresolved, evidence-sufficient,
   evidence-insufficient, multiple-hypotheses, realizer-failed and
   conflict/exploit state separation using public or mocked components where
   appropriate.
4. **Reproducible smoke tests** — only when runnable with the published
   dependencies and without private historical checkpoints.

Any test that depends on sealed/private historical artifacts must be documented
as local-only and must not be reported as publicly reproduced until the owner
executes it on the required environment. Public tests using the pinned
non-sealed artifacts must record their exact commands and environment.
