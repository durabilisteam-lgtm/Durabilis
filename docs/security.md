# Durabilis Security Notes

Durabilis is experimental reference / educational software. This document describes the current security boundaries and known limitations; it is not an audit report.

## 1. Cryptographic scope
- Ordinary BNB Smart Chain transactions continue to use the chain's existing account-signature mechanism.
- SHRINCS is used for application-layer identity and authorization challenges.
- SHRINCS signatures are verified off-chain. The EVM does not execute SHRINCS verification.
- The vendored reference implementation is demo-grade and is not constant-time.

No claim is made that BNB Smart Chain consensus, DURA transfers or ordinary EVM transactions are post-quantum secure.

## 2. Registry trust model
The registry stores a 48-byte public-key binding and issues a nonce-bound challenge. Binding bytes alone does not prove possession of the corresponding private key.

A verifier must request a fresh challenge, validate the SHRINCS signature off-chain and apply application-specific audience, expiry, action-scope and replay-protection rules.

The registry owner can call setPQVerified for an active binding when the expected nonce and public-key hash match. This is a trusted-attestor model, not trustless on-chain verification. The registry owner is security-critical and should be governed with reviewed multisig custody and documented verifier procedures before production use.

## 3. Stateful signing
The stateful signing path depends on safe persistence of one-time signing state.
- Persist state before releasing a signature.
- Prevent rollback, cloning or concurrent reuse of the same state.
- Protect state files against tampering and unauthorized access.
- Back up encrypted keystore material carefully; do not duplicate live signing state across active devices.
- Treat exhaustion records and recovery procedures as security-sensitive.

The stateless signing path has different performance and signature-size trade-offs and must not be assumed to remove all operational risk.

## 4. Smart-contract scope
The repository currently contains two contracts:
- DurabilisToken: fixed-supply BEP-20 reference token.
- QuantumRegistry: public-key binding, nonce, challenge and trusted-attestation registry.

## 5. Audit status
The baseline tests and local-EVM scenarios are useful development checks, but they do not constitute an independent Solidity audit, cryptographic review of SHRINCS, wallet / keystore security audit, formal verification of the authorization protocol, or operational security assessment.

Do not use this software to protect significant funds or production identities.
