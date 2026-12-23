# Durabilis Protocol Specification

Version 2.0 — application-layer identity and authorization on BNB Smart Chain.  
Status: experimental reference implementation; SHRINCS verification is performed off-chain and may be attested by a trusted registry owner.

## 1. Overview
Durabilis combines a standard BEP-20 reference token with an application-layer post-quantum identity flow. The token is a separate component; the authorization protocol is built around the wallet and QuantumRegistry.

The registry stores public-key bindings and issues nonce-bound challenges. Wallets sign those challenges with SHRINCS. Services verify signatures off-chain.

## 2. Identity: the dual-key model
A Durabilis wallet manages two independent keypairs:
- **EVM key:** controls ordinary BNB Smart Chain transactions and contract calls.
- **SHRINCS key:** signs application-layer challenges and attestations.

A successful SHRINCS signature does not replace the EVM transaction signature. The chain still validates transactions using its existing account-signature mechanism.

## 3. Registry interface
### bind(bytes pqPubkey)
Registers or rotates the caller's 48-byte SHRINCS public key. A successful bind increments the caller's nonce, activates the binding and clears any previous verification attestation.

### unbind()
Deactivates the caller's binding and clears its verification flag.

### challengeFor(address account)
Returns a domain-separated challenge containing the account address, registry contract address, current binding nonce and current chain ID. The challenge changes when the account rebinds its key or uses a different registry / chain context.

### setPQVerified(address subject, uint64 expectedNonce, bytes32 expectedPkHash, bool verified)
Allows the registry owner to record an off-chain verification result, provided the binding is active and both the nonce and public-key hash still match.

### isBound(address) and isVerified(address)
Expose the current binding and trusted attestation state to integrations.

## 4. Recommended verifier flow
1. Read the user's active binding and public key.
2. Request the current challenge from the registry.
3. Ask the wallet to sign the exact challenge bytes with SHRINCS.
4. Verify the signature off-chain against the bound public key.
5. Apply application-specific authorization rules, including audience, action scope, expiry and replay protection.
6. If an on-chain attestation is needed, have the trusted verifier submit setPQVerified with the current nonce and public-key hash.

A verifier must not accept a stale challenge after a key rotation or unbind operation. A production protocol should include explicit expiry and service-specific audience binding in its signed message.

## 5. Trust and security boundaries
The registry does not execute SHRINCS verification. Its owner is a trusted attestor and can set the verification flag for an active binding. This authority must be treated as security-critical.

Binding a public key proves only that an address submitted those bytes. It does not, by itself, prove possession of the corresponding private key. Proof of possession occurs when the wallet signs a fresh challenge and a verifier checks that signature.

## 6. DURA token
DurabilisToken is a fixed-supply BEP-20 reference token with 1,000,000,000 units minted at deployment. The token is not a prerequisite for SHRINCS key binding or off-chain verification.

## 7. Implementation status
The current repository is experimental reference software. The baseline tests exercise key binding, challenge generation, key rotation and off-chain SHRINCS verification. They do not constitute a production audit or a formal proof of the protocol's security.
