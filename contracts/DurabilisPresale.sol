// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;

/**
 * @title DurabilisPresale — the official Durabilis presale.
 *
 * Three ascending-price stages with a 3:2:1 DURA-per-BNB rate ratio. The
 * 200 BNB hard cap, 40 BNB soft cap and 2 BNB per-wallet cap are unchanged.
 * The 300,000,000 DURA presale allocation includes the maximum 12% PQ bonus.
 *
 * Stage rates are derived on-chain from the fixed allocation and bonus:
 *   Stage 1: ~2,363,445.378151 DURA/BNB (first 40 BNB; lowest unit price)
 *   Stage 2: ~1,575,630.252101 DURA/BNB (next 60 BNB)
 *   Stage 3: ~787,815.126050 DURA/BNB (last 100 BNB; highest unit price)
 *
 * A buyer whose wallet has an independently verified SHRINCS registration in QuantumRegistry when claiming receives
 * 12% extra DURA. The contract reserves the potential bonus for every purchase
 * against the same 300M allocation, so bonus claims can never exceed it.
 */
interface IDURAToken {
    function transfer(address to, uint256 value) external returns (bool);
    function balanceOf(address account) external view returns (uint256);
}

interface IQuantumRegistry {
    function isVerified(address owner) external view returns (bool);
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

    /// Maximum presale outlay, including all potential PQ bonuses.
    uint256 public constant PRESALE_ALLOCATION = 300_000_000 ether;
    /// Extra DURA (basis points) for wallets independently verified in QuantumRegistry.
    uint256 public constant PQ_BONUS_BPS = 1200; // 12%

    /// Base allocation before bonuses, rounded down to token wei.
    uint256 private constant BASE_ALLOCATION =
        (PRESALE_ALLOCATION * 10_000) / (10_000 + PQ_BONUS_BPS);
    /// 40*3 + 60*2 + 100*1 = 340 weighted BNB units.
    uint256 private constant RATE_UNIT = BASE_ALLOCATION / 340;

    /// DURA per 1 BNB per stage; each stage has a higher price than the last.
    uint256[3] public stageRates = [RATE_UNIT * 3, RATE_UNIT * 2, RATE_UNIT];
    /// Cumulative BNB thresholds: stage 1 ends at 40 BNB, stage 2 at 100 BNB.
    uint256[3] public stageCaps = [40 ether, 100 ether, 200 ether];

    //-------------------------------------------------------------------
    // State
    //-------------------------------------------------------------------
    mapping(address => uint256) public contributedBnb;
    mapping(address => uint256) public purchasedDura;
    /// Cumulative bonus reserved for each buyer, rounded once per wallet.
    mapping(address => uint256) public bonusReserved;
    uint256 public totalRaised;
    /// Base DURA purchased, excluding PQ bonuses.
    uint256 public totalDuraSold;
    /// Base DURA plus the maximum bonus reserved for all purchases.
    uint256 public totalDuraCommitted;
    uint64 public opensAt;
    uint64 public closesAt;
    bool public finalized;
    bool public refundsEnabled;
    address public immutable owner;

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
    error PresaleAllocationExceeded();
    error RefundsAlreadyEnabled();

