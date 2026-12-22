# Exploring Post-Quantum Authentication Workflows for Blockchain Applications

*An introduction to the experimental Durabilis project*

## Why explore this problem?

Blockchain applications rely on cryptographic mechanisms at several layers: account authorization, message signing, key management, and smart-contract permissions. Post-quantum cryptography research raises practical questions about how applications might introduce alternative signature workflows without confusing wallet responsibilities, on-chain state, and verification.

Durabilis is an open-source reference project exploring one application-layer approach. It is experimental software, not a production security product.

## What is Durabilis?

The repository brings together four areas:

1. **Python wallet tooling** for key and signature workflows.
2. **SHRINCS-based signing and verification paths** intended for application-layer authentication experiments.
3. **A Solidity Quantum Registry** for recording public-key-related registry state and verification status.
4. **BNB Smart Chain integration** for exploring how wallet workflows and on-chain contracts interact.

The goal is to make the implementation inspectable and testable, and to invite feedback from blockchain developers and cryptography practitioners.

## A key architectural boundary

The current architecture does not perform trustless SHRINCS signature verification inside the EVM. The wallet creates a challenge-bound signature; an off-chain verifier checks it; and an authorized registry operation records the relevant verification state on-chain.

That distinction matters. An on-chain registry entry is not itself proof that every observer independently verified the underlying signature. Reviewers should examine the verifier trust model, challenge construction, replay protections, registry permissions, and how attestations are issued and revoked.

## What we want reviewers to examine

### Cryptographic workflow
- Are challenges bound to the intended wallet, registry, nonce, and chain context?
- Are domain separation and replay protections clear?
- Are key and signature encodings validated consistently?
- Are stateful signing operations safe across crashes, concurrent processes, backups, and restores?

### Wallet engineering
- Is secret material handled and persisted safely?
- Are keystore operations and recovery assumptions documented?
- Are malformed inputs rejected predictably?
- Can another developer reproduce the tests from a clean environment?

### Smart contracts
- Are privileged operations appropriately restricted?
- Are registry updates and user binding operations understandable?
- Are presale accounting, limits, refunds, and finalization behavior covered by tests?
- Are deployment parameters and network assumptions explicit?

## How to explore the repository

Start with the project README:

https://github.com/durabilisteam-lgtm/Durabilis

Then review the relevant source directories:
- `wallet/` — Python wallet and chain interaction
- `contracts/` — Solidity token, registry, and presale contracts
- `tests/` — automated tests
- `docs/` — protocol, deployment, and security documentation

Follow the current README for exact setup requirements and test commands. Report the operating system, runtime versions, command executed, expected result, and actual result when opening an issue.

## Current status and limitations

Durabilis is reference/educational software under active development. It has not undergone an independent security audit and should not be used with significant funds or production credentials. The vendored SHRINCS implementation is demo-grade and is not represented as constant-time production cryptography. The current architecture uses off-chain signature verification and on-chain registry state; it does not claim trustless on-chain SHRINCS verification.

Any testnet experiment should use disposable wallets and testnet assets only. Verify network identifiers and contract addresses independently before interacting with a deployment.

## Invitation to the community

We are looking for:
- Cryptography reviewers to examine challenge binding, encoding, and state-management assumptions
- Solidity developers to review access control and accounting
- Python developers to improve portability, reliability, and test coverage
- Documentation contributors to make clean-checkout reproduction easier

Please open a focused GitHub issue with reproducible evidence, or submit a pull request with tests.

**Repository:** https://github.com/durabilisteam-lgtm/Durabilis

The most useful contribution is a critical review that helps identify what is incomplete, unsafe, or unclear.
