# Pre-analysis plan: price run-ups before Binance listing announcements

Fixed on 2026-11-17, before the expanded event sample is built. Any analysis not listed here is reported as exploratory.

## Question
Do coins that Binance is about to list rise **before the public announcement**, measured on a venue where they already trade (Gate.io), relative to coins with the same recent momentum that are not listed?

Earlier exploratory work (Sept 2026) on 56 events with 4-hour bars found +42.6 pp over momentum-matched peers in the 8 hours before the listing time (t = 4.20), and on 16 events with exact announcement times found a median move near zero after the announcement. That exploratory sample is reported separately and is not used to test the hypotheses below.

## Events
- Source: Binance announcement feed, catalog 48 ("New Cryptocurrency Listing"), with the exact `releaseDate` (milliseconds, UTC). Coin symbols are taken from titles and, for multi-coin posts, from the article body.
- Event types: (S) first spot listing of a coin; (F) launch of a USDⓈ-M perpetual for a coin not on Binance spot at that time; (F2) perpetual launch for a coin already on Binance spot. Types S and F form the primary sample ("first Binance listing"); F2 is secondary.
- One event per coin: the first Binance announcement naming it. Announcements that bundle several coins give several events that share a clustering unit.
- Inclusion: the coin has a Gate USDT market (spot, else perpetual) with at least 8 days of hourly bars before the announcement and at least 24 hours after it.
- Period: primary sample = announcements from the first date with Gate hourly history (about 400 days before the download) to 2026-11-15. Secondary sample = 4-hour bars back to 2023-01-01.

## Measures (log returns, close to close, on Gate)
- Event time 0 = the announcement hour (the bar containing `releaseDate`, so the announcement hour itself is in the post window).
- Windows: pre-announcement [-24h, 0); late pre [-4h, 0); announcement-to-listing [0, listing time); post [0, +24h).
- Abnormal return = coin return minus the mean return of 10 control coins over the same window.
- Controls: Gate USDT markets with no Binance listing announcement within +/-30 days of the event, matched on trailing return over [-192h, -24h] (nearest 10 by absolute difference, among coins with at least the same history). The matching window ends where the test window starts.
- Abnormal volume: log(volume in window / mean volume per hour over [-192h, -24h]) minus the same for controls.

## Hypotheses and primary test
- H1 (primary): mean abnormal return over [-24h, 0) > 0.
- H2: mean abnormal return over [0, +24h) is not positive (no drift for traders who act on the announcement).
- H3: abnormal volume over [-24h, 0) > 0.
- Test: mean across events, standard errors clustered by announcement (multi-coin posts), two-sided; also Wilcoxon signed-rank on announcement-level means and a placebo distribution from 1,000 random pseudo-event times for the same coins outside +/-30 days of any announcement. Significance at 5%; H1 is the only confirmatory test; H2, H3 at 5% with Holm across the two.

## Robustness (all pre-listed)
Winsorised (1%/99%) abnormal returns; median instead of mean controls; 5 and 20 controls; spot-only and perpetual-only Gate markets; by year; excluding announcements on weekends; event types S, F, F2 separately; 4-hour secondary sample; matching additionally on trailing volume.

## Amendment 1 (2026-11-17, while the data were downloading, before any expanded-sample result was seen)
- **Overlap with the exploratory work.** The exploratory coin list was not kept, and the primary sample covers the same period, so it is not independent of the Sept 2026 exploration. It differs in anchor (announcement time, not listing time), bar size (1h, not 4h), windows and control design. A **fresh-sample check** is added: H1 on events announced after 2026-09-24 (the exploration date) only, reported next to the primary test whatever its size.
- **Token identity.** The same ticker can be a different token on Gate and Binance. An event is kept only if the Gate close and the Binance close (spot, else USDⓈ-M perpetual) 24 hours after the Binance listing time differ by less than 5% in log terms; dropped events are counted and listed.
- **Data coverage.** Missing hourly bars are treated as no trade (price carried forward). Events and candidate controls need at least 90% of hours with volume in [-192h, +24h]; leveraged tokens (3L/3S/5L/5S), stablecoins and tokenized stocks are not controls.
- **Bar timing.** Gate bars are stamped with their open time. The price at the start of the announcement hour is the close of bar t0-1h; pre-window returns end there, post-window returns start there.

## Amendment 2 (committed 2026-11-17 20:44 UTC = 2026-11-18 03:44 +07:00, before any abnormal return had been computed)
- **Sample size of the primary (hourly) sample.** Gate returns at most 10,000 bars per pair, so hourly history starts on 2025-11-07. In the year since, most Binance announcements were tokenized stocks or TradFi perpetuals; only 13 announcement-coin pairs had at least 8 days of Gate history before the announcement, and 11 events passed the listing and identity checks. The primary test is still run and reported, but it has little power; the pre-registered secondary sample (4-hour bars from 2023-01-01) is therefore built in full and reported with equal weight. Its pre-announcement window ends at the start of the 4-hour bar that contains the announcement, so it excludes the last 0-4 hours before the announcement (a conservative choice for H1).
- **Bug fix.** The first run of `analyze.py` treated every Gate pair as a tokenized stock (every pair carries a metadata field named `market_order_max_stock`), so no control was eligible and every abnormal return was missing; no estimate was produced. Tokenized stocks are now recognised by their asset name only.

## What would count against the leakage reading
H1 fails; or the placebo distribution puts the observed mean above the 5% tail less than 95% of the time; or the run-up is explained by other news (checked for the 10 largest events by reading the coin's own announcements, reported descriptively).
