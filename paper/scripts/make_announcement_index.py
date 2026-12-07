"""Slim index of the Binance catalog-48 feed: code -> {title, releaseDate}. The paper's numbers need only titles and
release times; the full feed (data/announcements.json, with article bodies) is Binance content and is not part of the
public deposit (it can be re-downloaded with code/fetch_announcements.py). Run once after copying inputs from titan.
"""
import json
import os

IN = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "inputs", "data")
arts = json.load(open(os.path.join(IN, "announcements.json"), encoding="utf-8"))["articles"]
idx = {k: {"title": a["title"], "releaseDate": a["releaseDate"]} for k, a in sorted(arts.items())}
with open(os.path.join(IN, "announcement_index.json.part"), "w", encoding="utf-8") as fh:
    json.dump({"source": "Binance CMS catalog 48, downloaded 2026-11-17; titles and release times only", "articles": idx},
              fh, ensure_ascii=False, indent=0)
os.replace(os.path.join(IN, "announcement_index.json.part"), os.path.join(IN, "announcement_index.json"))
print(len(idx), "articles indexed")
