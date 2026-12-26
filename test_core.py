from datetime import date

import pytest

from bondpricer import core

S, M = date(2026, 1, 15), date(2036, 1, 15)  # settle on a coupon date, 10y bond


def test_price_on_coupon_date_matches_textbook():
    # 6% semi-annual, 10y: 5% -> 107.7946, 6% -> 100, 7% -> 92.8938 (per 100)
    assert core.full_price_from_yield(0.05, S, M, 0.06) == pytest.approx(107.7946, abs=1e-3)
    assert core.full_price_from_yield(0.06, S, M, 0.06) == pytest.approx(100.0, abs=1e-9)
    assert core.full_price_from_yield(0.07, S, M, 0.06) == pytest.approx(92.8938, abs=1e-3)


def test_convexity_gain_exceeds_loss():
    p = lambda y: core.full_price_from_yield(y, S, M, 0.06)
    assert p(0.05) - p(0.06) > p(0.06) - p(0.07)


def test_ytm_round_trip():
    price = core.full_price_from_yield(0.043, date(2026, 10, 9), date(2034, 5, 15), 0.0425)
    assert core.ytm_from_full_price(price, date(2026, 10, 9), date(2034, 5, 15), 0.0425) == pytest.approx(0.043, abs=1e-9)


def test_accrued_act_act():
    ai, last, nxt = core.accrued_interest(date(2026, 4, 15), M, 0.06)
    assert (last, nxt) == (date(2026, 1, 15), date(2026, 7, 15))
    assert ai == pytest.approx(3 * 90 / 181)


def test_accrued_zero_on_coupon_date():
    assert core.accrued_interest(S, M, 0.06)[0] == 0


def test_30_360():
    assert core.days_30_360(date(2026, 1, 31), date(2026, 3, 31)) == 60


def test_flat_plus_accrued_is_full_between_coupons():
    s = date(2026, 4, 15)
    full = core.full_price_from_yield(0.05, s, M, 0.06)
    ai = core.accrued_interest(s, M, 0.06)[0]
    assert full - ai < full


def test_realised_return_equals_ytm_when_reinvesting_at_ytm():
    x = core.realised_return(100, 0.06, 2, 20, 0.06)
    assert x["total"] == pytest.approx(180.611, abs=1e-3)
    assert x["bond_equiv"] == pytest.approx(0.06, abs=1e-9)


def test_realised_return_lower_reinvestment():
    x = core.realised_return(100, 0.06, 2, 20, 0.04)
    assert x["total"] == pytest.approx(172.892, abs=1e-3)
    assert x["bond_equiv"] == pytest.approx(0.0555, abs=1e-4)


def test_sell_early_scenario():
    sale = core.full_price_from_yield(0.05, S, date(2033, 1, 15), 0.06)
    x = core.realised_return(100, 0.06, 2, 6, 0.03, sale_full_price=sale)
    assert x["hpr"] == pytest.approx(0.2453, abs=1e-4)
    assert x["bond_equiv"] == pytest.approx(0.0745, abs=1e-4)


def test_duration_positive_and_shorter_for_shorter_bond():
    d10, _ = core.risk_measures(0.06, S, M, 0.06)
    d5, _ = core.risk_measures(0.06, S, date(2031, 1, 15), 0.06)
    assert d10 > d5 > 0


def test_bad_inputs():
    with pytest.raises(ValueError):
        core.coupon_dates(M, S, 2)
    with pytest.raises(ValueError):
        core.coupon_dates(S, M, 3)
    with pytest.raises(ValueError):
        core.accrued_interest(S, M, 0.06, daycount="ACT/360")
