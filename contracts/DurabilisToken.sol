// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;

/**
 * @title Durabilis (DURA) — BEP-20 token with a fixed 1,000,000,000 supply.
 *
 * Durabilis is a reference token for the Durabilis project on BNB Smart Chain.
 * The post-quantum identity and authorization layer is implemented separately
 * at the application level (see QuantumRegistry.sol and the wallet).
 *
 * Supply policy: exactly 1 billion DURA is minted at deployment and credited
 * to the deployer. This token contract contains no custom purchase, claim,
 * refund or fundraising logic. No owner and no ongoing mint function.
 */
contract DurabilisToken {
    string public constant name = "Durabilis";
    string public constant symbol = "DURA";
    uint8 public constant decimals = 18;
    uint256 public constant TOTAL_SUPPLY = 1_000_000_000 * 10**18;

    mapping(address => uint256) private _balances;
    mapping(address => mapping(address => uint256)) private _allowances;
    address public immutable deployer;

    event Transfer(address indexed from, address indexed to, uint256 value);
    event Approval(address indexed owner, address indexed spender, uint256 value);

    constructor() {
        deployer = msg.sender;
        _balances[msg.sender] = TOTAL_SUPPLY;
        emit Transfer(address(0), msg.sender, TOTAL_SUPPLY);
    }

    function totalSupply() external pure returns (uint256) { return TOTAL_SUPPLY; }
    function balanceOf(address account) external view returns (uint256) { return _balances[account]; }
    function allowance(address owner, address spender) external view returns (uint256) { return _allowances[owner][spender]; }

    function transfer(address to, uint256 value) external returns (bool) {
        _transfer(msg.sender, to, value);
        return true;
    }

    function transferFrom(address from, address to, uint256 value) external returns (bool) {
        uint256 allowed = _allowances[from][msg.sender];
        if (allowed < value) revert InsufficientAllowance();
        if (allowed != type(uint256).max) _allowances[from][msg.sender] = allowed - value;
        _transfer(from, to, value);
        return true;
    }

    function approve(address spender, uint256 value) external returns (bool) {
        _allowances[msg.sender][spender] = value;
        emit Approval(msg.sender, spender, value);
        return true;
    }

    function _transfer(address from, address to, uint256 value) private {
        if (to == address(0)) revert ZeroAddress();
        uint256 fromBalance = _balances[from];
        if (fromBalance < value) revert InsufficientBalance();
        unchecked {
            _balances[from] = fromBalance - value;
            _balances[to] += value;
        }
        emit Transfer(from, to, value);
    }

    error ZeroAddress();
    error InsufficientBalance();
    error InsufficientAllowance();
}
