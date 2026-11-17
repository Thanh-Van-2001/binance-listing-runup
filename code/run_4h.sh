#!/bin/bash
# Amendment 2: rerun the hourly primary analysis with the control fix, then build and analyse the 4-hour sample.
cd /mnt/data1/thanh/listing_leakage || exit 1
rm -f data/PIPE_FAILED data/PIPE_DONE
nice -n 19 .venv/bin/python code/analyze.py data results > logs/analyze.log 2>&1 || echo "analyze 1h failed" >> data/PIPE_FAILED
nice -n 19 python3 code/fetch_gate.py data 1672531200 4h > logs/fetch_gate_4h.log 2>&1 || { echo "fetch 4h failed" >> data/PIPE_FAILED; exit 1; }
GATE_DIR=gate4h SUFFIX=_4h nice -n 19 python3 code/build_events.py data > logs/build_events_4h.log 2>&1 || { echo "build 4h failed" >> data/PIPE_FAILED; exit 1; }
BAR_H=4 GATE_DIR=gate4h EVENTS=events_4h.csv nice -n 19 .venv/bin/python code/analyze.py data results_4h > logs/analyze_4h.log 2>&1 || { echo "analyze 4h failed" >> data/PIPE_FAILED; exit 1; }
date -u > data/PIPE_DONE
