# Durabilis Whitepaper
### A quantum-resistant BEP-20 currency with BIP 363 (SHRINCS) authorization

**Version 1.0 · December 2026 · Durabilis Project**

---

## Abstract

Quantum computing poses an existential threat to the elliptic-curve
cryptography securing virtually every blockchain account. Durabilis (DURA)
is a fixed-supply BEP-20 cryptocurrency on BNB Smart Chain that pairs the
Binance ecosystem's mature transaction layer with the BIP 363 (SHRINCS)
hash-based post-quantum signature scheme for authorization and identity.
Every wallet carries a dual keypair — secp256k1 for EVM transactions, a
48-byte SHRINCS public key for post-quantum signatures — with the PQ key
anchored on-chain in a registry and full state management per the BIP 363
state guide. Durabilis ships as three audited-style contracts (token,
QuantumRegistry, presale), a hybrid Python wallet, and a presale web dApp;
the entire stack is open source.

## 1. The quantum problem

Blockchain security rests on elliptic-curve discrete logarithms (ECDSA /
Schnorr over secp256k1). Shor's algorithm solves discrete logs in polynomial
time on a cryptographically relevant quantum computer (CRQC), turning every
*published* public key into a recoverable private key. Estimates of CRQC
arrival vary; what is not controversial is (a) exposed keys accumulate over
time, (b) migration takes years, and (c) funds in EC-secured addresses are the
endangered asset class. Bitcoin's own response — BIP 360 (P2QRH output type),
BIP 361 (migration + sunset), and BIP 363 (SHRINCS) — is the leading edge of
the industry's answer.

Hash-based signatures need no number-theoretic assumption: their security is
the preimage resistance of SHA-256, which quantum computers erode only
quadratically (Grover): a 128-bit classical target remains a 64-bit quantum
target — comfortably beyond any realistic machine. This is why NIST
standardized hash-based SLH-DSA (FIPS 205) as a conservative backbone, and
why the Bitcoin community's BIP 363 chooses the same family.

## 2. BIP 363: SHRINCS in one page

BIP 363 (draft v0.2.0, assigned number December 15, 2026; authors conduition,
Ethan Heilman, Jonas Nick, Mikhail Kudinov, Oleksandr Kurbatov, remix7531)
specifies **SHRINCS** ("Shrunken SPHINCS"): a hash-based, semi-stateful
signature scheme. Highlights:

- **One 48-byte public key** `PK = pk_seed ‖ sl_root ‖ sf_root`, covering two
  independent signing components:
  - *stateful path* — FXMSS, a flexible Merkle tree over WOTS+C one-time keys
    (548–4,615-byte signatures; 548 bytes is smaller than many EC multisigs);
  - *stateless path* — a custom-parameter SLH-DSA (FIPS 205 family; n=16,
    d=5, h′=9, a=13, k=10; 5,777-byte signatures; 2^40 budget).
- **SHA-256 only** — the same primitive Bitcoin already depends on.
- **NIST security category 1** (128-bit classical / 64-bit quantum).
- **Application-layer scope**: keygen/sign/verify are defined; Script/consensus
  integration is left to future proposals. Verification cost: 255–2,792
  SHA-256 compressions per signature.

Durabilis deliberately matches that scope: PQ authorization lives at the
application layer (wallet ↔ registry ↔ verifier), leaving the BNB Chain
consensus untouched and the BEP-20 token fully standard.

## 3. The Durabilis architecture

```
            ┌────────────────────────────────────────────┐
            │                BNB Smart Chain               │
            │  DurabilisToken (BEP-20, 1B fixed supply)    │
            │  QuantumRegistry (PQ pubkey directory)       │
            │  DurabilisPresale (3-stage raise, +12% PQ)   │
            └──────────────┬───────────────────────────────┘
                           │ ECDSA (transactions)   │ PQ bind/verify (off-chain)
            ┌──────────────┴──────────┐  ┌─────────┴──────────┐
            │   Durabilis Wallet      │  │  Verifiers / dApps  │
            │  secp256k1 + SHRINCS    │  │  challenge → sign  │
            │  BIP 39 + state mgmt    │  │  → SHRINCS verify  │
            └─────────────────────────┘  └────────────────────┘
```

**Token.** `DurabilisToken` is a standard BEP-20 with exactly 1,000,000,000
DURA minted at deployment. There is no owner, no mint function, no pause, and
no blacklist — the supply is immutable from the first block, so DURA behaves
like a hard-cap asset from day one. Standard BEP-20 semantics keep it listed
everywhere in the Binance ecosystem (Binance Wallet, PancakeSwap, block
explorers).

**QuantumRegistry.** An on-chain directory mapping each address to its
48-byte SHRINCS public key. `bind`/`unbind` manage the mapping; each binding
increments a nonce; `challengeFor(addr)` returns the canonical challenge
string that verifiers ask the wallet to sign. The registry exposes `isBound` to indicate that a key is registered and
`isVerified` to indicate that a trusted verifier has independently checked a
current SHRINCS challenge. The presale awards its PQ bonus only when
`isVerified` is true; a key registration alone is not sufficient.

**Presale.** Three ascending-price stages use a 3:2:1 DURA-per-BNB rate ratio
across cumulative BNB thresholds of 40/100/200 BNB. The 300,000,000 DURA
presale allocation includes all potential 12% PQ bonuses. The 200 BNB hard
cap, 40 BNB soft cap, 2 BNB per-wallet cap and 0.01 BNB minimum are unchanged.
If the soft cap is missed, contributions are refunded in full after the sale
window closes. Claims open at finalization; a current SHRINCS registration
independently verified and attested in QuantumRegistry at claim time qualifies
the buyer for the 12% bonus. No inflation is created.

