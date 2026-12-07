# Price run-ups before Binance listing announcements

Code, pre-analysis plan, derived results and manuscript for a pre-registered event study. It asks
whether coins that Binance is about to list rise on Gate.io **before** the public announcement,
relative to momentum-matched coins that are not listed.

Author: Thanh Van Nguyen, Tsinghua Shenzhen International Graduate School, Tsinghua University
(ORCID 0009-0002-5287-5741).

## Pre-registration
The plan in [`PLAN.md`](PLAN.md) was committed on 2026-11-17 (13:30 UTC), before any event data were
built. Amendments 1 and 2 were also committed before any estimate. The git history of this repository
is the record of that timeline; [`paper/inputs/git_log.txt`](paper/inputs/git_log.txt) lists it.
Deviations found after the results were seen are logged in [`DEVIATIONS.md`](DEVIATIONS.md) and
reported in the paper.

## Contents
- `code/`: fetchers for Binance announcements (catalog 48) and Gate candles, the event builder, and the
  pre-registered analysis (`analyze.py`).
- `paper/`: manuscript (`main.tex`, `main.pdf`). `paper/scripts/make_numbers.py` generates every number
  and table from the derived result files in `paper/inputs/`. `paper/submission/main_flat.tex` is the
  single-file version.
- `paper/inputs/`: derived results and logs copied from the run (abnormal returns per event, placebo
  draws, result summaries, the news check, SHA-256 checksums of the raw files).

## Raw data
Raw exchange data are **not** included: the Gate.io terms grant personal, non-commercial use only, and
the Binance terms for API data are unclear. The fetchers download them again; `paper/inputs/raw_sha256.txt`
lists checksums of the 4,009 raw files used. Gate serves only about one year of hourly bars, so the
beginning of the hourly sample can no longer be downloaded.

## Reproduce
From the repository root (Python 3.12; `analyze.py` needs numpy, pandas and scipy):
```
# primary (hourly) sample
python code/fetch_announcements.py data
python code/fetch_gate.py data
python code/build_events.py data
python code/analyze.py data results
# secondary (4-hour) sample, from 2023-01-01
python code/fetch_gate.py data 1672531200 4h
GATE_DIR=gate4h SUFFIX=_4h python code/build_events.py data
BAR_H=4 GATE_DIR=gate4h EVENTS=events_4h.csv python code/analyze.py data results_4h
# numbers, tables and PDF of the paper (from the copies in paper/inputs/)
python paper/scripts/make_numbers.py
python paper/scripts/build.py
```
`code/run_fetch.sh`, `code/run_after_fetch.sh`, `code/run_4h.sh` and `code/run_d1.sh` are the scripts
that were actually run.

## Licence
MIT for the code and text in this repository (see `LICENSE`). Exchange data remain subject to the
exchanges' own terms.
