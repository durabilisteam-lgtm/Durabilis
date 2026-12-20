"""Integer-arithmetic checks for the bonus-inclusive presale allocation."""

PRESALE_ALLOCATION = 300_000_000 * 10**18
BONUS_BPS = 1_200
STAGE_BNB = (40, 60, 100)
WEIGHTED_BNB = 40 * 3 + 60 * 2 + 100


def _rates():
    base_allocation = PRESALE_ALLOCATION * 10_000 // (10_000 + BONUS_BPS)
    rate_unit = base_allocation // WEIGHTED_BNB
    return (3 * rate_unit, 2 * rate_unit, rate_unit)


def test_stage_rates_make_each_later_stage_more_expensive():
    stage1, stage2, stage3 = _rates()
    assert stage1 > stage2 > stage3
    assert stage1 == stage2 * 3 // 2
    assert stage2 == stage3 * 2


def test_all_stage_sales_and_maximum_bonuses_fit_inside_300m():
    rates = _rates()
    base_sold = sum(bnb * rate for bnb, rate in zip(STAGE_BNB, rates))
    bonus_reserved = base_sold * BONUS_BPS // 10_000
    committed = base_sold + bonus_reserved

    assert committed <= PRESALE_ALLOCATION
    # Integer-wei division and per-stage bonus rounding may leave only dust.
    assert PRESALE_ALLOCATION - committed < 400


def test_stage_allocation_uses_the_full_raise_schedule():
    rates = _rates()
    assert sum(bnb * rate for bnb, rate in zip(STAGE_BNB, rates)) > 0
    assert sum(STAGE_BNB) == 200
