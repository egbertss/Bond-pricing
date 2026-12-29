"""Run in VS Code: open this file and press the Run button, or `python examples/example.py`."""
from bondpricer import price_bond, realised_return

# Corporate bond: you give the terms (the ISIN is only a label)
r = price_bond(isin="US037833DT41", coupon=3.45, maturity="2046-02-09",
               rating="AA", daycount="30/360")
print(r.report())

# Same style of bond with a broker quote, to see the implied yield
r = price_bond(isin="XYZ", coupon=6.0, maturity="2036-03-15", rating="BBB", quote=107.0)
print("\n" + r.report())

# 10y 6% bond bought at par, coupons reinvested at 4% instead of 6%
x = realised_return(100, 0.06, 2, 20, 0.04)
print(f"\nReinvest at 4%: bond-equivalent {x['bond_equiv']:.2%}, effective {x['effective']:.2%}")
