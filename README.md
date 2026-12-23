# 🛡️ Durabilis — Quantum-Resistant Blockchain Node

Durabilis is a post-quantum blockchain implementation built in Rust, using **ML-DSA (FIPS 204 / Dilithium3)** lattice-based digital signatures. Designed to survive the cryptographic impact of quantum computers on traditional ECDSA/RSA-based chains.

## 🧬 Architecture

- **Language:** Rust (Edition 2021)
- **Consensus:** PoW (SHA3-256)
- **Signature Scheme:** ML-DSA (Dilithium3) — NIST FIPS 204 Standard
- **Key Encapsulation:** Ready for ML-KEM (FIPS 203) integration
- **Storage:** JSON-based persistent chain (`blockchain.json`)
- **Protocol:** JSON-RPC 2.0 over HTTP

## 🚀 Live Public Testnet

A public node is currently live for testing. Feel free to ping the endpoint:

```
https://curly-couscous-wvq7r97j45x7fr6j-9944.app.github.dev
```

### Browser Check (GET)
Simply open the URL in your browser to see node status:
```json
{
  "name": "Durabilis Node",
  "version": "4.0",
  "status": "active",
  "cryptography": "ML-DSA (Dilithium3)",
  "chain_length": 1,
  "message": "Use POST method for JSON-RPC calls"
}
```

### RPC Endpoint (POST)
Use any HTTP client (curl, Postman, etc.) to interact with the node:

```bash
curl -X POST -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","method":"chain_getBlockCount","id":1}' \
  https://curly-couscous-wvq7r97j45x7fr6j-9944.app.github.dev
```

## 📡 JSON-RPC API

### `chain_getBlockCount`
Returns the total number of blocks in the chain.

**Request:**
```json
{
  "jsonrpc": "2.0",
  "method": "chain_getBlockCount",
  "id": 1
}
```

**Response:**
```json
{
  "jsonrpc": "2.0",
  "result": 1,
  "id": 1
}
```

### `chain_getMempoolSize`
Returns the number of pending transactions in the mempool.

**Request:**
```json
{
  "jsonrpc": "2.0",
  "method": "chain_getMempoolSize",
  "id": 2
}
```

### `chain_submitTransaction`
Submit a signed transaction to the mempool. The node verifies the ML-DSA (Dilithium3) signature before accepting.

**Request:**
```json
{
  "jsonrpc": "2.0",
  "method": "chain_submitTransaction",
  "params": {
    "sender": "<hex-encoded-public-key>",
    "recipient": "<recipient-address>",
    "amount": 50,
    "signature": "<hex-encoded-signature>",
    "public_key": "<hex-encoded-public-key>"
  },
  "id": 3
}
```

**Response (Success):**
```json
{
  "jsonrpc": "2.0",
  "result": "Transaction added to mempool",
  "id": 3
}
```

**Response (Invalid Signature):**
```json
{
  "jsonrpc": "2.0",
  "error": {
    "code": -32000,
    "message": "Invalid signature"
  },
  "id": 3
}
```

## 💻 Local Node Setup

### Requirements
- Rust (latest stable)
- Build tools (clang, cmake, pkg-config)

### Install Build Dependencies

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install -y build-essential clang cmake pkg-config libssl-dev
```

### Clone & Build
```bash
git clone https://github.com/YOUR_USERNAME/durabilis.git
cd durabilis
cargo build --release
```

### Run the Node
```bash
cargo run --release
```

The node will start on `127.0.0.1:9944` and persist the blockchain to `blockchain.json`.

## 👛 CLI Wallet

A separate wallet CLI is provided for generating ML-DSA keypairs and signing transactions locally.

### Setup
```bash
cargo new durabilis-wallet --bin
cd durabilis-wallet
```

### Dependencies (`Cargo.toml`)
```toml
[dependencies]
pqcrypto-dilithium = "0.4"
pqcrypto-traits = "0.3"
serde = { version = "1.0", features = ["derive"] }
serde_json = "1.0"
reqwest = { version = "0.11", features = ["blocking", "json"] }
hex = "0.4"
```

### Commands
```bash
# Generate new quantum-resistant wallet
cargo run -- generate

