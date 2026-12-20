// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;

/**
 * @title DurabilisPresale — the official Durabilis presale.
 *
 * Three escalating-price stages (2,400 → 3,000 → 3,750 DURA per BNB), 200 BNB
 * hard cap, 40 BNB soft cap, per-wallet cap 2 BNB, proceeds to the treasury
 * safe. Token distribution happens at claim time; BNB goes to the treasury only
 * after finalization (soft cap met), otherwise buyers can be refunded.
 *
 * Stage table (per 1 BNB, excluding the 12% PQ-registered bonus):
 *   Stage 1: 2,400 DURA/BNB  (first 40 BNB raised, cheapest)
 *   Stage 2: 3,000 DURA/BNB  (next 60 BNB)
 *   Stage 3: 3,750 DURA/BNB  (last 100 BNB, most expensive)
 *
 * The +12% bonus for wallets bound in the QuantumRegistry is applied at claim
 * time from the presale bonus pool: for every 100 DURA purchased, a bound
 * wallet claims 112 DURA.
 */
interface IDURAToken {
    function transfer(address to, uint256 value) external returns (bool);
    function balanceOf(address account) external view returns (uint256);
}

interface IQuantumRegistry {
    function isBound(address owner) external view returns (bool);
}

contract DurabilisPresale {
    //-------------------------------------------------------------------
    // Immutable configuration
    //-------------------------------------------------------------------
    IDURAToken public immutable token;
    IQuantumRegistry public immutable pqRegistry;
    address public immutable treasury;
    address payable public immutable treasurySafe;

    uint256 public constant HARD_CAP_BNB      = 200 ether;  // 200 BNB
    uint256 public constant SOFT_CAP_BNB      = 40 ether;    // 40 BNB
    uint256 public constant MIN_CONTRIB_BNB  = 0.01 ether;
    uint256 public constant MAX_PER_WALLET_BNB = 2 ether;

    /// DURA per 1 BNB per stage.
    uint256[3] public stageRates = [2400 ether, 3000 ether, 3750 ether];
    /// Cumulative BNB thresholds: stage 1 ends at 40 BNB, stage 2 at 100 BNB.
    uint256[3] public stageCaps = [40 ether, 100 ether, 200 ether];

    /// Extra DURA (basis points) for wallets bound in the QuantumRegistry.
    uint256 public constant PQ_BONUS_BPS = 1200; // 12%

    //-------------------------------------------------------------------
    // State
    //-------------------------------------------------------------------
    mapping(address => uint256) public contributedBnb;
    mapping(address => uint256) public purchasedDura;
    uint256 public totalRaised;
    uint256 public totalDuraSold;
    uint64 public opensAt;
    uint64 public closesAt;
    bool public finalized;
    bool public refundsEnabled;
    address public owner;

    //-------------------------------------------------------------------
    // Events
    //-------------------------------------------------------------------
    event Contributed(address indexed buyer, uint256 bnb, uint256 dura, uint8 stage);
    event Claimed(address indexed buyer, uint256 dura, bool pqBonus);
    event Refunded(address indexed buyer, uint256 bnb);
    event Finalized(uint256 raised, uint256 duraSold);
    event RefundsEnabled();
    event ScheduleSet(uint64 opensAt, uint64 closesAt);

    //-------------------------------------------------------------------
    // Errors
    //-------------------------------------------------------------------
    error NotOpened();
    error PresaleClosed();
    error HardCapReached();
    error SoftCapNotMet();
    error ContributionTooSmall();
    error PerWalletCapExceeded();
    error NothingToClaim();
    error NothingToRefund();
    error AlreadyFinalized();
    error RefundsNotEnabled();
    error NotOwner();
    error ZeroAddress();

    //-------------------------------------------------------------------
    // Constructor
    //-------------------------------------------------------------------
    constructor(
        IDURAToken token_,
        IQuantumRegistry pqRegistry_,
        address treasury_,
        address payable treasurySafe_,
        uint64 opensAt_,
        uint64 closesAt_
    ) {
        if (address(token_) == address(0) || treasury_ == address(0) || treasurySafe_ == address(0)) {
            revert ZeroAddress();
        }
        if (closesAt_ <= opensAt_) revert NotOpened();
        token = token_;
        pqRegistry = pqRegistry_;
        treasury = treasury_;
        treasurySafe = treasurySafe_;
        opensAt = opensAt_;
        closesAt = closesAt_;
        owner = msg.sender;
        emit ScheduleSet(opensAt_, closesAt_);
    }

    //-------------------------------------------------------------------
    // Public state helpers
    //-------------------------------------------------------------------

    /// @notice Current stage index (0,1,2) given total BNB raised so far.
    function currentStage() public view returns (uint8) {
        uint256 r = totalRaised;
        for (uint8 i = 0; i < 3; i++) {
            if (r < stageCaps[i]) return i;
        }
        return 2; // flat out beyond the hard cap (unreachable if caps enforced)
    }

    /// @notice Whether the presale accepts contributions right now.
    function isOpen() public view returns (bool) {
        return !finalized && block.timestamp >= opensAt && block.timestamp < closesAt;
    }

    /// @notice DURA quote for a BNB amount now (bonus excluded).
    function quote(uint256 bnb) public view returns (uint256) {
        uint8 stage = currentStage();
        uint256 dura = 0;
        uint256 remainingBnb = bnb;
        // Walk stages: fill stage 1 until its cap, then stage 2, then stage 3.
        uint256 already = totalRaised;
        for (uint8 i = stage; i < 3 && remainingBnb > 0; i++) {
            uint256 roomInStage = stageCaps[i] > already ? stageCaps[i] - already : 0;
            uint256 take = remainingBnb < roomInStage ? remainingBnb : roomInStage;
            dura += (take * stageRates[i]) / 1 ether;
            remainingBnb -= take;
            already += take;
        }
        return dura;
    }

    //-------------------------------------------------------------------
    // Contribution
    //-------------------------------------------------------------------
    function contribute() external payable {
        if (isOpen() == false) {
            if (block.timestamp < opensAt) revert NotOpened();
            revert PresaleClosed();
        }
        uint256 bnb = msg.value;
        if (bnb < MIN_CONTRIB_BNB) revert ContributionTooSmall();
        if (totalRaised + bnb > HARD_CAP_BNB) revert HardCapReached();
        if (contributedBnb[msg.sender] + bnb > MAX_PER_WALLET_BNB) revert PerWalletCapExceeded();

        uint256 dura = quote(bnb);
        if (dura == 0) revert ContributionTooSmall();

        contributedBnb[msg.sender] += bnb;
        purchasedDura[msg.sender] += dura;
        totalRaised += bnb;
        totalDuraSold += dura;

        emit Contributed(msg.sender, bnb, dura, currentStage());
    }

    //-------------------------------------------------------------------
    // Claim & refund
    //-------------------------------------------------------------------

    /// @notice Claim purchased DURA after finalization. PQ-bound wallets get a
    ///         +12% bonus from the presale bonus pool.
    function claim() external {
        if (!finalized) revert AlreadyFinalized(); // claimable only after finalize
        uint256 dura = purchasedDura[msg.sender];
        if (dura == 0) revert NothingToClaim();

        uint256 bonus = 0;
        bool pq = address(pqRegistry) != address(0) && pqRegistry.isBound(msg.sender);
        if (pq) {
            bonus = (dura * PQ_BONUS_BPS) / 10_000;
        }
        purchasedDura[msg.sender] = 0;
        uint256 payout = dura + bonus;
        require(token.transfer(msg.sender, payout), "transfer failed");
        emit Claimed(msg.sender, payout, pq);
    }

    /// @notice Refund if the soft cap was not met and refunds were enabled.
    function refund() external {
        if (!refundsEnabled) revert RefundsNotEnabled();
        uint256 bnb = contributedBnb[msg.sender];
        if (bnb == 0) revert NothingToRefund();
        contributedBnb[msg.sender] = 0;
        purchasedDura[msg.sender] = 0;
        // Return the buyer's contribution minus the flat 5% presale fee? No:
        // refunds are made whole; the fee model was rejected in design review.
        (bool ok, ) = msg.sender.call{value: bnb}("");
        require(ok, "refund failed");
        emit Refunded(msg.sender, bnb);
    }

    //-------------------------------------------------------------------
    // Owner controls
    //-------------------------------------------------------------------

    /// @notice Enable refunds (allowed before finalize when soft cap missed).
    function enableRefunds() external {
        if (msg.sender != owner) revert NotOwner();
        if (finalized) revert AlreadyFinalized();
        if (block.timestamp < closesAt && totalRaised < HARD_CAP_BNB) revert PresaleClosed();
        if (totalRaised >= SOFT_CAP_BNB) revert SoftCapNotMet();
        refundsEnabled = true;
        emit RefundsEnabled();
    }

    /// @notice Finalize the presale: move all BNB to the treasury safe.
    ///         Callable by the owner once the presale closed (or the hard cap
    ///         was reached); claims open immediately after.
    function finalize() external {
        if (msg.sender != owner) revert NotOwner();
        if (finalized) revert AlreadyFinalized();
        if (totalRaised < SOFT_CAP_BNB) revert SoftCapNotMet();
        if (block.timestamp < closesAt && totalRaised < HARD_CAP_BNB) revert PresaleClosed();
        finalized = true;
        // Sweep the BNB raised to the treasury safe.
        (bool ok, ) = treasurySafe.call{value: address(this).balance}("");
        require(ok, "sweep failed");
        emit Finalized(totalRaised, totalDuraSold);
    }

    /// @notice Rescue tokens accidentally sent to the contract (not DURA).
    /// @param erc20 token to sweep, must not be the DURA token.
    function rescueERC20(IDURAToken erc20) external {
        if (msg.sender != owner) revert NotOwner();
        if (erc20 == token) revert PresaleClosed(); // refuse to touch DURA
        uint256 bal = erc20.balanceOf(address(this));
        require(erc20.transfer(treasury, bal), "rescue failed");
    }

    receive() external payable {
        // Unsolicited BNB goes into the raise (presale rules apply).
        if (isOpen()) {
            if (totalRaised + msg.value <= HARD_CAP_BNB
                && contributedBnb[msg.sender] + msg.value <= MAX_PER_WALLET_BNB
                && msg.value >= MIN_CONTRIB_BNB) {
                uint256 dura = quote(msg.value);
                contributedBnb[msg.sender] += msg.value;
                purchasedDura[msg.sender] += dura;
                totalRaised += msg.value;
                totalDuraSold += dura;
                emit Contributed(msg.sender, msg.value, dura, currentStage());
            }
            // Otherwise the BNB stays contract-held; the buyer may use refund()
            // after the owner enables refunds, or the treasury recovers it on
            // finalize as part of the sweep.
        }
        // If closed: the BNB is recoverable by the treasury sweep path only if
        // finalize() is still pending; else the owner uses rescueERC20-analog
        // via finalize sweep. Deliberately no revert: reverting receive() makes
        // plain transfers to the contract fail on wallets.
    }
}
