from datetime import date

import pytest

from bondpricer import data, price_bond

CURVE = ([(0.25, 0.04), (2, 0.038), (5, 0.04), (10, 0.043), (30, 0.046)], date(2026, 10, 7), "TEST")


def test_price_bond_manual_terms(monkeypatch):
    monkeypatch.setattr(data, "credit_spread", lambda r: 0.01)
    r = price_bond(isin="X", coupon=6.0, maturity="2036-03-15", rating="BBB", settle="2026-10-09", curve=CURVE)
    assert r.yield_used == pytest.approx(r.treasury_yield + 0.01)
    assert r.flat == pytest.approx(r.full - r.accrued)
    assert r.bid_flat < r.flat < r.ask_flat
    assert "MODEL flat price" in r.report()


def test_quote_gives_implied_yield():
    r = price_bond(isin="X", coupon=6.0, maturity="2036-03-15", settle="2026-10-09", curve=CURVE, quote=107.0)
    assert r.implied_ytm is not None
    assert r.implied_spread_bp == pytest.approx((r.implied_ytm - r.treasury_yield) * 1e4)


def test_cusip_path_uses_treasury_sector(monkeypatch):
    monkeypatch.setattr(data, "terms_from_cusip",
                        lambda c: {"coupon": 0.0425, "maturity": date(2034, 5, 15), "name": "10-Year Note"})
    r = price_bond(cusip="91282CKX0", settle="2026-10-09", curve=CURVE)
    assert r.coupon == 0.0425 and "10-Year Note" in r.label


def test_missing_terms_raises():
    with pytest.raises(ValueError):
        price_bond(isin="X", curve=CURVE)


def test_interpolate_flat_ends_and_midpoint():
    c = CURVE[0]
    assert data.interpolate(c, 0.01) == 0.04
    assert data.interpolate(c, 100) == 0.046
    assert data.interpolate(c, 3.5) == pytest.approx(0.039)


def test_fred_parser(monkeypatch):
    class R:
        text = "DATE,DGS10\n2026-10-05,4.30\n2026-10-06,.\n"
        def raise_for_status(self): pass
    monkeypatch.setattr(data.requests, "get", lambda *a, **k: R())
    data.fred_latest.cache_clear()
    d, v = data.fred_latest("DGS10")
    assert d == date(2026, 10, 5) and v == pytest.approx(0.043)
