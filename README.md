<sub>**DuiArte** · quantitative research · [methodology](https://github.com/DuiArte/ltcma-methodology) · [findings](https://github.com/DuiArte/findings-archive) · [detector](https://github.com/DuiArte/synthetic-backtest-detector) · [live site](https://duiarte.github.io/ltcma/)</sub>

# equity-curve-recipes

**Two correct ways to draw an account's equity curve, and the one everyone draws
instead.** If your curve jumped 40% the day you moved cash between funds, or
shows a loss the day you withdrew, you're plotting the naive curve. Most people
are.

![deps](https://img.shields.io/badge/deps-stdlib%20only-blue)
![license](https://img.shields.io/badge/license-MIT-green)

```
python demo.py     # the same toy account, three curves, the artifacts on display
```

## The problem

The first curve everyone plots is `market value + cash`, daily. On a real
brokerage account that series mixes two things that must never be mixed:
**performance** (prices moved, you realized gains) and **capital flows**
(deposits, withdrawals, sweeps between sub-accounts). Every flow prints as fake
performance — a deposit looks like a great day, parking cash in a sibling money
market fund looks like a crash. On an account with active cash management the
fake moves can dwarf the real ones; we've watched a naive curve print a phantom
−75% day that was a cash sweep.

There are two honest alternatives, and they answer **different questions**.
Most curve bugs come from wanting one chart to answer both.

## Recipe A — the performance curve (flow-immune)

> *"How is the strategy doing?"*

```
equity(t) = FIXED_BASE + cumulative_realized(t) + unrealized(t)
```

- **FIXED_BASE** is a constant — the capital pool the strategy is measured
  against. It never moves with deposits; profits compound on top of it.
- **unrealized(t)** = market value − cost basis of open positions.
- **cumulative_realized(t)** = closed-trade P&L, summed.

Why it's flow-immune: a buy raises market value and cost basis by the same
amount (unrealized unchanged); a deposit raises cash, which is *not in the
formula*; a sweep to a sibling fund leaves all three terms untouched. Only
prices and closed trades can move this line. That is the definition of a
performance curve.

**Two implementation rules that earn their keep:**

1. **Realized P&L comes from the custodian's records, never reconstructed from
   your own trade blotter.** The moment the custodian's share count disagrees
   with your blotter (a missed ticket, a transfer-in, a split), the
   reconstruction books the entire discrepancy's cost basis as fake realized
   P&L. Undocumented share *increases* are buys (cost basis up, P&L untouched);
   undocumented *decreases* are sells (realized at the implied price). Treating
   them any other way fabricates profit.
2. **Scope the curve to one sleeve and its own cash.** A fixed base only makes
   sense for the pool that actually trades. Running Recipe A over a whole
   account that also holds externally-funded money market positions produces
   nonsense returns — the external capital isn't the strategy's.

## Recipe B — the capital balance (flows visible, marked)

> *"How much money is in the account?"*

```
balance(t) = sum of market value of EVERYTHING, all sleeves, plus cash
```

Deposits make it rise, withdrawals make it fall — **by design**. This is the
honest answer to the balance question; it is not a performance index and must
never be dressed as one. The one discipline it needs: **mark the material flow
events on the chart** (we use ◆ markers with the flow amount), so a reader never
mistakes a funding event for a drawdown or a hot streak.

## The demo

`demo.py` builds a 120-day toy account — a deposit, a buy, a partial sell, a
cash sweep — and prints all three curves. The naive curve shows a fake +500,000
"gain" and a fake −399,500 "loss"; Recipe A moves only on price and the realized
sale; Recipe B shows the deposit as a marked flow and correctly ignores the
internal sweep. Assertions at the bottom pin the invariants.

## Two more traps from production (cheap to avoid, expensive to discover)

- **The mid-split snapshot.** A custodian snapshot taken between a split's price
  re-basing and its share-count update multiplies pre-split shares by post-split
  prices — a phantom −87% position for a day. Guard: a split is confirmed only
  when the *average-cost* series re-bases by the same factor as the price series;
  a real crash moves price but not average cost.
- **Don't interpolate between sparse snapshots.** If you only have weekly
  statements, the honest curve is a step function. Smoothing fabricates daily
  marks that never existed.

## License

MIT.

---

<sub>Distilled from a live multi-sleeve brokerage book where every artifact above
was hit in production. The research program's full public record, negative
results included, is at
<a href="https://duiarte.github.io/ltcma/research.html">duiarte.github.io/ltcma/research.html</a>.</sub>
