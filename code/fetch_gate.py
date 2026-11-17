"""Gate.io spot USDT pairs: full 1-hour candle history, paginated BACKWARD with `to` (a `from` earlier than the
pair's first bar returns HTTP 400 and silently empties the history, so it is never sent).
Writes <out>/gate1h/<PAIR>.csv (ts,quote_vol,close,high,low,open,base_vol) atomically, one file per pair,
plus <out>/gate_pairs.json and <out>/gate_fetch_log.json (counts of empty pairs and errors).
Resumable: pairs with a finished file are skipped.
Run: python3 fetch_gate.py <out_dir> [start_utc_epoch]
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

OUT = sys.argv[1]
START = int(sys.argv[2]) if len(sys.argv) > 2 else 1672531200  # 2023-01-01
IV = sys.argv[3] if len(sys.argv) > 3 else "1h"  # 1h (primary) or 4h (secondary sample); Gate keeps 10,000 bars
STEP = {"1h": 3600, "4h": 14400}[IV]
D = os.path.join(OUT, "gate" + IV)
os.makedirs(D, exist_ok=True)
API = "https://api.gateio.ws/api/v4"
UA = {"User-Agent": "Mozilla/5.0 (research)", "Accept": "application/json"}
LOG = {"pairs": 0, "done": 0, "empty": 0, "http_errors": 0, "bars": 0, "error_pairs": []}


def get(url, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429 and k < tries - 1:
                time.sleep(5 + 5 * k)
                continue
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError):
            if k == tries - 1:
                raise
            time.sleep(2 + 3 * k)


pairs = [p for p in get(f"{API}/spot/currency_pairs") if p.get("quote") == "USDT"]
with open(os.path.join(OUT, "gate_pairs.json.part"), "w") as fh:
    json.dump(pairs, fh)
os.replace(os.path.join(OUT, "gate_pairs.json.part"), os.path.join(OUT, "gate_pairs.json"))
LOG["pairs"] = len(pairs)
now = int(time.time()) // STEP * STEP
for i, p in enumerate(pairs):
    pid = p["id"]
    path = os.path.join(D, pid + ".csv")
    if os.path.exists(path):
        LOG["done"] += 1
        continue
    rows, to = {}, now
    try:
        while to > START:
            got = get(f"{API}/spot/candlesticks?currency_pair={pid}&interval={IV}&limit=1000&to={to}")
            time.sleep(0.07)
            if not got:
                break
            for r in got:
                rows[int(r[0])] = r[1:7]
            first = min(int(r[0]) for r in got)
            if len(got) < 1000 or first >= to:
                break
            to = first - STEP
    except urllib.error.HTTPError as e:
        LOG["http_errors"] += 1
        LOG["error_pairs"].append([pid, e.code])
        if not rows:
            continue
    except Exception as e:
        LOG["http_errors"] += 1
        LOG["error_pairs"].append([pid, repr(e)[:80]])
        continue
    if not rows:
        LOG["empty"] += 1
    with open(path + ".part", "w") as fh:
        fh.write("ts,quote_vol,close,high,low,open,base_vol\n")
        for t in sorted(rows):
            if t >= START:
                fh.write(f"{t}," + ",".join(rows[t]) + "\n")
    os.replace(path + ".part", path)
    LOG["done"] += 1
    LOG["bars"] += len(rows)
    if i % 50 == 0:
        print(f"{i}/{len(pairs)} {pid} bars={len(rows)} log={ {k: v for k, v in LOG.items() if k != 'error_pairs'} }", flush=True)
LOG["fetched_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
with open(os.path.join(OUT, f"gate_fetch_log_{IV}.json"), "w") as fh:
    json.dump(LOG, fh, indent=1)
print("DONE", {k: v for k, v in LOG.items() if k != "error_pairs"}, flush=True)