    //-------------------------------------------------------------------
    // Constructor
    //-------------------------------------------------------------------
    constructor(
        IDURAToken token_,
        IQuantumRegistry pqRegistry_,
        address treasury_,
        address payable treasurySafe_,
        address owner_,
        uint64 opensAt_,
        uint64 closesAt_
    ) {
        if (address(token_) == address(0) || address(pqRegistry_) == address(0)
            || treasury_ == address(0) || treasurySafe_ == address(0) || owner_ == address(0)) {
            revert ZeroAddress();
        }
        if (closesAt_ <= opensAt_) revert NotOpened();
        token = token_;
        pqRegistry = pqRegistry_;
        treasury = treasury_;
        treasurySafe = treasurySafe_;
        opensAt = opensAt_;
        closesAt = closesAt_;
        owner = owner_;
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

    /// @notice Whether the full presale allocation is escrowed and available for claims.
    function isFunded() public view returns (bool) {
        return token.balanceOf(address(this)) >= PRESALE_ALLOCATION;
    }

    /// @notice Whether the presale accepts contributions right now.
    /// @dev The sale remains closed until the entire claim allocation is funded.
    function isOpen() public view returns (bool) {
        return !finalized && !refundsEnabled && block.timestamp >= opensAt
            && block.timestamp < closesAt && isFunded();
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
        if (!isOpen()) {
            if (block.timestamp < opensAt) revert NotOpened();
            revert PresaleClosed();
        }
        _recordContribution(msg.sender, msg.value);
    }

    /// @dev Shared contribution path for explicit calls and plain BNB transfers.
    function _recordContribution(address buyer, uint256 bnb) internal {
        if (bnb < MIN_CONTRIB_BNB) revert ContributionTooSmall();
        if (totalRaised + bnb > HARD_CAP_BNB) revert HardCapReached();
        if (contributedBnb[buyer] + bnb > MAX_PER_WALLET_BNB) revert PerWalletCapExceeded();

        uint8 stage = currentStage();
        uint256 dura = quote(bnb);
        if (dura == 0) revert ContributionTooSmall();

        // Reserve the buyer's cumulative bonus delta. Rounding once per wallet
        // guarantees the reserved amount is never smaller than the eventual claim.
        uint256 newPurchased = purchasedDura[buyer] + dura;
        uint256 newBonusReserve = (newPurchased * PQ_BONUS_BPS) / 10_000;
        uint256 bonusReserveDelta = newBonusReserve - bonusReserved[buyer];
        uint256 commitment = dura + bonusReserveDelta;
        if (totalDuraCommitted + commitment > PRESALE_ALLOCATION) {
            revert PresaleAllocationExceeded();
        }

        contributedBnb[buyer] += bnb;
        purchasedDura[buyer] = newPurchased;
        bonusReserved[buyer] = newBonusReserve;
        totalRaised += bnb;
        totalDuraSold += dura;
        totalDuraCommitted += commitment;

        emit Contributed(buyer, bnb, dura, stage);
    }

    //-------------------------------------------------------------------
    // Claim & refund
    //-------------------------------------------------------------------

    /// @notice Claim purchased DURA after finalization. Independently verified PQ wallets
    ///         receive the 12% bonus reserved within the 300M presale allocation.
    function claim() external {
        if (!finalized) revert AlreadyFinalized(); // claimable only after finalize
        uint256 dura = purchasedDura[msg.sender];
        if (dura == 0) revert NothingToClaim();

        uint256 bonus = 0;
        bool pq = address(pqRegistry) != address(0) && pqRegistry.isVerified(msg.sender);
        if (pq) {
            bonus = (dura * PQ_BONUS_BPS) / 10_000;
        }
        purchasedDura[msg.sender] = 0;
        bonusReserved[msg.sender] = 0;
        uint256 payout = dura + bonus;
        require(token.transfer(msg.sender, payout), "transfer failed");
        emit Claimed(msg.sender, payout, pq);
    }

    /// @notice Refund if the soft cap was not met and refunds were enabled.
    function refund() external {
        if (finalized) revert AlreadyFinalized();
        if (!refundsEnabled) revert RefundsNotEnabled();
        uint256 bnb = contributedBnb[msg.sender];
        if (bnb == 0) revert NothingToRefund();
        uint256 dura = purchasedDura[msg.sender];
        uint256 reservedBonus = bonusReserved[msg.sender];
        contributedBnb[msg.sender] = 0;
        purchasedDura[msg.sender] = 0;
        bonusReserved[msg.sender] = 0;
        totalRaised -= bnb;
        totalDuraSold -= dura;
        totalDuraCommitted -= dura + reservedBonus;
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
        if (refundsEnabled) revert RefundsAlreadyEnabled();
        if (block.timestamp < closesAt) revert PresaleClosed();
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
        if (!isOpen()) {
            if (block.timestamp < opensAt) revert NotOpened();
            revert PresaleClosed();
        }
        _recordContribution(msg.sender, msg.value);
    }
}
