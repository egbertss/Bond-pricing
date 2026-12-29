"""Market data from free sources. Every function may raise; callers decide the fallback."""
from __future__ import annotations

import sys
from datetime import date, datetime
from functools import lru_cache

import requests

TIMEOUT = 20
FRED_CURVE = {"DGS1MO": 1 / 12, "DGS3MO": 0.25, "DGS6MO": 0.5, "DGS1": 1, "DGS2": 2, "DGS3": 3,
              "DGS5": 5, "DGS7": 7, "DGS10": 10, "DGS20": 20, "DGS30": 30}
FRED_OAS = {"AAA": "BAMLC0A1CAAA", "AA": "BAMLC0A2CAA", "A": "BAMLC0A3CA", "BBB": "BAMLC0A4CBBB",
            "BB": "BAMLH0A1HYBB", "B": "BAMLH0A2HYB", "CCC": "BAMLH0A3HYC"}
YF_CURVE = {"^IRX": 0.25, "^FVX": 5, "^TNX": 10, "^TYX": 30}
MANUAL_CURVE = [(0.25, 0.040), (2, 0.038), (5, 0.040), (10, 0.043), (30, 0.046)]

Curve = list[tuple[float, float]]


def _warn(msg: str) -> None:
    print(f"[bondpricer] {msg}", file=sys.stderr)


@lru_cache(maxsize=64)
def fred_latest(series_id: str) -> tuple[date, float]:
    """Latest non-missing FRED value (as a decimal) via the public CSV endpoint, no API key."""
    r = requests.get("https://fred.stlouisfed.org/graph/fredgraph.csv",
                     params={"id": series_id}, timeout=TIMEOUT)
    r.raise_for_status()
    for line in reversed(r.text.strip().splitlines()[1:]):
        d, v = line.split(",")[:2]
        if v not in (".", ""):
            return datetime.fromisoformat(d).date(), float(v) / 100
    raise ValueError(f"no data for {series_id}")


def get_curve() -> tuple[Curve, date, str]:
    """Treasury par curve. Tries FRED, then Yahoo, then a manual curve."""
    try:
        pts, asof = [], None
        for sid, yrs in FRED_CURVE.items():
            d, y = fred_latest(sid)
            pts.append((yrs, y))
            asof = max(asof, d) if asof else d
        return sorted(pts), asof, "FRED"
    except Exception as e:  # noqa: BLE001
        _warn(f"FRED failed: {e}")
    try:
        import yfinance as yf
        pts = []
        for t, yrs in YF_CURVE.items():
            h = yf.Ticker(t).history(period="5d")
            if not h.empty:
                pts.append((yrs, float(h["Close"].iloc[-1]) / 100))
        if pts:
            return sorted(pts), date.today(), "Yahoo (^IRX, ^FVX, ^TNX, ^TYX)"
    except Exception as e:  # noqa: BLE001
        _warn(f"yfinance failed: {e}")
    _warn("using MANUAL_CURVE, results are illustrative only")
    return MANUAL_CURVE, date.today(), "MANUAL (illustrative)"


def interpolate(curve: Curve, t: float) -> float:
    """Linear interpolation, flat beyond the ends."""
    if t <= curve[0][0]:
        return curve[0][1]
    if t >= curve[-1][0]:
        return curve[-1][1]
    for (t0, y0), (t1, y1) in zip(curve, curve[1:]):
        if t0 <= t <= t1:
            return y0 + (y1 - y0) * (t - t0) / (t1 - t0)
    raise AssertionError("unreachable")


def credit_spread(rating: str) -> float:
    """ICE BofA option-adjusted spread for a rating bucket, as a decimal."""
    return fred_latest(FRED_OAS[rating.upper()])[1]


def terms_from_cusip(cusip: str) -> dict:
    """US Treasury coupon and maturity from TreasuryDirect."""
    r = requests.get("https://www.treasurydirect.gov/TA_WS/securities/search",
                     params={"cusip": cusip, "format": "json"}, timeout=TIMEOUT)
    r.raise_for_status()
    rows = r.json()
    if not rows:
        raise ValueError("CUSIP not found (TreasuryDirect covers US Treasuries only)")
    row = sorted(rows, key=lambda x: x.get("issueDate", ""))[-1]
    rate = row.get("interestRate") or row.get("couponRate") or 0
    return {"coupon": float(rate) / 100,
            "maturity": datetime.fromisoformat(row["maturityDate"][:10]).date(),
            "name": f"{row.get('securityTerm', '')} {row.get('securityType', '')}".strip()}


def etf_quote(ticker: str) -> dict:
    """Live bid/ask of a bond ETF. Values are None outside market hours."""
    import yfinance as yf
    info = yf.Ticker(ticker).info
    bid, ask = info.get("bid") or 0, info.get("ask") or 0
    if bid and ask:
        return {"ticker": ticker, "bid": bid, "ask": ask,
                "spread_pct": (ask - bid) / ((ask + bid) / 2) * 100}
    return {"ticker": ticker, "bid": None, "ask": None, "spread_pct": None}