# Show your public address
cargo run -- address

# Check node health
cargo run -- check

# Send transaction to recipient
cargo run -- send <recipient_address> <amount>
```

## 🗺️ Roadmap

- [x] ML-DSA (FIPS 204) signature verification
- [x] JSON-RPC 2.0 endpoint
- [x] Persistent chain storage
- [x] Mempool for pending transactions
- [x] CLI wallet with quantum key generation
- [ ] WebSocket support for real-time block notifications
- [ ] RocksDB integration for high-performance storage
- [ ] P2P networking (libp2p)
- [ ] Hybrid ML-DSA + SLH-DSA (FIPS 205) signatures
- [ ] BNB Chain (BSC) bridge via ZK-Coprocessor

## 📚 References

- [NIST FIPS 204 (ML-DSA)](https://csrc.nist.gov/pubs/fips/204/final)
- [NIST FIPS 203 (ML-KEM)](https://csrc.nist.gov/pubs/fips/203/final)
- [NIST FIPS 205 (SLH-DSA)](https://csrc.nist.gov/pubs/fips/205/final)
- [pqcrypto-dilithium crate](https://crates.io/crates/pqcrypto-dilithium)

## 📜 License

MIT
# Durabilis

**Open-source post-quantum identity and authorization research for the BNB ecosystem.**

Durabilis explores an application-layer approach to post-quantum identity using SHRINCS, a hash-based signature scheme associated with BIP 363. The project combines a hybrid wallet, an on-chain public-key registry, a fixed-supply BEP-20 reference token, and reproducible developer tooling.

- **Network:** BNB Smart Chain
- **Token:** Durabilis (DURA), BEP-20, fixed supply of 1,000,000,000
- **Post-quantum scheme:** BIP 363 / SHRINCS reference implementation
- **Core focus:** key binding, nonce-bound challenges, off-chain signature verification, and safe signature-state management

## Project overview
Read the [project presentation](docs/presentation.md) and [technical whitepaper](docs/whitepaper.md).

## What Durabilis does
1. QuantumRegistry records a wallet's 48-byte SHRINCS public key and exposes a nonce-bound authorization challenge.
2. The hybrid wallet uses its standard EVM key for chain transactions and SHRINCS for application-layer authorization.
3. A verifier checks the SHRINCS signature off-chain. A trusted registry attestor can record the result for integrations that need an on-chain verification flag.
4. The DURA token is a fixed-supply BEP-20 reference asset. It is not required to test the post-quantum authorization flow.

Durabilis does **not** change BNB Chain consensus or make ordinary EVM transactions / BEP-20 transfers post-quantum secure.

## Quick start
    cd wallet
    python3 durabilis_cli.py new --file my.keystore.json
    python3 durabilis_cli.py pq-sign --file my.keystore.json "hello quantum"
    python3 durabilis_cli.py pq-verify <pq_pubkey_hex> <sig_hex> "hello quantum"

Dependencies and reproducible setup are defined in requirements.txt and package.json. On Windows 11, see [Windows setup](docs/windows-setup.md).

Compile and test:
    npm install
    python scripts/compile_contracts.py
    python -m pytest -q

For controlled BNB Chain testnet deployment, see [deployment documentation](docs/deployment.md).

## Repository layout
| Path | Contents |
|---|---|
| contracts/ | DurabilisToken.sol and QuantumRegistry.sol |
| wallet/ | Python CLI wallet, keystore, PQ state management and SHRINCS reference implementation |
| website/index.html | Project information and developer documentation links |
| tests/ | Portable Python tests |
| scripts/manual_tests/ | Local-EVM contract and wallet integration scenarios |
| docs/ | Whitepaper, protocol, deployment and security documentation |

## Status and security
Durabilis is experimental reference / educational software. The baseline tests do not constitute a full contract audit, wallet audit, or production-security assessment. The vendored SHRINCS implementation is demo-grade and is not constant-time.

Do not use this software to protect significant funds. Independent cryptographic review, contract review, operational hardening and a clearly defined verifier trust model are required before production use.
