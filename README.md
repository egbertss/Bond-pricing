# bondpricer

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/egbertss/bondpricer/blob/main/notebooks/colab_all_in_one.ipynb) [![tests](https://github.com/egbertss/bondpricer/actions/workflows/ci.yml/badge.svg)](https://github.com/egbertss/bondpricer/actions)

Flat, accrued and full (dirty) bond prices, YTM, duration, convexity and realised returns, driven by free market data.

> **Model prices only.** No free source has live quotes for a single bond. Prices come from discounting cash flows at the
> current Treasury curve (FRED) plus an optional rating spread. For education and rough checks, not for trading or advice.
> Always confirm against Bloomberg, your broker or the issuer.

## What it does
- Accrued interest, flat price and full price (ACT/ACT and 30/360)
- Price from yield, YTM from price, modified duration and convexity
- Realised return when coupons are **not** reinvested at the YTM, or when you sell early
- Live Treasury curve from FRED (yfinance fallback) and ICE BofA credit spreads by rating
- Treasury terms by CUSIP from TreasuryDirect
- Approximate bid and ask from a half-spread assumption, plus live bond ETF bid/ask as a sector check

## How to run it

### Option A: Google Colab (no install)
1. Click the **Open in Colab** badge above, or go to colab.research.google.com, choose File > Open notebook > GitHub, and paste `egbertss/bondpricer`.
2. Pick `notebooks/colab_all_in_one.ipynb`.
3. Run all cells (Runtime > Run all). The first cell installs the packages.
4. Edit the cell titled **YOUR INPUTS** (coupon, maturity, rating, optional broker quote) and re-run it.

Colab also works with the package itself. In a new notebook:
```python
!pip -q install git+https://github.com/egbertss/bondpricer.git yfinance
from bondpricer import price_bond
print(price_bond(isin="XYZ", coupon=6.0, maturity="2036-03-15", rating="BBB", quote=107.0).report())
```

### Option B: VS Code
1. Install Python 3.9 or newer and VS Code with the **Python** extension.
2. Clone and open the folder:
   ```bash
   git clone https://github.com/egbertss/bondpricer.git
   cd bondpricer
   code .
   ```
3. Create an environment and install:
   ```bash
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -e ".[dev,yahoo,plots]"
   ```
4. In VS Code press Ctrl+Shift+P (Cmd+Shift+P on Mac), choose **Python: Select Interpreter**, and pick `.venv`.
5. Open `examples/example.py` and press the Run button, or from the terminal:
   ```bash
   python examples/example.py
   bondpricer --isin XYZ --coupon 6 --maturity 2036-03-15 --rating BBB --quote 107
   pytest
   ```
6. To use the notebook, install the **Jupyter** extension and open `notebooks/colab_all_in_one.ipynb`.

## Install
```bash
pip install git+https://github.com/egbertss/bondpricer.git
pip install "bondpricer[yahoo]"   # optional, for the yfinance fallback and ETF quotes
```

## Command line
```bash
# US Treasury by CUSIP
bondpricer --cusip 91282CKX0 --quote 99.50

# Corporate bond: ISIN is only a label, you give the terms
bondpricer --isin US037833DT41 --coupon 3.45 --maturity 2046-02-09 --rating AA --daycount 30/360
```

## Python
```python
from bondpricer import price_bond, realised_return

r = price_bond(isin="XYZ", coupon=6.0, maturity="2036-03-15", rating="BBB", quote=107.0)
print(r.report())
r.full, r.accrued, r.flat, r.mod_duration, r.implied_ytm

# 10y 6% bond bought at par, coupons reinvested at 4%
realised_return(100, 0.06, 2, 20, 0.04)
```

## Method
Full price is the present value of the remaining cash flows, discounted with a fractional first period:

`P = sum_k CF_k / (1 + y/f)^(w + k)`, where `w` is the fraction of the coupon period left to the next coupon.
Flat price is full price minus accrued interest. Yield is bond-equivalent (annual rate = periodic rate x frequency).

## Limits
- Zero coupon bonds, floaters, callables and inflation-linked bonds are not supported.
- No holiday calendars, end-of-month rules or ex-dividend periods.
- FRED gives par yields. Pricing other coupons off them is an approximation.
- Rating spreads are index averages, not your bond's own spread.

## Develop
```bash
git clone https://github.com/egbertss/bondpricer && cd bondpricer
pip install -e ".[dev,yahoo,plots]"
pytest
ruff check src tests
```
`notebooks/colab_all_in_one.ipynb` is a standalone version you can open in Colab with no install step.

## Licence
MIT. Data from FRED, TreasuryDirect and Yahoo Finance is subject to their own terms.
