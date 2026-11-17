#!/bin/bash
# Run both fetchers on titan (tmux "=thanh_listing", nice 19). Data stay under /mnt/data1/thanh/listing_leakage/data.
cd /mnt/data1/thanh/listing_leakage || exit 1
mkdir -p data logs
nice -n 19 python3 code/fetch_announcements.py data > logs/fetch_announcements.log 2>&1
nice -n 19 python3 code/fetch_gate.py data > logs/fetch_gate.log 2>&1
date -u > data/FETCH_DONE
