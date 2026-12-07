"""Build the event list: (coin, Binance announcement time, Binance listing time, event type) for coins that already
traded on Gate before the announcement. Listing is confirmed from Binance's own first-ever 1h kline, which also
gives the listing time; token identity is checked by comparing Gate and Binance closes 24 h after listing.
Run: python3 build_events_d1.py <data_dir>   -> <data_dir>/events.csv, events_log.json, binance_first.json (cache)
"""
import csv
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.request

DATA = sys.argv[1]
H = 3600
GDIR = os.environ.get("GATE_DIR", "gate1h")  # gate1h (primary) or gate4h (secondary sample)
SUF = os.environ.get("SUFFIX", "")
BARSEC = 14400 if GDIR == "gate4h" else 3600
UA = {"User-Agent": "Mozilla/5.0 (research)"}
LOG = {"articles": 0, "by_kind": {}, "candidates": 0, "binance_errors": 0, "confirmed": 0, "identity_fail": [],
       "identity_missing": [], "no_gate_bar": []}
SKIP_TITLE = re.compile(r"TradFi|bStock|Tokenized|Stock|Pre-Market|Alpha|Delist|Will Add .* (Earn|Convert|Margin|Collateral)|"
                        r"Options|Copy Trading|Trading Bots|Loan|Simple Earn", re.I)
STABLE = {"USDT", "USDC", "FDUSD", "TUSD", "DAI", "USDE", "USD1", "BUSD", "PYUSD", "USDP", "EUR", "EURI", "AEUR", "XUSD", "RLUSD", "USDS", "BFUSD", "RWUSD"}


def get(url, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 400:
                return None  # invalid symbol
            if k == tries - 1:
                raise
            time.sleep(3 + 5 * k)
        except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError):
            if k == tries - 1:
                raise
            time.sleep(3 + 5 * k)


def classify(title):
    if SKIP_TITLE.search(title):
        return None
    if "Futures Will Launch" in title and "Perpetual" in title:
        return "F"
    if re.search(r"Binance Will List|HODLer Airdrops|Launchpool|Megadrop|Launchpad", title):
        return "S"
    return None


def symbols(kind, title, text):
    if kind == "S":
        return set(re.findall(r"\(([0-9A-Z]{2,15})\)", title))
    found = set()
    for m in re.finditer(r"\b(1000000|1000|1M)?([0-9A-Z]{2,15}?)USDT\b", title + "\n" + text):
        found.add(m.group(2))
    return found


