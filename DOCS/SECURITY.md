# Security Policy

## Reporting a vulnerability

Please report security issues privately to the project founder and maintainer,
**Drimbe Dragos Nicolae Petrisor**, using the repository's GitHub security
advisories or a private contact method provided by the maintainer. Do not file
public issues that include exploit details, credentials, private checkpoints or
sealed evaluation material.

## Scope and principles

- Current TRIL-Nexus artifacts are research code, not a hardened production
  service. There is no production SLA or security certification.
- Do not commit secrets, API keys, `.env` files, private checkpoints, sealed
  exams, custodian records or personal filesystem paths.
- Runtime experiments must not call external inference services. Historical
  external-model training/tooling use is documented separately and must not be
  presented as a runtime dependency.
- Integrity checks on historical artifacts must fail closed; do not disable
  checks or fabricate hash-matching metadata.
- If you discover a vulnerability in a third-party dependency, follow that
  project's security process as well as notifying the TRIL-Nexus maintainer.

## Supported versions

This is a research snapshot. Security fixes are applied through new versioned
directories rather than by editing existing artifacts. Only the latest public
documentation and explicitly identified current research versions are
maintained for security review.
