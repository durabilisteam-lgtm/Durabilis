// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;

/**
 * @title Durabilis (DURA) — BEP-20 token with a fixed 1,000,000,000 supply.
 *
 * Durabilis is the native asset of the Durabilis project on the BNB Smart Chain.
 * Post-quantum (BIP 363 / SHRINCS) authorization is layered at the application
 * level (see QuantumRegistry.sol and the Durabilis wallet); the token itself is
 * a standard BEP-20 so it remains fully compatible with Binance Wallet,
 * PancakeSwap, and every BNB Chain tool.
 *
 * Supply policy: exactly 1 billion DURA is minted at deployment and credited to
 * the deployer (for allocation to the presale and the reserve split defined in
 * the whitepaper). No owner, no mint function, no blacklist: the token is
 * immutable from birth.
 */
contract DurabilisToken {
    //-------------------------------------------------------------------
    // BEP-20 standard state
    //-------------------------------------------------------------------
    string public constant name = "Durabilis";
    string public constant symbol = "DURA";
    uint8  public constant decimals = 18;

    /// @notice Total supply: exactly 1,000,000,000 DURA (18 decimals), fixed forever.
    uint256 public constant TOTAL_SUPPLY = 1_000_000_000 * 10**18;

    mapping(address => uint256) private _balances;
    mapping(address => mapping(address => uint256)) private _allowances;

    address public immutable deployer;

    //-------------------------------------------------------------------
    // Events (BEP-20 standard set)
    //-------------------------------------------------------------------
    event Transfer(address indexed from, address indexed to, uint256 value);
    event Approval(address indexed owner, address indexed spender, uint256 value);

    //-------------------------------------------------------------------
    // Constructor
    //-------------------------------------------------------------------
    constructor() {
        deployer = msg.sender;
        _balances[msg.sender] = TOTAL_SUPPLY;
        emit Transfer(address(0), msg.sender, TOTAL_SUPPLY);
    }

    //-------------------------------------------------------------------
    // BEP-20 views
    //-------------------------------------------------------------------
    function totalSupply() external pure returns (uint256) {
        return TOTAL_SUPPLY;
    }

    function balanceOf(address account) external view returns (uint256) {
        return _balances[account];
    }

    function allowance(address owner, address spender) external view returns (uint256) {
        return _allowances[owner][spender];
    }

    //-------------------------------------------------------------------
    // BEP-20 mutation
    //-------------------------------------------------------------------
    function transfer(address to, uint256 value) external returns (bool) {
        _transfer(msg.sender, to, value);
        return true;
    }

    function transferFrom(address from, address to, uint256 value) external returns (bool) {
        uint256 allowed = _allowances[from][msg.sender];
        if (allowed < value) revert InsufficientAllowance();
        // Infinite allowances are kept intact (BEP-20 behaviour).
        if (allowed != type(uint256).max) {
            _allowances[from][msg.sender] = allowed - value;
        }
        _transfer(from, to, value);
        return true;
    }

    function approve(address spender, uint256 value) external returns (bool) {
        _approve(msg.sender, spender, value);
        return true;
    }

    function _approve(address owner, address spender, uint256 value) internal {
        if (spender == address(0)) revert ZeroAddress();
        _allowances[owner][spender] = value;
        emit Approval(owner, spender, value);
    }

    function _transfer(address from, address to, uint256 value) private {
        if (to == address(0)) revert ZeroAddress();
        uint256 fromBalance = _balances[from];
        if (fromBalance < value) revert InsufficientBalance();
        unchecked {
            _balances[from] = fromBalance - value;
            _balances[to] += value; // total supply fits, so no overflow.
        }
        emit Transfer(from, to, value);
    }

    //-------------------------------------------------------------------
    // Errors
    //-------------------------------------------------------------------
    error ZeroAddress();
    error InsufficientBalance();
    error InsufficientAllowance();
}
