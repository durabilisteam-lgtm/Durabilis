// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;

/**
 * @title QuantumRegistry — the on-chain directory of BIP 363 (SHRINCS) public keys.
 *
 * BIP 363 defines SHRINCS as an application-layer post-quantum signature scheme:
 * a 48-byte public key `PK = pk_seed ‖ sl_root ‖ sf_root` that can produce
 * stateful (FXMSS) and stateless (SLH-DSA-based) signatures. BIP 363 does not
 * (yet) define a Script/consensus integration for Bitcoin; the Durabilis
 * adaptation keeps that exact application-layer scope and anchors it on BNB
 * Smart Chain:
 *
 *   1. A BNB Chain address registers its 48-byte SHRINCS public key.
 *   2. A SHRINCS signature over a challenge (auth message, nonce and chainId)
 *      proves ownership of the PQ key to any verifier (wallet, exchange, DAO).
 *   3. `isBound` only marks that a key is registered; `isVerified` is set
 *      by the trusted administrator only after an independent off-chain
 *      SHRINCS challenge verification. The presale rewards `isVerified`, not
 *      a bare key registration.
 *
 * The registry never verifies SHRINCS signatures on-chain: a full SHRINCS
 * verify costs thousands of SHA-256 compressions (BIP 363: 255–2792 per
 * signature), which is far beyond gas limits. Verification happens off-chain in
 * wallets/explorers (exactly how BIP 363 envisions application-layer use), and
 * the registry stores the hash of the public key material on-chain for
 * integrity, plus the raw key in events for retrieval.
 */
contract QuantumRegistry {
    //-------------------------------------------------------------------
    // Types
    //-------------------------------------------------------------------
    struct Binding {
        uint64  nonce;      // increments on every (re)binding — used in challenges
        uint64  boundAt;    // block timestamp of the current binding
        bool    active;     // false after unbind
        bytes32 pkHash;     // keccak256 of the 48-byte SHRINCS public key
        bytes   pqPubkey;   // 48-byte SHRINCS public key (pk_seed ‖ sl_root ‖ sf_root)
    }

    //-------------------------------------------------------------------
    // State
    //-------------------------------------------------------------------
    address public immutable token;
    mapping(address => Binding) public bindings;
    address public immutable owner;
    mapping(address => bool) public pqVerified;

    uint256 public constant PUBKEY_SIZE = 48;

    //-------------------------------------------------------------------
    // Events
    //-------------------------------------------------------------------
    event PQBound(address indexed owner, bytes pqPubkey, uint64 nonce, uint64 timestamp);
    event PQUnbound(address indexed owner, uint64 nonce, uint64 timestamp);
    event PQVerificationSet(address indexed subject, bool verified, address indexed verifier);

    constructor(address token_, address owner_) {
        if (token_ == address(0) || owner_ == address(0)) revert ZeroAddress();
        token = token_;
        owner = owner_;
    }

    //-------------------------------------------------------------------
    // Binding
    //-------------------------------------------------------------------

    /// @notice Register or rotate the 48-byte SHRINCS public key for msg.sender.
    /// @param pqPubkey 48 bytes: pk_seed ‖ sl_root ‖ sf_root (BIP 363 §PublicKey).
    function bind(bytes calldata pqPubkey) external {
        if (pqPubkey.length != PUBKEY_SIZE) revert InvalidPubkeySize();
        Binding storage b = bindings[msg.sender];
        b.nonce += 1;
        pqVerified[msg.sender] = false;
        b.boundAt = uint64(block.timestamp);
        b.active = true;
        b.pkHash = keccak256(pqPubkey);
        b.pqPubkey = pqPubkey;
        emit PQBound(msg.sender, pqPubkey, b.nonce, uint64(block.timestamp));
        // Rotating a key increments the nonce; fresh challenges carry the new
        // nonce so replay of an old PQ authorization is impossible.
    }

    /// @notice Deactivate the binding (the PQ key stays on record until rotated).
    function unbind() external {
        Binding storage b = bindings[msg.sender];
        if (!b.active) revert NotBound();
        b.active = false;
        pqVerified[msg.sender] = false;
        emit PQUnbound(msg.sender, b.nonce, uint64(block.timestamp));
    }

    //-------------------------------------------------------------------
    // Views
    //-------------------------------------------------------------------
    function isBound(address owner) external view returns (bool) {
        return bindings[owner].active && bindings[owner].pkHash != bytes32(0);
    }

    /// @notice Set only after an independent SHRINCS challenge verification.
    /// @dev The owner is an explicit trusted attestor; this contract does not verify SHRINCS.
    function setPQVerified(address subject, uint64 expectedNonce, bytes32 expectedPkHash, bool verified) external {
        if (msg.sender != owner) revert NotOwner();
        Binding storage b = bindings[subject];
        if (!b.active || b.nonce != expectedNonce || b.pkHash != expectedPkHash) revert BindingChanged();
        pqVerified[subject] = verified;
        emit PQVerificationSet(subject, verified, msg.sender);
    }

    function isVerified(address subject) external view returns (bool) {
        return pqVerified[subject] && bindings[subject].active;
    }

    function getPQPubkey(address owner) external view returns (bytes memory) {
        return bindings[owner].pqPubkey;
    }

    function bindingInfo(address owner)
        external view
        returns (uint64 nonce, uint64 boundAt, bool active, bytes32 pkHash)
    {
        Binding memory b = bindings[owner];
        return (b.nonce, b.boundAt, b.active, b.pkHash);
    }

    //-------------------------------------------------------------------
    // Challenge helper
    //-------------------------------------------------------------------
    /// @notice The recommended authorization challenge a verifier should ask the
    ///         wallet to sign with SHRINCS (see docs/protocol.md). The v2 challenge
    ///         binds the owner, registry address, nonce, and chain ID. Rebinding
    ///         invalidates signatures over every earlier challenge.
    function challengeFor(address owner) external view returns (string memory) {
        Binding memory b = bindings[owner];
        return string.concat(
            "durabilis-pq-auth/v2/",
            _toAscii(owner),
            "/",
            _toAscii(address(this)),
            "/",
            _uint2str(b.nonce),
            "/",
            _uint2str(block.chainid)
        );
    }

    function _toAscii(address a) internal pure returns (string memory) {
        bytes memory s = new bytes(40);
        uint160 v = uint160(a);
        for (uint256 i = 0; i < 20; i++) {
            uint8 b = uint8(v >> (8 * (19 - i)));
            uint8 hi = b >> 4;
            uint8 lo = b & 0x0f;
            s[2 * i]     = _hexChar(hi);
            s[2 * i + 1] = _hexChar(lo);
        }
        return string(s);
    }

    function _hexChar(uint8 c) internal pure returns (bytes1) {
        return (c >= 10) ? bytes1(c + 55) : bytes1(c + 48);
    }

    function _uint2str(uint256 v) internal pure returns (string memory) {
        if (v == 0) return "0";
        uint256 digits;
        for (uint256 x = v; x != 0; x /= 10) digits++;
        bytes memory s = new bytes(digits);
        for (uint256 i = digits; i != 0; i--) {
            s[i - 1] = bytes1(uint8(48 + (v % 10)));
            v /= 10;
        }
        return string(s);
    }

    //-------------------------------------------------------------------
    // Errors
    //-------------------------------------------------------------------
    error InvalidPubkeySize();
    error NotBound();
    error NotOwner();
    error ZeroAddress();
    error BindingChanged();
}
