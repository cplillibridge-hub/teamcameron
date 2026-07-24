# Latency Research Bot (paper trading only)

A research system that studies whether short-duration BTC Up/Down prediction
markets lag the live BTC price — the "latency trading" idea from the viral
reel — **without ever placing a real order**.

## What it does

1. Streams live BTCUSDT trades from the official Binance websocket.
2. Discovers active short-duration "Bitcoin Up or Down" markets via the
   Polymarket Gamma API and streams their order books over the CLOB
   market websocket.
3. Records timestamped best bids/asks, depth, BTC price, each market's
   opening price, expiry, and its **verbatim resolution rules** to CSV.
4. Estimates the fair probability of the Up outcome from the current BTC
   price, time remaining, and EWMA realized volatility (digital-option
   pricing under driftless Brownian motion).
5. Flags an opportunity only when the estimated edge stays positive after
   the market fee, spread, simulated slippage, and a safety margin.
6. Simulates execution honestly: orders fill against the book as it stands
   **after** a configurable round-trip latency, touch liquidity survives
   only probabilistically, fills walk displayed depth (partial fills and
   outright misses happen), and nothing ever fills above the limit price.
7. Writes every tick, book, signal, and hypothetical trade to CSV under
   `data/`.
8. Includes reconnect-with-backoff on both feeds, stale-feed detection,
   clock-skew monitoring, a simulated-exposure cap, a file-based kill
   switch, a test suite, and a performance report.

## What it deliberately cannot do

Live execution exists only as a **permanently disabled interface**
(`latency_bot/execution.py`):

- there is no `--live` flag, no env var, and no config key that enables it;
- `DisabledLiveExecution.place_order` raises unconditionally — it reads no
  state, so flipping attributes changes nothing;
- the class refuses subclassing, so no code path can swap in a working
  implementation;
- the package never touches wallets or private keys (enforced by a test).

Going live would require deliberately writing new code — a human decision,
never a runtime one. Before even considering that, verify (a) the paper
results stay positive on unseen data under pessimistic cost assumptions,
and (b) that you are legally eligible to access the markets in question
from your jurisdiction.

## Setup

Requires Python 3.12+.

```bash
cd latency-research-bot
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

## Run

```bash
python -m latency_bot.app                 # start recording + paper trading
python -m latency_bot.app --report        # print performance report
python -m latency_bot.app --config my.json --data-dir runs/aug1
```

Stop everything instantly by creating the kill-switch file:

```bash
touch KILL
```

## Test

```bash
pytest
```

All tests run offline; no network access or API keys are needed.

## Configuration

All knobs live in `latency_bot/config.py` and can be overridden with a JSON
file via `--config`. The ones that matter most for honest research:

| Key | Meaning |
| --- | --- |
| `taker_fee_bps` | the *actual* market fee — set it, don't assume zero |
| `safety_margin` | extra probability-points of edge required before flagging |
| `simulated_latency_ms` | round-trip delay between signal and simulated fill |
| `fill_probability_at_touch` | chance displayed touch liquidity still exists |
| `max_open_exposure_usd` | cap on hypothetical exposure |
| `stale_feed_sec` / `max_clock_skew_ms` | halt signals when data can't be trusted |

## Reading the results

`python -m latency_bot.app --report` prints, among other things:

- **fill rate** — how often the simulated order got any fill at all;
- **Brier score** of the model's fair probabilities against actual outcomes
  (0.25 is a coin flip; lower is better);
- **avg predicted vs realized edge** — if realized is far below predicted,
  the cost/fill assumptions are too kind and the strategy likely isn't real.

A strategy is only interesting if PnL stays positive on *unseen* data after
every cost, with the fill assumptions made pessimistic.

## Important caveats

- Market resolution follows each market's **rules text** (recorded in
  `data/markets.csv`), which may reference a specific candle or price
  source — not simply the latest BTC print. The built-in settlement is a
  research approximation; audit it against official resolutions.
- Other bots watch the same feeds. Displayed liquidity can vanish; the
  simulator models that, but reality can be worse.
- Simulated profitability is evidence for more research, not for trading.
