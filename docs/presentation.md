# Durabilis — Project Overview

**Post-quantum identity and authorization for the BNB ecosystem**  
Developer presentation · December 2026

## 1. The challenge
Quantum computing creates a long-term migration challenge for systems that rely on elliptic-curve cryptography. Public-key exposure can increase risk; migration requires coordination between wallets, services and users; and an application cannot independently change a blockchain's consensus rules.

**Durabilis focuses on an application-layer path toward post-quantum readiness.**

## 2. The approach
- **Hybrid wallet:** secp256k1 for ordinary EVM transactions; SHRINCS for post-quantum application authorization.
- **QuantumRegistry:** anchors a 48-byte SHRINCS public key to an address and provides nonce-bound challenges.
- **Off-chain verification:** wallets and services verify SHRINCS signatures without changing BNB Chain consensus.

## 3. Architecture
| Component | Role |
|---|---|
| DURA token | Fixed-supply BEP-20 reference asset |
| QuantumRegistry | Public-key binding, nonce and challenge interface |
| Hybrid wallet | Key management, SHRINCS signing and verification |
| Verifier integration | Off-chain signature verification and optional trusted attestation |

**Authorization flow:** service issues a challenge → wallet signs with SHRINCS → verifier checks the signature and registry state.

EVM transactions continue to use the chain's existing account-signature mechanism.

## 4. Cryptographic design
The project implements an application-layer SHRINCS reference path based on hash-function security assumptions. The registry uses a 48-byte public-key representation; stateful signing requires durable counters and safe state persistence; stateless signing is available as a reference fallback.

This layer does **not** make BNB Smart Chain consensus or ordinary BEP-20 transfers post-quantum secure.

## 5. DURA token
The repository includes a standard BEP-20 reference token:
- **Token:** Durabilis (DURA)
- **Supply:** 1,000,000,000 DURA, fixed at deployment
- **Minting:** no ongoing mint function

The token is a separate project component and is not required for the post-quantum authorization flow.

## 6. Open-source implementation
The repository contains Solidity contracts, a Python CLI wallet and SHRINCS reference implementation, project information, baseline tests, technical documentation and security notes.

Repository: https://github.com/durabilisteam-lgtm/Durabilis

## 7. Roadmap direction
1. Improve reproducible tests and invite independent code review.
2. Complete testnet validation and operational hardening.
3. Conduct independent security reviews before any production-readiness decision.
4. Explore PQ explorer tooling, hardware-wallet integration and broader application-layer integrations.

## 8. Current status and limitations
Durabilis is **reference / educational software**. The baseline suite is not a full audit; EVM transaction authorization remains based on the chain's existing cryptography; the registry's verification flag depends on a trusted off-chain attestor.

**Developer invitation:** inspect the code, reproduce the tests, review the threat model and challenge the design.

*Technical overview only. Verify current repository documentation and deployment status before relying on any project parameter.*
