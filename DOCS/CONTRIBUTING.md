# Contributing to TRIL-Nexus

Thank you for considering a contribution. TRIL-Nexus is a versioned research
project with strict provenance rules; please read this file before opening a
pull request.

Project owner and maintainer: Drimbe Dragos Nicolae Petrisor (Project Wall-E).

## Core rules

1. **Never overwrite or edit an existing version.** Every fix or feature gets a
   new versioned directory (`NEXUS-###`, `NEXUS-###R1`, etc.). Existing source,
   reports, checkpoints, journals and run artifacts are read-only.
2. **Preserve the cognitive backbone.** New work must inventory and reuse
   existing HLR/HRL, Frontier, binding, memory, epistemic, verification and
   Academy competencies. Do not replace them with an isolated classifier.
3. **No external LLM at runtime.** Do not add Qwen, Ollama, remote LLM
   inference, an external agent or a hosted answer generator as a runtime
   translator, reasoner, teacher or answer generator. Development tools may
   assist coding, but their use must be documented separately from runtime.
4. **No hardcoded answers or hidden solvers.** Test oracles, interface schemas
   and safety limits are allowed only when explicitly separated from runtime
   inference.
5. **Keep study, dev and sealed exam separate.** A test target must never be
   visible to inference being tested. Report failures and unresolved cases
   honestly; never claim PASS from mocks, fixtures or training scores alone.
6. **Respect the license.** Contributions are accepted under
   **AGPL-3.0-only**. Do not contribute code you cannot license under these
   terms. Third-party material must retain its own license and attribution.
7. **Security and privacy.** Do not commit credentials, private checkpoints,
   sealed exams, custodian data, personal filesystem paths or `.venv-neural/`.
8. **SPDX headers.** New source files authored by contributors should carry
   `SPDX-License-Identifier: AGPL-3.0-only`.

## Pull request checklist

- [ ] New version directory and fresh run folder; no old file modified.
- [ ] Study/dev/exam separation documented and enforced.
- [ ] Scope, hardware/runtime budget and failure cases reported.
- [ ] Tests run and exact results recorded, including negative results.
- [ ] No external LLM runtime dependency added.
- [ ] Documentation and provenance updated.
- [ ] `LICENSE` / `NOTICE` / third-party attribution respected.
- [ ] Commit signed off under the Developer Certificate of Origin (DCO) 1.1.

## Licensing and Developer Certificate of Origin (DCO)

By submitting a contribution, you confirm that you have the right to license it
under AGPL-3.0-only.

Contributions are accepted under the Developer Certificate of Origin (DCO),
version 1.1.

Contributors retain copyright over their contributions. No copyright assignment
or separate proprietary licensing rights are required.

The same contribution and licensing rules apply to individuals, academic
institutions, and commercial organizations.

Sign off each commit with:

```text
Signed-off-by: Your Name <your.email@example.com>
```

Using `git commit -s` adds the sign-off line automatically.

### Developer Certificate of Origin 1.1

```text
Developer Certificate of Origin
Version 1.1

Copyright (C) 2004, 2006 The Linux Foundation and its contributors.

Everyone is permitted to copy and distribute verbatim copies of this
license document, but changing it is not allowed.

Developer's Certificate of Origin 1.1

By making a contribution to this project, I certify that:

(a) The contribution was created in whole or in part by me and I
    have the right to submit it under the open source license
    indicated in the file; or

(b) The contribution is based upon previous work that, to the best
    of my knowledge, is covered under an appropriate open source
    license and I have the right under that license to submit that
    work with modifications, whether created in whole or in part
    by me, under the same open source license (unless I am
    permitted to submit under a different license), as indicated
    in the file; or

(c) The contribution was provided directly to me by some other
    person who certified (a), (b) or (c) and I have not modified
    it.

(d) I understand and agree that this project and the contribution
    are public and that a record of the contribution (including all
    personal information I submit with it, including my sign-off) is
    maintained indefinitely and may be redistributed consistent with
    this project or the open source license(s) involved.
```
