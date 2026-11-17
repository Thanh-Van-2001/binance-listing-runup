#!/bin/bash
# After run_fetch.sh: fill missing announcement bodies (slow pacing), build events, run the pre-registered analysis.
cd /mnt/data1/thanh/listing_leakage || exit 1
while [ ! -f data/FETCH_DONE ]; do sleep 60; done
nice -n 19 python3 code/fetch_announcements.py data > logs/fetch_announcements_fill.log 2>&1
nice -n 19 python3 code/build_events.py data > logs/build_events.log 2>&1 || { echo "build_events failed" > data/PIPE_FAILED; exit 1; }
nice -n 19 .venv/bin/python code/analyze.py data results > logs/analyze.log 2>&1 || { echo "analyze failed" > data/PIPE_FAILED; exit 1; }
date -u > data/PIPE_DONE
