# Durabilis Technical Whitepaper
### Application-layer post-quantum identity and authorization with SHRINCS

**Version 2.0 · December 2026 · Durabilis Project**

## Abstract
Durabilis is an open-source reference project exploring post-quantum identity and authorization for applications connected to BNB Smart Chain. It combines a hybrid wallet, an on-chain registry for SHRINCS public keys, nonce-bound authorization challenges, and off-chain signature verification. The repository also contains a fixed-supply BEP-20 reference token, but token distribution is not part of the technical design described here.

Durabilis does not replace the cryptography used by BNB Chain consensus or ordinary EVM transactions. Its purpose is to provide an application-layer research path that developers can inspect, test and extend.

## 1. The migration challenge
Many blockchain accounts and applications rely on elliptic-curve cryptography. A sufficiently capable cryptographically relevant quantum computer could threaten public-key cryptography based on the discrete-logarithm problem. The arrival date of such machines is uncertain, but cryptographic migration itself requires planning, wallet support, operational processes and careful key management.

An application-layer project cannot independently change a public blockchain's consensus rules. Durabilis therefore focuses on identity and authorization flows that can be evaluated independently of consensus changes.

## 2. SHRINCS and the application layer
Durabilis includes a reference implementation of SHRINCS associated with BIP 363. The project uses the scheme for application-layer key generation, signing and verification.

- The wallet generates and manages a SHRINCS keypair.
- The registry stores a 48-byte public-key binding for an EVM address.
- A verifier obtains a challenge from the registry and checks the wallet's signature off-chain.
- The registry may record an attestation from its configured trusted owner.

The EVM does not execute SHRINCS verification. This avoids claiming that the base chain or its transaction signatures have become post-quantum secure.

## 3. System architecture
    BNB Smart Chain
       |-- DurabilisToken (BEP-20 reference token)
       |-- QuantumRegistry (SHRINCS public-key directory)
                  |
                  | public-key binding and nonce-bound challenge
                  v
             Hybrid Wallet
             secp256k1 + SHRINCS
                  |
                  | challenge signature
                  v
             Off-chain Verifier
             SHRINCS signature check
             application authorization

### 3.1 DurabilisToken
DurabilisToken is a standard BEP-20 token with a fixed supply of exactly 1,000,000,000 DURA, minted once at deployment to the deployer. The contract has no ongoing mint function. It contains no custom purchase, contribution, claim, refund or fundraising logic. The token is separate from the wallet's off-chain SHRINCS operations.

### 3.2 QuantumRegistry
The registry associates an EVM address with a 48-byte SHRINCS public key.
- bind(bytes) registers or rotates the caller's public key.
- unbind() deactivates the current binding.
- Each new binding increments a nonce.
- challengeFor(address) returns a domain-separated challenge containing the address, registry contract, nonce and chain ID.
- setPQVerified records an off-chain verification result for the exact active nonce and public-key hash.

The registry does not verify SHRINCS signatures itself. The owner is a trusted attestor and is therefore security-critical.

### 3.3 Hybrid wallet
The wallet combines a conventional EVM key with a SHRINCS key. The EVM key controls normal chain transactions. The SHRINCS key signs application-layer challenges. The stateful signing path uses durable counters and tamper-evident state persistence; a stateless path is also available in the reference implementation.

## 4. Authorization flow
1. A user binds a SHRINCS public key to their EVM address through the registry.
2. A service reads the current binding and requests the canonical challenge.
3. The wallet signs the exact challenge using its SHRINCS private key.
4. The service verifies the signature off-chain against the bound public key.
5. If an on-chain verification flag is needed, a trusted attestor records the result with the expected nonce and public-key hash.
6. Rebinding or unbinding invalidates the previous verification state.

Applications should also enforce expiry, audience, action scope and replay protection in their own authorization protocol. The registry challenge is a key-binding primitive, not a complete login or transaction authorization policy.

## 5. DURA token reference
| Property | Specification |
|---|---|
| Name | Durabilis |
| Symbol | DURA |
| Standard | BEP-20 |
| Decimals | 18 |
| Fixed supply | 1,000,000,000 DURA |
| Minting | Minted once at deployment; no ongoing mint function |

The token contract is independent of the SHRINCS authorization flow. No token distribution, vesting or fundraising commitments should be inferred from its existence.

## 6. Security model and limitations
Durabilis' post-quantum layer protects application-layer identity and authorization workflows. It does not change the cryptography used by BNB Chain consensus or EVM transaction authorization.

- The registry's setPQVerified flag is based on a trusted owner attestation. The contract does not independently verify SHRINCS.
- The registry owner is a security-critical authority. Production use would require carefully governed multisig custody and a documented verifier process.
- Stateful signing depends on durable, non-reused state. Loss, rollback or duplication can undermine one-time-key safety.
- The vendored SHRINCS implementation is reference / demo-grade and is not constant-time.
- The repository has not undergone a full independent cryptographic, wallet or smart-contract audit.

Do not use this reference implementation to protect significant funds or production identities.

## 7. Development roadmap
1. Improve reproducible tests and invite independent review.
2. Complete controlled testnet validation of token and registry deployment.
3. Harden the verifier trust model and wallet state handling.
4. Commission independent security reviews before any production-readiness decision.
5. Explore PQ explorer tooling, hardware-wallet integration and broader application-layer integrations.

## 8. Conclusion
Durabilis is a focused research and developer project for post-quantum identity and authorization. Its core contribution is an inspectable workflow linking a hybrid wallet, an on-chain SHRINCS public-key registry and off-chain signature verification. It does not make BNB Chain consensus or ordinary EVM transfers post-quantum secure, and it is not audited production software.

*References: BIP 363 / SHRINCS draft material; FIPS 205 (SLH-DSA); BIP 39/32/44; BNB Smart Chain BEP-20. Technical description only.*
