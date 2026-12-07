#!/bin/bash
# Deviation D1 (post-results, 2026-12-07): rebuild the 4-hour event list with the identity check comparing Gate and
# Binance closes at the same instant, then rerun the unchanged analyze.py. Original data/ and results_4h/ are untouched:
# inputs are symlinked into d1/data, the Binance first-kline cache is copied, outputs go to d1/.
cd /mnt/data1/thanh/listing_leakage || exit 1
mkdir -p d1/data d1/logs
for f in announcements.json gate_pairs.json gate4h; do ln -sfn "$(pwd)/data/$f" "d1/data/$f"; done
cp -n data/binance_first.json d1/data/binance_first.json
rm -f d1/D1_DONE d1/D1_FAILED
date -u +%Y-%m-%dT%H:%M:%SZ > d1/D1_STARTED
GATE_DIR=gate4h SUFFIX=_4h nice -n 19 python3 code/build_events_d1.py d1/data > d1/logs/build_events_4h_d1.log 2>&1 || { echo "build failed" > d1/D1_FAILED; exit 1; }
BAR_H=4 GATE_DIR=gate4h EVENTS=events_4h.csv nice -n 19 .venv/bin/python code/analyze.py d1/data d1/results_4h > d1/logs/analyze_4h_d1.log 2>&1 || { echo "analyze failed" > d1/D1_FAILED; exit 1; }
date -u +%Y-%m-%dT%H:%M:%SZ > d1/D1_DONE
