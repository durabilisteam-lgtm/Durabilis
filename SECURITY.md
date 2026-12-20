# Security Policy

## Project status

Durabilis is experimental reference software. It has not received an independent
security audit and must not be used to custody significant funds or production
assets. Use disposable keys and test networks only.

## Reporting a vulnerability

Do not publish exploitable details in a public issue.

Until a dedicated private security contact is configured, repository owners should
enable GitHub Security Advisories for coordinated private reporting. If private
reporting is unavailable, contact the maintainers through a trusted private
channel and share only the minimum information needed to reproduce the issue.

A report should include:
- affected commit, release, component, and environment;
- impact and realistic attack conditions;
- a minimal reproduction or proof of concept that does not expose real secrets;
- suggested mitigation, if known.

Please do not include private keys, seed phrases, access tokens, real user data,
or funds-bearing keystore files in reports.

## Scope and review priorities

Security review should prioritize:
- SHRINCS key generation, signing, verification, state/counter persistence,
  rollback and exhaustion handling;
- keystore encryption, secret handling, backups and recovery;
- transaction construction, chain ID and RPC validation;
- smart-contract access control, reentrancy, arithmetic and sale accounting;
- release provenance, dependency integrity and reproducible build evidence.

## Release safety

Release artifacts are experimental until independently reviewed. Verify published
SHA-256 checksums before use. Checksums establish file integrity relative to the
published manifest; they do not prove that a release is safe or audited.
