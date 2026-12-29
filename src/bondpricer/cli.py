import argparse

from .pricer import HALF_SPREAD_PCT, price_bond


def main(argv=None) -> None:
    p = argparse.ArgumentParser(prog="bondpricer", description="Model price for a bond from free market data.")
    p.add_argument("--cusip", help="US Treasury CUSIP (terms fetched automatically)")
    p.add_argument("--isin", help="label only, enter terms with --coupon and --maturity")
    p.add_argument("--coupon", type=float, help="annual coupon in percent")
    p.add_argument("--maturity", help="YYYY-MM-DD")
    p.add_argument("--freq", type=int, default=2)
    p.add_argument("--rating", help="AAA, AA, A, BBB, BB, B or CCC")
    p.add_argument("--extra-bp", type=float, default=0.0)
    p.add_argument("--quote", type=float, help="flat price per 100")
    p.add_argument("--sector", choices=list(HALF_SPREAD_PCT), default="ig")
    p.add_argument("--settle", help="YYYY-MM-DD, default today")
    p.add_argument("--daycount", choices=["ACT/ACT", "30/360"], default="ACT/ACT")
    a = p.parse_args(argv)
    if not a.cusip and (a.coupon is None or not a.maturity):
        p.error("give --cusip, or --coupon and --maturity")
    print(price_bond(settle=a.settle, cusip=a.cusip, isin=a.isin, coupon=a.coupon, maturity=a.maturity,
                     freq=a.freq, rating=a.rating, extra_bp=a.extra_bp, quote=a.quote, sector=a.sector,
                     daycount=a.daycount).report())


if __name__ == "__main__":
    main()
