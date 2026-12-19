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
string that verifiers ask the wallet to sign. The registry also exposes
`isBound`, which the presale uses for its PQ bonus — the first token-launch
incentive that rewards users for being quantum-ready.

**Presale.** Three escalating price stages (2,400 / 3,000 / 3,750 DURA per
BNB at 40/100/200 BNB cumulative thresholds), hard cap 200 BNB, soft cap 40
BNB, per-wallet cap 2 BNB, minimum 0.01 BNB. If the soft cap is missed,
contributions are refunded in full. Claims open at finalization; wallets with
a bound PQ key receive a +12% bonus at claim — paid from the presale
allocation, not inflation (supply is fixed).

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

The presale targets 40–200 BNB. At the stage-1 price of 2,400 DURA/BNB, a
full 200 BNB raise distributes 25% of supply to the public; the +12% PQ
bonus is paid from the same allocation pool (total presale outlay capped at
300M including bonuses).

## 5. The presale in detail

- **Stages.** Contribution pricing walks the cumulative raise: BNB below the
  40 BNB threshold buys at 2,400 DURA/BNB; the 40–100 BNB band at 3,000; the
  100–200 BNB band at 3,750. The contract's `quote()` implements exact
  boundary-crossing math (verified in tests); the website mirrors it.
- **Cryptography as a first-class participant incentive.** Any wallet that
  binds a BIP 363 public key in the QuantumRegistry before claiming gets the
  +12% bonus — making quantum-readiness economically visible from the very
  first day of the project.
- **Refunds.** If the soft cap (40 BNB) is missed, the owner enables
  refunds and every contributor can withdraw their full BNB — no fees, no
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
