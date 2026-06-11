#!/usr/bin/env python3
"""Why your equity curve lies, in ~100 lines.

Simulates a toy brokerage account (deposits, buys, a partial sell, a cash sweep
to a sibling fund) and draws the SAME account three ways:

  naive    Sum(market value + account cash) each day. The thing everyone plots
           first. Every capital flow prints as fake "performance".
  recipe_a Performance curve: fixed_base + cumulative_realized + unrealized.
           Flow-immune by construction — flows move cost and value together.
  recipe_b Raw capital balance: whole-account value, flows VISIBLE and marked.
           Not a performance index and never pretends to be.

Run it:  python demo.py
No dependencies beyond the standard library.
"""
from __future__ import annotations

DAYS = 120
BASE = 1_000_000.0          # recipe A's fixed performance base (the recycled pool)

# a deterministic, boring price path for one stock (no randomness needed:
# the artifacts we demonstrate come from FLOWS, not volatility)
def price(day: int) -> float:
    return 100.0 + 0.25 * day + (8.0 if 55 <= day < 70 else 0.0)

# the account's event tape: (day, kind, args)
EVENTS = [
    (10, "deposit", 500_000.0),          # external money IN  -> not performance
    (30, "buy",     dict(shares=4000)),  # cash -> stock at market
    (60, "sell",    dict(shares=2000)),  # stock -> cash at market (real realized P&L)
    (80, "sweep",   400_000.0),          # cash parked OUT to a sibling fund -> not a loss
]

def run():
    cash, shares, cost_basis = 600_000.0, 0.0, 0.0   # account starts: cash only
    swept = 0.0                                       # sits in the sibling fund
    cum_realized = 0.0
    naive, recipe_a, recipe_b, flows = [], [], [], []

    for d in range(DAYS):
        px = price(d)
        for day, kind, arg in EVENTS:
            if day != d:
                continue
            if kind == "deposit":
                cash += arg
                flows.append((d, f"+{arg:,.0f} external deposit"))
            elif kind == "buy":
                n = arg["shares"]
                cash -= n * px
                cost_basis += n * px
                shares += n
            elif kind == "sell":
                n = arg["shares"]
                avg = cost_basis / shares
                cum_realized += n * (px - avg)        # realized vs average cost
                cost_basis -= n * avg
                cash += n * px
                shares -= n
            elif kind == "sweep":
                cash -= arg
                swept += arg                          # still the owner's money
                flows.append((d, f"-{arg:,.0f} swept to sibling fund"))

        mv = shares * px
        unrealized = mv - cost_basis
        naive.append(mv + cash)                       # the lying curve
        recipe_a.append(BASE + cum_realized + unrealized)
        recipe_b.append(mv + cash + swept)            # whole book, flows visible

    return naive, recipe_a, recipe_b, flows


def max_fake_move(series, true_pnl_days):
    """largest day move on a day with NO P&L event (pure-flow days)."""
    worst = (0.0, None)
    for i in range(1, len(series)):
        if i in true_pnl_days:
            continue
        chg = abs(series[i] - series[i - 1])
        if chg > worst[0]:
            worst = (chg, i)
    return worst


if __name__ == "__main__":
    naive, ra, rb, flows = run()
    # days where value MAY legitimately move: every day (prices drift) — so
    # isolate the two pure-flow days and measure the jump each curve prints there
    print(f"{'day':>4} {'naive':>14} {'recipe_a':>14} {'recipe_b':>14}")
    for d in (9, 10, 29, 30, 59, 60, 79, 80, DAYS - 1):
        print(f"{d:>4} {naive[d]:>14,.0f} {ra[d]:>14,.0f} {rb[d]:>14,.0f}")

    print("\npure-flow days (no P&L happened):")
    for d, label in flows:
        jn = naive[d] - naive[d - 1]
        ja = ra[d] - ra[d - 1]
        jb = rb[d] - rb[d - 1]
        print(f"  day {d:>3} {label:34s} naive jumps {jn:+12,.0f} | "
              f"recipe_a {ja:+8,.0f} | recipe_b {jb:+12,.0f} (marked as flow)")

    print(f"\nfinal:   naive {naive[-1]:,.0f}   recipe_a {ra[-1]:,.0f}   recipe_b {rb[-1]:,.0f}")
    print("recipe_a return on base: "
          f"{(ra[-1] - BASE) / BASE:+.2%}  <- the only number here that is performance")

    # invariants: on flow days, recipes A and B must move by the PRICE P&L only
    # (day 80 the book holds 2000 shares drifting +0.25 -> a real +500), while
    # naive additionally prints the flow as fake performance.
    assert abs(ra[10] - ra[9]) < 1e-6, "recipe A must ignore the deposit (no position yet)"
    assert abs((ra[80] - ra[79]) - 500.0) < 1e-6, "recipe A on sweep day = price P&L only"
    assert abs((rb[10] - rb[9]) - 500_000) < 1e-6, "recipe B shows the deposit, as a flow"
    assert abs((rb[80] - rb[79]) - 500.0) < 1e-6, "recipe B whole-book: a sweep is internal"
    assert abs((naive[80] - naive[79]) - (-400_000 + 500.0)) < 1e-6, "naive prints the sweep as a loss"
    print("\nall invariants hold.")
