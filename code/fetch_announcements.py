"""Binance announcement feed, catalog 48 (New Cryptocurrency Listing): list + body text of every article.
Writes <out>/announcements.json (atomic). Resumable: bodies already fetched are kept.
Run: python3 fetch_announcements.py <out_dir>
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
PATH = os.path.join(OUT, "announcements.json")
LIST = "https://www.binance.com/bapi/apex/v1/public/apex/cms/article/list/query?type=1&catalogId=48&pageNo={}&pageSize=50"
DETAIL = "https://www.binance.com/bapi/composite/v1/public/cms/article/detail/query?articleCode={}"
UA = {"User-Agent": "Mozilla/5.0 (research; announcement timing study)"}
ERR = {"list": 0, "detail": 0, "parse": 0}


def get(url, tries=5):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if k == tries - 1:
                raise
            time.sleep(60 if e.code == 429 else 3 + 3 * k)  # Binance throttles the CMS detail endpoint
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, ConnectionError):
            if k == tries - 1:
                raise
            time.sleep(2 + 3 * k)


def save(obj):
    with open(PATH + ".part", "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False)
    os.replace(PATH + ".part", PATH)


def flatten(node, out):
    if isinstance(node, dict):
        if node.get("node") == "text":
            out.append(node.get("text", ""))
        for c in node.get("child", []) or []:
            flatten(c, out)
        if node.get("tag") in ("p", "li", "tr", "h1", "h2", "h3", "br"):
            out.append("\n")
    elif isinstance(node, list):
        for c in node:
            flatten(c, out)


db = json.load(open(PATH, encoding="utf-8")) if os.path.exists(PATH) else {"articles": {}}
arts = db["articles"]
page, total = 1, None
while True:
    try:
        d = get(LIST.format(page))
        cat = d["data"]["catalogs"][0]
    except Exception as e:  # counted, then stop paging
        ERR["list"] += 1
        print("list page", page, "error", repr(e), flush=True)
        break
    total = cat.get("total", total)
    items = cat.get("articles") or []
    if not items:
        break
    for a in items:
        arts.setdefault(a["code"], {}).update(code=a["code"], title=a["title"], releaseDate=a["releaseDate"])
    print(f"list page {page}: {len(items)} items, {len(arts)}/{total}", flush=True)
    page += 1
    time.sleep(0.4)

SINCE_MS = int(os.environ.get("BODIES_SINCE_MS", "1669852800000"))  # 2022-12-01: Gate hourly data start in 2023
todo = [c for c, a in arts.items() if "text" not in a and a.get("releaseDate", 0) >= SINCE_MS]
print(f"{len(arts)} articles listed (feed total {total}); {len(todo)} bodies to fetch", flush=True)
for i, c in enumerate(todo):
    try:
        d = get(DETAIL.format(c))["data"]
        body = d.get("body") if d else None
        if body is None:
            raise ValueError("no body")
        parts = []
        try:
            flatten(json.loads(body), parts)
            arts[c]["text"] = "".join(parts)
        except json.JSONDecodeError:
            ERR["parse"] += 1
            arts[c]["text"] = body
        arts[c]["publishDate"] = d.get("publishDate")
    except Exception as e:
        ERR["detail"] += 1
        print("detail", c, "error", repr(e), flush=True)
    if i % 50 == 49:
        save(db)
        print(f"bodies {i + 1}/{len(todo)}  errors {ERR}", flush=True)
    time.sleep(1.0)
db["errors"] = ERR
db["fetched_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
save(db)
print("DONE", len(arts), "articles; errors", ERR, flush=True)