# ---------------------------------------------------------------- announcements
arts = json.load(open(os.path.join(DATA, "announcements.json"), encoding="utf-8"))["articles"]
LOG["articles"] = len(arts)
ann = []
for a in arts.values():
    k = classify(a["title"])
    LOG["by_kind"][str(k)] = LOG["by_kind"].get(str(k), 0) + 1
    if k:
        for s in symbols(k, a["title"], a.get("text", "")) - STABLE:
            ann.append(dict(kind=k, sym=s, release=a["releaseDate"] // 1000, code=a["code"], title=a["title"]))

# ---------------------------------------------------------------- Gate history
gate_first = {}
for fn in os.listdir(os.path.join(DATA, GDIR)):
    if fn.endswith("_USDT.csv"):
        with open(os.path.join(DATA, GDIR, fn)) as fh:
            fh.readline()
            line = fh.readline()
        if line:
            gate_first[fn[:-9]] = int(line.split(",")[0])
cand = [e for e in ann if e["sym"] in gate_first and gate_first[e["sym"]] <= e["release"] - 8 * 24 * H]
LOG["candidates"] = len(cand)

# ---------------------------------------------------------------- Binance first-ever klines (cached)
cpath = os.path.join(DATA, "binance_first.json")
cache = json.load(open(cpath)) if os.path.exists(cpath) else {}


def first_kline(market, sym):
    key = f"{market}:{sym}"
    if key not in cache:
        res = None
        names = [sym + "USDT"] if market == "spot" else [p + sym + "USDT" for p in ("", "1000", "1000000", "1M")]
        for nm in names:
            base = "https://api.binance.com/api/v3/klines" if market == "spot" else "https://fapi.binance.com/fapi/v1/klines"
            try:
                k = get(f"{base}?symbol={nm}&interval=1h&startTime=0&limit=1")
            except Exception:
                LOG["binance_errors"] += 1
                k = None
            time.sleep(0.12)
            if k:
                mult = 1e6 if nm.startswith(("1000000", "1M")) else (1e3 if nm.startswith("1000") else 1.0)
                res = [nm, k[0][0] // 1000, mult]
                break
        cache[key] = res
    return cache[key]


def close_at(market, nm, ts):
    base = "https://api.binance.com/api/v3/klines" if market == "spot" else "https://fapi.binance.com/fapi/v1/klines"
    try:
        k = get(f"{base}?symbol={nm}&interval=1h&startTime={ts * 1000}&limit=1")
    except Exception:
        LOG["binance_errors"] += 1
        return None
    time.sleep(0.12)
    return float(k[0][4]) if k and k[0][0] // 1000 == ts else None


def gate_close(sym, ts):
    with open(os.path.join(DATA, GDIR, sym + "_USDT.csv")) as fh:
        for row in csv.reader(fh):
            if row[0] == str(ts):
                return float(row[2])
    return None


events = []
for i, e in enumerate(sorted(cand, key=lambda x: x["release"])):
    sp, fu = first_kline("spot", e["sym"]), first_kline("fut", e["sym"])
    lst = sp if e["kind"] == "S" else fu
    if not lst or not (e["release"] <= lst[1] <= e["release"] + 14 * 24 * H):
        continue
    if e["kind"] == "S":
        typ = "S"
    else:
        typ = "F" if (sp is None or sp[1] > lst[1]) else "F2"
    events.append(dict(e, type=typ, listing=lst[1], bn_symbol=lst[0], bn_market="spot" if e["kind"] == "S" else "fut",
                       mult=lst[2]))
    if i % 100 == 0:
        with open(cpath + ".part", "w") as fh:
            json.dump(cache, fh)
        os.replace(cpath + ".part", cpath)
with open(cpath + ".part", "w") as fh:
    json.dump(cache, fh)
os.replace(cpath + ".part", cpath)

# one primary event per coin (first of S/F); F2 kept separately (first per coin)
events.sort(key=lambda x: x["release"])
seen_p, seen_f2, out = set(), set(), []
for e in events:
    if e["type"] in ("S", "F") and e["sym"] not in seen_p:
        seen_p.add(e["sym"]); out.append(e)
    elif e["type"] == "F2" and e["sym"] not in seen_f2:
        seen_f2.add(e["sym"]); out.append(e)
LOG["confirmed"] = len(out)

# token identity: Gate vs Binance close 24 h after listing
for e in out:
    t = (e["listing"] // BARSEC) * BARSEC + 24 * H  # a bar start on the Gate grid, 24 h after the listing bar
    # Deviation D1 (2026-12-07, after results): the Binance 1h bar must close at the same instant as the Gate bar
    # (a Gate 4h bar opened at t closes at t+4h; the Binance 1h bar opened at t+3h closes then). No change for 1h bars.
    b = close_at(e["bn_market"], e["bn_symbol"], t + BARSEC - H)
    g = gate_close(e["sym"], t)
    e["bn_px24"], e["gate_px24"] = b, g
    if b is None or g is None:
        e["identity_ok"] = 0
        (LOG["no_gate_bar"] if g is None else LOG["identity_missing"]).append(e["sym"])
        continue
    d = abs(math.log(g / (b / e["mult"])))
    e["identity_logdiff"] = round(d, 4)
    e["identity_ok"] = int(d < 0.05)
    if not e["identity_ok"]:
        LOG["identity_fail"].append([e["sym"], round(d, 3)])

cols = ["sym", "type", "release", "listing", "code", "title", "bn_symbol", "bn_market", "mult", "bn_px24", "gate_px24",
        "identity_logdiff", "identity_ok"]
with open(os.path.join(DATA, f"events{SUF}.csv.part"), "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
    w.writeheader()
    for e in out:
        w.writerow(e)
os.replace(os.path.join(DATA, f"events{SUF}.csv.part"), os.path.join(DATA, f"events{SUF}.csv"))
with open(os.path.join(DATA, f"events_log{SUF}.json"), "w") as fh:
    json.dump(LOG, fh, indent=1)
print(json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in LOG.items()}, indent=1))
print("types:", {t: sum(e["type"] == t and e.get("identity_ok") == 1 for e in out) for t in ("S", "F", "F2")})
