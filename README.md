# DecayCurve — how long do Solana launches actually live?

**Live app:** https://richat1801.github.io/decaycurve/

A data investigation for the CoinGecko Long Tail hackathon (**Analytics, Data & Media** track, Superteam Earn). Every day thousands of tokens are born on Solana launchpads; almost nobody publishes what happens to them afterwards. DecayCurve followed hundreds of real launches from Pump.fun, letsBONK, Moonshot, Raydium LaunchLab and Boop.fun, checked each one's vital signs, and drew the survival curve — plus a live new-launch firehose and a live vital-signs checker so readers can test any token themselves.

## What it shows

- **Headline survival stats** — % of launches dead within 24 hours, still alive after a week / a month, and the graduation rate.
- **The decay curve** — share of each age group still "alive", charted.
- **Liquidity decay** — median deepest-pool liquidity by age group (log scale).
- **The funnel** — out of every 100 launches aged 24h+: how many graduated, are alive, are deep, are fading, are dead.
- **By launchpad** — the same vital signs split per launchpad.
- **Oldest survivors & biggest corpses** — named individual stories from the sample.
- **Born just now (live)** — the newest Solana pools, streamed from CoinGecko's new-pools feed.
- **Vital-signs checker (live)** — paste any Solana mint; get its age, deepest-pool liquidity, 24h activity, distance from ATH, graduation status, and a verdict under the study's published rules.

## Definitions (the whole study stands on these)

Measured on each token's **deepest current pool**:

- **Alive** — liquidity ≥ $10,000 **and** ≥ 10 trades in the last 24 hours.
- **Fading** — $1,000–$10,000 of liquidity, or deep but barely trading.
- **Dead** — under $1,000 of liquidity remains.
- **Born** — creation timestamp of the token's first CoinGecko-indexed pool.
- **Graduated** — launched on a bonding-curve launchpad and now also has a pool on a full AMM (PumpSwap, Raydium, Orca, Meteora, …).

## How CoinGecko is used

CoinGecko's onchain API (GeckoTerminal) is the only data source:

- **Cohort assembly** — `/networks/solana/dexes/{dex}/pools` listings for the launchpads, then `/networks/solana/tokens/{mint}/pools` per token for birthdays and vital signs (`harvest.py`).
- **Live firehose** — `/networks/solana/new_pools` in the browser.
- **Vital-signs checker** — `/networks/solana/tokens/{mint}/pools` plus `/networks/solana/pools/{pool}/ohlcv/day` for the all-time-high distance.
- **Optional API key** — a user-supplied CoinGecko key routes browser calls to the keyed onchain API (`api.coingecko.com/api/v3/onchain`, `x-cg-demo-api-key` header) for higher limits. Keyless, the app uses the free public GeckoTerminal API with retry/backoff and a 60-second cache.

## How Solana is used

Every subject of the study is a Solana token: launches are Solana launchpad pools, birthdays are Solana pool-creation timestamps, and all liquidity/activity figures are Solana onchain pool state as indexed by CoinGecko. The vital-signs checker works on any Solana mint address.

## Methodology, bias, and limitations — stated plainly

- **The sample is survivorship-filtered too.** The cohort was assembled from launchpad pool listings CoinGecko currently indexes. Tokens that vanished so completely that no listing surfaces them are not in the sample at all, so **every survival figure is an upper bound** — the true curve is worse. The app says this on the page, next to the numbers.
- **Snapshot, not a live rebuild.** Cohort stats come from a dated snapshot (the date is in the page header) because a full rebuild takes ~500 API calls, far beyond the free tier. `harvest.py` + `build_snapshot.py` in this repo re-run the whole study end-to-end, so anyone can reproduce or update the numbers.
- **Age mix differs per launchpad**, and small launchpad samples swing wildly; the by-launchpad table carries that warning in the UI.
- **"Peak-ish FDV"** in the corpses table is the FDV at the deepest pool at snapshot time — a ghost valuation, not recoverable money. Liquidity is the honest number, and the UI says so.
- GeckoTerminal's free tier paginates listings to 10 pages and rate-limits per IP; the harvest respects both (2.1s spacing, backoff).

## Run it

It's one static file. Open `index.html` in a browser, or serve the folder:

```bash
python3 -m http.server 8000
# http://localhost:8000
```

Rebuild the cohort snapshot:

```bash
python3 harvest.py            # ~25 min, writes data/cohort-full.json
python3 build_snapshot.py     # injects the compact snapshot into index.html
```

## Tech

Vanilla HTML/CSS/JS, canvas charts drawn by hand, no frameworks, no build step, no tracking, no wallet. Built during the hackathon (from 1 Dec) for the CoinGecko Long Tail — Analytics, Data & Media track.

*DecayCurve is a data study, not financial advice, and not an endorsement of anything in the corpses table.*
