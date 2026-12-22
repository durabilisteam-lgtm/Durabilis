# Durabilis Protocol Specification

Version 1.1 — Durabilis application-layer protocol on BNB Smart Chain.
Status: experimental reference implementation; PQ verification is performed off-chain and attested by a trusted registry administrator, preferably a multisig Safe.

## 1. Overview

Durabilis layers BIP 363 (SHRINCS) post-quantum authorization on top of a
standard BEP-20 token on BNB Smart Chain. The design keeps the chain layer
fully compatible with the Binance ecosystem (BEP-20, wallets, explorers,
PancakeSwap) while adding a quantum-resistant identity layer that follows the
BIP's own application-layer philosophy.

**Why not PQ in the EVM consensus?** BIP 363 itself is an application-layer
spec: it defines keygen/sign/verify, not Script or consensus rules, and its
verification cost (255–2,792 SHA-256 compressions per signature) would be
prohibitive in EVM gas even if desired. The Durabilis registry approach stores
PQ public keys and their hashes on-chain, with off-chain verification — the
same integration model BIP 363 envisions for Bitcoin services.

## 2. Identity: the dual-key model

Every Durabilis wallet has two keypairs bound to the same BIP 39 mnemonic:

| Key | Scheme | Used for |
|---|---|---|
| EC key | secp256k1, BIP 32/44 (`m/44'/60'/0'/0/0`) | BNB Chain transactions (standard EVM ECDSA) |
| PQ key | SHRINCS (BIP 363), unbalanced FXMSS tree, depth 255 | post-quantum authorization signatures |

PQ seed derivation (deterministic from the BIP 39 seed):

```
seed      = PBKDF2-HMAC-SHA512(mnemonic, "mnemonic"+passphrase, 2048)   # BIP 39
pq_seed   = HMAC-SHA512(key=b"durabilis-pq/v1", msg=seed)[:48]
sk, pk    = shrincs_keygen(pq_seed, sf_structure=(1, 255))
```

The public key is exactly the BIP 363 48-byte `PK = pk_seed ‖ sl_root ‖ sf_root`.

## 3. On-chain registry (QuantumRegistry)

- `bind(bytes pqPubkey)` — register or rotate the 48-byte PQ public key of
  `msg.sender`; increments a per-address `nonce`.
- `unbind()` — deactivate.
- `challengeFor(address)` — returns the canonical authorization challenge:

```
challenge = "durabilis-pq-auth/v2/" ‖ hex(owner) ‖ "/" ‖ hex(registry) ‖ "/" ‖ nonce ‖ "/" ‖ chainId
```

- `isBound(address)` — indicates only that a 48-byte public key is registered; it is NOT proof of PQ-key ownership.
- `setPQVerified(address, expectedNonce, expectedPkHash, bool)` — registry-admin attestation after an independent verifier has validated a SHRINCS signature over the current challenge. The admin address is supplied at deployment and should be a multisig Safe.
- `isVerified(address)` — integration point used by the presale for the +12% PQ bonus. Rebinding or unbinding clears verification.

**Challenge semantics.** The nonce increments on every rebind, the registry address is included for domain separation, and the attestation checks the exact nonce and public-key hash to prevent stale-verification races. A recorded
SHRINCS signature over an old challenge cannot be replayed after key
rotation. `chainId` binds the challenge to the network (mainnet 56 / testnet
97). The full challenge is signed by the wallet with the fixed SHRINCS
context string `ctx = "durabilis"`.

**Verification model.** The registry does not perform SHRINCS verification on-chain. A trusted verifier/operator must:
1. reads the subject's 48-byte pubkey from `getPQPubkey` / `PQBound` events,
2. fetches `challengeFor(subject)`,
3. asks the subject's wallet to `pq-sign` that exact string,
4. verifies the SHRINCS signature against the pubkey with `ctx="durabilis"`,
5. only after successful verification, calls `setPQVerified(subject, expectedNonce, expectedPkHash, true)` through the registry-admin Safe.

This is a trusted-attestor design, not trustless on-chain PQ verification. The registry admin can grant or revoke verification and is therefore a security-critical authority; deploy with a multisig Safe, a documented verifier process, independent review, and monitoring. The presale awards its bonus only to `isVerified` addresses.

## 4. Wallet PQ state management (BIP 363 state guide)

The stateful FXMSS path must never sign two different messages with the same
counter. Durabilis implements the BIP 363 "On Managing State" requirements:

- **Store-then-sign.** The counter is incremented and the state file is
  fsynced+atomically renamed BEFORE the signature is computed.
- **Durable storage.** State lives in `wallet/state/<keystore>.state`
  (atomic `os.replace`, HMAC-SHA256 tamper-evidence with a key derived from
  the PQ seed). The guide's recommendation of secure-element storage applies
  to production hardware; the file store is the software analog.
- **Exhaustion records.** When the counter exceeds the tree capacity, an
  authenticated `exhausted: true` record is written and all future signatures
  take the stateless path.
- **Fallback.** The stateless SLH-DSA-based path is always available and needs
  no state — usable on fresh restores where signing history is unrecoverable.

## 5. Token (DurabilisToken)

Standard BEP-20 with fixed 1,000,000,000 DURA minted at construction, no
owner, no mint, no pause, no blacklist. See `contracts/DurabilisToken.sol`.

## 6. Presale (DurabilisPresale)

- 3 ascending-price stages with decreasing DURA-per-BNB rates: approximately
  2,363,445.378151 DURA/BNB for the first 40 BNB, 1,575,630.252101
  DURA/BNB for the next 60 BNB, and 787,815.126050 DURA/BNB for the
  final 100 BNB (thresholds at 40 / 100 / 200 BNB raised).
- Hard cap 200 BNB, soft cap 40 BNB, min 0.01 BNB, max 2 BNB per wallet.
- `contribute()` payable; `quote(bnb)` returns DURA at current stage pricing.
- `finalize()` (owner, soft cap met, and either the close time reached or
  hard cap reached) sweeps BNB to the treasury safe and opens claims;
  `claim()` pays purchased DURA, +12% (bps 1200) extra if the claimer
  `isVerified` in the QuantumRegistry.
- `enableRefunds()` can be enabled by the owner while the soft cap has not
  been met and the presale has not been finalized.
- `enableRefunds()` + `refund()` path when the soft cap is missed: full BNB
  refunds, `purchasedDura` zeroed.

## 7. Cryptographic parameters (from BIP 363 v0.2.0)

| Parameter | Value |
|---|---|
| Hash | SHA-256 only |
| Public key | 48 bytes (pk_seed 16 ‖ sl_root 16 ‖ sf_root 16) |
| Secret key | 82 bytes serialized |
| Stateful sig | 548–4,615 bytes (FXMSS; WOTS+C, 32 chains ×16B, constant-sum 240) |
| Stateless sig | 5,777 bytes (SLH-DSA-based; n=16, d=5, h′=9, a=13, k=10) |
| Stateless budget | 2^40 signatures |
| Security target | NIST category 1 (128-bit classical / 64-bit quantum) |

## 8. Limitations & future work

- On-chain SHRINCS verification is intentionally out of scope (gas); a future
  EVM precompile could change this.
- The vendored `shrincs.py` is the official executable-spec implementation:
  correct but slow and non-constant-time; production deployments need an
  optimized, hardened implementation (e.g. Blockstream's Jade experiments
  reported 64 ms stateful signing with caching).
- PQ multisig (2-of-3 vaults) is roadmap work, mirroring community work on
  Bitcoin.
