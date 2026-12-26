"""High level pricer: terms + curve + spread -> flat, full, bid/ask, risk."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from . import core, data

# Half-spread as a PERCENT of flat price (rules of thumb, tune with etf_quote())
HALF_SPREAD_PCT = {"treasury": 0.02, "ig": 0.20, "hy": 0.50, "illiquid": 1.00}


@dataclass
class BondResult:
    label: str
    settle: date
    maturity: date
    coupon: float
    years: float
    curve_source: str
    curve_asof: date
    treasury_yield: float
    spread: float
    yield_used: float
    last_coupon: date
    next_coupon: date
    days_accrued: int
    accrued: float
    flat: float
    full: float
    bid_flat: float
    ask_flat: float
    mod_duration: float
    convexity: float
    cash_for_face: float
    quote_flat: float | None = None
    implied_ytm: float | None = None
    implied_spread_bp: float | None = None
    quote_vs_model: float | None = None

    def report(self) -> str:
        L = [f"Bond              {self.label}",
             f"Coupon / maturity {self.coupon:.3%} / {self.maturity}  ({self.years:.2f}y, settle {self.settle})",
             f"Curve             {self.curve_source}, as of {self.curve_asof}",
             f"Treasury yield    {self.treasury_yield:.3%}"
             + (f"  + spread {self.spread * 1e4:.0f}bp" if self.spread else ""),
             f"Discount yield    {self.yield_used:.3%}",
             f"Last / next cpn   {self.last_coupon} / {self.next_coupon}  ({self.days_accrued} days accrued)",
             f"Accrued interest  {self.accrued:.4f}",
             f"MODEL flat price  {self.flat:.4f}   bid {self.bid_flat:.4f} / ask {self.ask_flat:.4f}",
             f"MODEL full price  {self.full:.4f}   cash for face: {self.cash_for_face:,.2f}",
             f"Mod. duration     {self.mod_duration:.2f}    Convexity {self.convexity:.1f}"]
        if self.quote_flat is not None:
            L += ["", f"Your quote        {self.quote_flat:.4f} flat",
                  f"Implied YTM       {self.implied_ytm:.3%}  ({self.implied_spread_bp:+.0f}bp vs Treasury curve)",
                  f"Quote vs model    {self.quote_vs_model:+.2f} points"]
        return "\n".join(L)


def price_bond(*, settle: date | str | None = None, cusip: str | None = None, isin: str | None = None,
               coupon: float | None = None, maturity: date | str | None = None, freq: int = 2,
               rating: str | None = None, extra_bp: float = 0.0, quote: float | None = None,
               sector: str = "ig", half_spread_pct: float | None = None, daycount: str = "ACT/ACT",
               face: float = 100_000, curve: tuple | None = None) -> BondResult:
    """Model price for a bond. `coupon` is in percent (6.0 for 6%). `quote` is a flat price per 100."""
    settle = date.fromisoformat(settle) if isinstance(settle, str) else (settle or date.today())
    maturity = date.fromisoformat(maturity) if isinstance(maturity, str) else maturity

    label = isin or "manual bond"
    if cusip:
        t = data.terms_from_cusip(cusip)
        cpn, maturity, label, sector = t["coupon"], t["maturity"], f"{cusip} ({t['name']})", "treasury"
    elif coupon is None or maturity is None:
        raise ValueError("give a cusip, or both coupon and maturity")
    else:
        cpn = coupon / 100

    years = (maturity - settle).days / 365.25
    cv, asof, source = curve or data.get_curve()
    base = data.interpolate(cv, years)
    spread = extra_bp / 1e4
    if rating:
        try:
            spread += data.credit_spread(rating)
        except Exception as e:  # noqa: BLE001
            data._warn(f"spread lookup failed ({e}), using 0bp. Pass extra_bp instead.")
    y = base + spread

    full = core.full_price_from_yield(y, settle, maturity, cpn, freq)
    ai, last, nxt = core.accrued_interest(settle, maturity, cpn, freq, 100.0, daycount)
    flat = full - ai
    h = flat * (HALF_SPREAD_PCT[sector] if half_spread_pct is None else half_spread_pct) / 100
    md, cx = core.risk_measures(y, settle, maturity, cpn, freq)

    res = BondResult(label, settle, maturity, cpn, years, source, asof, base, spread, y, last, nxt,
                     (settle - last).days, ai, flat, full, flat - h, flat + h, md, cx, full * face / 100)
    if quote is not None:
        y_mkt = core.ytm_from_full_price(quote + ai, settle, maturity, cpn, freq)
        res.quote_flat, res.implied_ytm = quote, y_mkt
        res.implied_spread_bp, res.quote_vs_model = (y_mkt - base) * 1e4, quote - flat
    return res