**Wallet.** A hybrid dual-key wallet: one BIP 39 mnemonic derives both the
secp256k1 key (BIP 32/44, standard EVM address) and the SHRINCS key
(HMAC-SHA512 derivation of the 48-byte PQ seed). The wallet implements BIP
363's state-management requirements: store-then-sign (durable, atomic,
HMAC-tamper-evident state file written before every stateful signature),
exhaustion records, and an always-available stateless fallback. Authorization
signs registry challenges; verification is one function call.

## 4. Tokenomics

**Fixed supply: 1,000,000,000 DURA.** Minted once, at deployment, to the
deployer for allocation. No inflation ever.

| Allocation | Share | Tokens | Notes |
|---|---|---|---|
| Presale (public) | 30% | 300,000,000 | 3 escalating stages; +12% PQ-bound claim bonus |
| Liquidity (PancakeSwap) | 20% | 200,000,000 | LP paired with presale BNB; locked 12 months |
| Staking & rewards | 25% | 250,000,000 | Emissions to stakers begin post-listing |
| Team | 15% | 150,000,000 | 12-month cliff then linear vesting |
| Reserve & PQ R&D | 10% | 100,000,000 | PQ library hardening, audits, BIP 363 tooling |

The presale allocation is capped at 300,000,000 DURA (30% of supply),
including the maximum possible 12% PQ bonus. The base-token budget is
300,000,000 / 1.12 = 267,857,142.857142857 DURA. The contract derives a
single integer-wei rate unit by dividing that base budget by 340 weighted
BNB units (40×3 + 60×2 + 100×1), then applies stage multipliers of 3, 2 and 1.
This produces approximately 2,363,445.378151 / 1,575,630.252101 /
787,815.126050 base DURA per BNB. Thus each later stage has a higher BNB
price per DURA. The approximate stage allocation at a fully subscribed 200 BNB
raise is:

| Stage | Base DURA | Maximum 12% bonus | Maximum total |
|---|---:|---:|---:|
| Stage 1 (40 BNB) | 94,537,815.126050 | 11,344,537.815126 | 105,882,352.941176 |
| Stage 2 (60 BNB) | 94,537,815.126050 | 11,344,537.815126 | 105,882,352.941176 |
| Stage 3 (100 BNB) | 78,781,512.605042 | 9,453,781.512605 | 88,235,294.117647 |
| **Total** | **267,857,142.857142** | **32,142,857.142857** | **300,000,000** |

The allocation is a ceiling; any bonus not earned by a PQ-bound wallet remains
undistributed.

## 5. The presale in detail

- **Stages.** Contribution pricing walks the cumulative raise: the first
  40 BNB receives approximately 2,363,445.378151 base DURA/BNB; the next
  60 BNB receives approximately 1,575,630.252101; the final 100 BNB receives
  approximately 787,815.126050. The contract's `quote()` handles purchases
  crossing a stage boundary. The website mirrors the same stage rates.
- **Bonus and allocation ceiling.** Every contribution reserves its base DURA
  plus a potential 12% bonus against the 300M presale ceiling. Only wallets
  with `isVerified` set after independent SHRINCS challenge verification receive the bonus.
  The incentive is available in all three stages; it is not limited to an
  early-buyer tier.
- **Refunds.** If the soft cap (40 BNB) is missed, the owner can enable refunds only after
  the sale window closes, and every contributor can withdraw their full BNB — no fees, no
  burns, nothing confiscated.

## 6. Security model & honest scope

Durabilis' PQ layer protects **authorization and identity** — registry
challenges, service logins, attestations, and (roadmap) multisig vaults.
EVM *transactions* still use ECDSA, as does every BEP-20 today; when BNB
Chain ships PQ consensus features, the registry already provides the anchor
for migration (rebind a fresh PQ key; old challenges die with the nonce).
We state this plainly: no third party can make a Binance chain quantum-safe
at the consensus layer; Durabilis builds the application-layer half now,
exactly as BIP 363 itself does for Bitcoin.

Threat-model details, state-reuse rules, and known limitations (including
that an unaudited `bind` can register arbitrary bytes — possession is proven
via the challenge flow, not by binding alone) are in `docs/security.md`.

## 7. Roadmap

| Quarter | Milestone |
|---|---|
| Q1 2027 | Mainnet deployment; presale; CLI wallet v1 (this stack) |
| Q2 2027 | PancakeSwap listing; claims; staking module |
| Q3 2027 | PQ explorer & exchange-grade PQ auth standard (challenge flow) |
| Q4 2027 | Hardware-wallet integration with state offloading (BIP 363 state guide) |
| 2028 | PQ-native multisig vaults; hybrid P-521 research track |

## 8. Conclusion

Durabilis does not promise a quantum-proof blockchain — nobody can deliver
that today on any major network. What it delivers is the credible,
standard-aligned quantum-readiness layer that the industry itself is
converging on (BIP 363), applied to the Binance ecosystem: fixed 1B supply,
registry-anchored PQ identity, hybrid wallet with disciplined state
management, and a presale that pays users to adopt post-quantum keys. The
stack is complete, tested end-to-end, and open source.

---

*References: BIP 363 draft v0.2.0 (SHRINCS) via bitcoin/bips PR #2407; FIPS 205
(SLH-DSA); BIP 39/32/44; BNB Smart Chain BEP-20. This document is technical
description, not investment advice.*
