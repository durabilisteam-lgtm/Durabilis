# Durabilis Security Notes & Threat Model

This document describes what the Durabilis reference stack defends against,
what it deliberately does not attempt, and the operational rules required to
keep the post-quantum properties meaningful.

## 1. Threat model: why quantum resistance

**The adversary:** a future adversary with a cryptographically relevant
quantum computer (CRQC). Shor's algorithm breaks ECDSA/secp256k1 (the EVM's
signature scheme) in polynomial time. When such a machine exists:

- Every exposed secp256k1 public key can have its private key recovered.
- Active addresses (published pubkey via tx) are at immediate risk.
- Passive ECDSA remains unbroken until Grover-speedup collisions matter
  (~2^64 ops for SHA-256 — still infeasible).

**Durabilis' mitigation:** authorization anchored in SHRINCS (BIP 363), a
hash-based scheme whose security reduces to SHA-256 preimage resistance —
exactly the property quantum computers affect least (Grover gives a quadratic
speedup only: 128-bit → 64-bit quantum security, which remains unbreakable for
the foreseeable future).

**Important honesty:** the *transaction* layer on BNB Smart Chain still uses
ECDSA. A CRQC adversary could forge ECDSA transactions for exposed keys —
this is a property of the BNB Chain / EVM ecosystem itself, not of Durabilis;
the same applies to every ERC/BEP-20 today (and to Bitcoin itself). Durabilis'
PQ layer protects **authorization/identity flows** (registry challenges,
service logins, PQ attestations) and is the migration scaffold for the day
Binance itself ships PQ consensus. The QuantumRegistry additionally gives
forward-looking key rotation: rebind a fresh PQ key at any time and old
challenges die with the nonce.

## 2. BIP 363 conformance specifics

- Public keys are exactly the 48-byte `pk_seed ‖ sl_root ‖ sf_root`.
- Both signing paths are supported: stateful FXMSS and stateless SLH-DSA-based.
- The fixed context string `ctx = "durabilis"` binds every signature to the
  Durabilis application (BIP 363's context separation).
- State management follows the BIP's state guide (see protocol.md §4).
- The vendored implementation is the official executable spec from BIP 363
  PR #2407 (v0.2.0). Known upstream caveats apply verbatim: EUF-CMA proof is
  work-in-progress, message binding is weaker than BUFF (documented upstream),
  and the code is non-constant-time.

## 3. Contract-level security

- **Token:** no owner, no mint, no pause, no blacklist; total supply is a
  constant set in the constructor. Nothing to attack administratively.
- **Registry:** its immutable `owner` is supplied explicitly at deployment and should be a multisig Safe; `bind` only affects the caller's own entry; `pkHash` makes
  key material integrity checkable on-chain; challenges embed per-rebind
  nonces → replay protection.
- **Presale:** its immutable `owner` is supplied explicitly at deployment and should be a multisig Safe. The same or a separate Safe may control the registry verifier.
  - reentrancy: state updates (purchased/ contributed) happen BEFORE the BNB
    transfer in `refund`/`finalize` sweeps; claims zero state before transfer.
  - `finalize` requires the soft cap and either the close time or hard cap,
    then sweeps to the immutable `treasurySafe`.
  - refunds return the full contribution (no fees).
  - per-wallet (2 BNB) and hard (200 BNB) caps enforced on `contribute`; the
    `receive()` fallback deliberately does not revert but only credits BNB
    that satisfies all constraints.
- **Known limitations (documented, by design):**
  - No on-chain SHRINCS verification — a rogue `bind` can register any 48
    bytes. The registry is a *directory*; proof of possession is checked
    off-chain by the verifier. The +12% presale bonus trusts the registry
    administrator's `isVerified` attestation, not `isBound`. A compromised
    or dishonest administrator could falsely attest a key and grant the bonus.
    Multisig custody reduces single-key risk but does not remove this trust
    assumption. Production hardening requires a documented verifier process,
    auditable attestations, and independent security review.
  - The registry's off-chain attestation remains trusted and centralized even when its owner is a multisig. A multisig protects the administrator key; it does not make SHRINCS verification trustless or on-chain.

## 4. Wallet security

- Keystore: PBKDF2-HMAC-SHA256 (100k rounds) → AES-256-GCM. Password quality
  is the user's responsibility; there is no recovery besides the mnemonic.
- PQ state file: HMAC-SHA256 tamper-evidence; atomic replace + fsync.
- **State reuse is the #1 operational risk** for stateful hash-based signing:
  two different messages signed with the same counter let an observer forge.
  The wallet enforces store-then-sign, but backups restore old counters:
  after restoring a wallet from backup, prefer `--stateless` until you are
  certain the state file is current. (Same rule as upstream BIP 363.)
- The BIP 39 mnemonic holds both keys; the PQ seed is derived from it, so
  "quantum-stealing the mnemonic" recovers everything — never share it.

## 5. What we explicitly did not do

- No consensus changes (impossible on Binance's chain from a third party).
- No new address format (BEP-20 addresses stay as-is; PQ keys live in the
  registry keyed by address).
- No claim that DURA is quantum-proof end-to-end; the honest scope is
  PQ *authorization* today plus a migration path.

## 6. Auditing status

None of this code is audited. The cryptographic core is the official BIP 363
reference implementation (executable spec), and the contracts were tested on
a local EVM across the full lifecycle (deploy → bind → contribute → finalize
→ claim with bonus → refund path). Treat everything as research code.
