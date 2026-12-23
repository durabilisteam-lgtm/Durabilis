# Durabilis — Project Overview

**Post-quantum authorization and identity for the BNB ecosystem**  
Developer presentation · December 2026

---

## 1. The challenge

Quantum computing creates a long-term migration challenge for systems that rely on elliptic-curve cryptography.

- Public-key exposure can increase risk to accounts using vulnerable cryptographic schemes.
- Migration requires wallet, service and user coordination.
- An application cannot independently change a blockchain's consensus rules.

**Durabilis focuses on an application-layer path toward post-quantum readiness.**

## 2. The approach

Durabilis combines standard EVM transactions with a separate hash-based authorization layer.

- **Hybrid wallet:** secp256k1 for ordinary EVM transactions; SHRINCS for post-quantum authorization.
- **QuantumRegistry:** anchors a 48-byte SHRINCS public key to an address and provides nonce-bound challenges.
- **Off-chain verification:** wallets and services verify SHRINCS signatures without changing BNB Chain consensus.

## 3. Architecture

| Component | Role |
|---|---|
| DURA token | Fixed-supply BEP-20 token |
| QuantumRegistry | Public-key binding, nonce and challenge interface |
| Hybrid wallet | Key management, SHRINCS signing and verification flows |

**Authorization flow:** service issues a challenge → wallet signs with SHRINCS → verifier checks the signature and registry state.

EVM transactions continue to use the chain's existing account-signature mechanism.

## 4. Cryptographic design

The project implements an application-layer SHRINCS reference path, based on hash-function security assumptions.

- 48-byte public-key representation used by the registry binding.
- SHA-256-based hash construction.
- Stateful signing requires durable counters and safe state persistence.
- Stateless signing is available as a fallback in the reference implementation.

This layer does **not** make BNB Smart Chain consensus or ordinary BEP-20 transfers post-quantum secure.

## 5. DURA token design

The current specification defines:

- **Token:** Durabilis (DURA)
- **Standard:** BEP-20
- **Supply:** 1,000,000,000 DURA, fixed at deployment
- **Minting:** no ongoing mint function in the stated token design

The whitepaper's allocation model is: 30% presale, 20% liquidity, 25% staking and rewards, 15% team, and 10% reserve / post-quantum R&D. These are stated project allocations, not a guarantee of delivery or value.

## 6. Presale design

The current contract / whitepaper specification describes:

- Three ascending-price stages with a 3:2:1 DURA-per-BNB rate ratio.
- 40 BNB soft cap and 200 BNB hard cap.
- A potential claim bonus of up to 12% for eligible wallets with an active registry binding.
- Refund logic if the soft cap is not reached.

Sale status, deployed contract addresses, audit status and launch dates must be independently verified before public promotion.

## 7. Open-source implementation

The repository contains Solidity contracts, a Python CLI wallet and SHRINCS reference implementation, website / presale dApp source, baseline tests, technical documentation and security notes.

Repository: https://github.com/durabilisteam-lgtm/Durabilis

## 8. Roadmap direction

1. Improve reproducible tests and invite independent code review.
2. Complete testnet validation and operational hardening.
3. Conduct independent security reviews before any mainnet-readiness decision.
4. Explore PQ explorer tooling, hardware-wallet integration and broader application-layer integrations.

Roadmap items are planning targets and depend on technical validation and resources.

## 9. Current status and limitations

Durabilis is currently **reference / educational software**.

- The baseline test suite is not a full contract or wallet security audit.
- No part of the repository should be treated as audited production code.
- EVM transaction authorization remains based on the chain's existing cryptography.
- No investment return, exchange listing or launch outcome is promised.

**Developer invitation:** inspect the code, reproduce the tests, review the threat model and challenge the design.

---

*Technical overview only. Not investment advice. Verify current repository documentation and deployment status before relying on any project parameter.*
