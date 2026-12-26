"""Pure bond maths. No network, no I/O, fully testable."""
from __future__ import annotations

import calendar
from datetime import date

DAYCOUNTS = ("ACT/ACT", "30/360")


def add_months(d: date, months: int) -> date:
    """Move a date by whole months, clamping the day to the month length."""
    m = d.month - 1 + months
    y = d.year + m // 12
    m = m % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def _check(settle: date, maturity: date, freq: int) -> None:
    if freq not in (1, 2, 4, 12):
        raise ValueError("freq must be 1, 2, 4 or 12 (zero coupon bonds are not supported)")
    if settle >= maturity:
        raise ValueError("settlement must be before maturity")


def coupon_dates(settle: date, maturity: date, freq: int) -> tuple[date, date]:
    """Last and next coupon dates around settlement, stepping back from maturity."""
    _check(settle, maturity, freq)
    step = 12 // freq
    n, nxt = 0, maturity
    while add_months(maturity, -step * (n + 1)) > settle:
        n += 1
        nxt = add_months(maturity, -step * n)
    return add_months(maturity, -step * (n + 1)), nxt


def days_30_360(d1: date, d2: date) -> int:
    """US (NASD) 30/360 day count."""
    y1, m1, a = d1.year, d1.month, d1.day
    y2, m2, b = d2.year, d2.month, d2.day
    if a == 31:
        a = 30
    if b == 31 and a == 30:
        b = 30
    return 360 * (y2 - y1) + 30 * (m2 - m1) + (b - a)


def accrued_interest(settle: date, maturity: date, coupon: float, freq: int = 2,
                     face: float = 100.0, daycount: str = "ACT/ACT"):
    """Accrued interest, plus the surrounding coupon dates.

    coupon is a decimal (0.06 for 6%). Returns (accrued, last_coupon, next_coupon).
    """
    if daycount not in DAYCOUNTS:
        raise ValueError(f"daycount must be one of {DAYCOUNTS}")
    last, nxt = coupon_dates(settle, maturity, freq)
    c = coupon * face / freq
    if daycount == "ACT/ACT":
        frac = (settle - last).days / (nxt - last).days
    else:
        frac = days_30_360(last, settle) / (360 / freq)
    return c * frac, last, nxt


def _setup(settle: date, maturity: date, coupon: float, freq: int):
    last, nxt = coupon_dates(settle, maturity, freq)
    w = (nxt - settle).days / (nxt - last).days  # fraction of a period to the next coupon
    n, d = 0, nxt
    while d < maturity:
        d = add_months(d, 12 // freq)
        n += 1
    return w, n, coupon * 100 / freq


def full_price_from_yield(y: float, settle: date, maturity: date, coupon: float, freq: int = 2) -> float:
    """Full (dirty) price per 100 at bond-equivalent yield y."""
    w, n, c = _setup(settle, maturity, coupon, freq)
    r = y / freq
    return sum((c + (100.0 if k == n else 0.0)) / (1 + r) ** (w + k) for k in range(n + 1))


def ytm_from_full_price(full: float, settle: date, maturity: date, coupon: float, freq: int = 2) -> float:
    """Bond-equivalent YTM from a full price per 100 (bisection)."""
    lo, hi = -0.5, 1.5
    for _ in range(200):
        mid = (lo + hi) / 2
        if full_price_from_yield(mid, settle, maturity, coupon, freq) > full:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def risk_measures(y: float, settle: date, maturity: date, coupon: float, freq: int = 2):
    """Modified duration and convexity by bumping the yield 1bp each way."""
    h = 1e-4
    p0 = full_price_from_yield(y, settle, maturity, coupon, freq)
    up = full_price_from_yield(y + h, settle, maturity, coupon, freq)
    dn = full_price_from_yield(y - h, settle, maturity, coupon, freq)
    return -(up - dn) / (2 * h * p0), (up + dn - 2 * p0) / (h ** 2 * p0)


def realised_return(price_paid_full: float, coupon: float, freq: int, n_periods: int,
                    reinvest_rate: float, sale_full_price: float | None = None, face: float = 100.0) -> dict:
    """Return if coupons are reinvested at `reinvest_rate` instead of the YTM.

    Per 100 face. Pass the FULL price paid. Leave sale_full_price None to hold to maturity.
    """
    c = coupon * face / freq
    r = reinvest_rate / freq
    fv_coupons = sum(c * (1 + r) ** (n_periods - t) for t in range(1, n_periods + 1))
    total = fv_coupons + (face if sale_full_price is None else sale_full_price)
    per = (total / price_paid_full) ** (1 / n_periods) - 1
    return {"fv_coupons": fv_coupons, "total": total, "hpr": total / price_paid_full - 1,
            "bond_equiv": per * freq, "effective": (1 + per) ** freq - 1}
