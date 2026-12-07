"""Why is the fresh-sample block (Amendment 1) empty?  Re-trace the event funnel of code/build_events.py for
announcements released after the exploration date, using the frozen inputs copied from titan.
Run: python diag_fresh.py <inputs_dir>  -> <inputs_dir>/diag_fresh.json (+ printed summary)
No network access; reuses the classification and symbol rules of build_events.py verbatim.
"""
import csv
import json
import os
import re
import sys
from datetime import datetime, timezone

IN = sys.argv[1]
H = 3600
FRESH_AFTER = int(datetime(2026, 9, 25, tzinfo=timezone.utc).timestamp())  # as in analyze.py
SKIP_TITLE = re.compile(r"TradFi|bStock|Tokenized|Stock|Pre-Market|Alpha|Delist|Will Add .* (Earn|Convert|Margin|Collateral)|"
                        r"Options|Copy Trading|Trading Bots|Loan|Simple Earn", re.I)
STABLE = {"USDT", "USDC", "FDUSD", "TUSD", "DAI", "USDE", "USD1", "BUSD", "PYUSD", "USDP", "EUR", "EURI", "AEUR", "XUSD", "RLUSD", "USDS", "BFUSD", "RWUSD"}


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


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M")


arts = json.load(open(os.path.join(IN, "data", "announcements.json"), encoding="utf-8"))["articles"]
spans = json.load(open(os.path.join(IN, "gate_spans.json"), encoding="utf-8"))
first = json.load(open(os.path.join(IN, "data", "binance_first.json"), encoding="utf-8"))
last_art = max(a["releaseDate"] // 1000 for a in arts.values())
fresh = sorted((a for a in arts.values() if a["releaseDate"] // 1000 >= FRESH_AFTER), key=lambda a: a["releaseDate"])
out = {"fresh_after_utc": iso(FRESH_AFTER), "latest_article_utc": iso(last_art), "articles_fresh": len(fresh),
       "skipped_by_title_filter": 0, "other_titles": 0, "kind_S": 0, "kind_F": 0, "missing_body_F": 0,
       "coin_mentions": [], "funnel": {}}
skip_words = {}
for a in fresh:
    t = a["title"]
    k = classify(t)
    if k is None:
        if SKIP_TITLE.search(t):
            out["skipped_by_title_filter"] += 1
            w = SKIP_TITLE.search(t).group(0).lower()
            skip_words[w] = skip_words.get(w, 0) + 1
        else:
            out["other_titles"] += 1
        continue
    out["kind_" + k] += 1
    if k == "F" and "text" not in a:
        out["missing_body_F"] += 1
    rel = a["releaseDate"] // 1000
    for s in sorted(symbols(k, t, a.get("text", "")) - STABLE):
        g1 = spans["gate1h"].get(s)
        g4 = spans["gate4h"].get(s)
        rec = dict(sym=s, kind=k, release=iso(rel), title=t[:110])
        if g1 is None:
            rec["stage"] = "not on Gate spot (USDT)"
        else:
            rec["gate_first_1h"] = iso(g1[0])
            if g1[0] > rel - 8 * 24 * H:
                rec["stage"] = "on Gate < 8 days before announcement"
                rec["gate_days_before"] = round((rel - g1[0]) / 86400, 1)
            else:
                key = ("spot:" if k == "S" else "fut:") + s
                lst = first.get(key)
                if lst is None:
                    rec["stage"] = "no Binance listing found"
                elif not (rel <= lst[1] <= rel + 14 * 24 * H):
                    rec["stage"] = "Binance first bar not within 14 days after announcement"
                    rec["binance_first"] = iso(lst[1])
                else:
                    rec["stage"] = "candidate"
        out["coin_mentions"].append(rec)
        out["funnel"][rec["stage"]] = out["funnel"].get(rec["stage"], 0) + 1
out["skip_words"] = skip_words

# same funnel for the full hourly period, for the 'why is the primary sample small' paragraph
start_1h = min(v[0] for v in spans["gate1h"].values() if v)
end_1h = max(v[1] for v in spans["gate1h"].values() if v)
yr = {"gate1h_start_utc": iso(start_1h), "gate1h_end_utc": iso(end_1h), "articles": 0, "skipped_by_title_filter": 0,
      "other_titles": 0, "S": 0, "F": 0, "funnel": {}}
for a in arts.values():
    rel = a["releaseDate"] // 1000
    if rel < start_1h + 8 * 24 * H or rel > end_1h:
        continue
    yr["articles"] += 1
    k = classify(a["title"])
    if k is None:
        yr["skipped_by_title_filter" if SKIP_TITLE.search(a["title"]) else "other_titles"] += 1
        continue
    yr[k] += 1
    for s in symbols(k, a["title"], a.get("text", "")) - STABLE:
        g1 = spans["gate1h"].get(s)
        st = "not on Gate" if g1 is None else ("on Gate < 8 days before" if g1[0] > rel - 8 * 24 * H else "candidate")
        yr["funnel"][st] = yr["funnel"].get(st, 0) + 1
out["hourly_period"] = yr
json.dump(out, open(os.path.join(IN, "diag_fresh.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in out.items() if k != "coin_mentions"}, indent=1, ensure_ascii=False))
for r in out["coin_mentions"]:
    print(r)
