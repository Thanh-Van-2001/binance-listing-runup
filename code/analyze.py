"""Event study as fixed in PLAN.md (+ amendment 1). Run: python analyze.py <data_dir> <out_dir>
Writes <out_dir>/results.json, ar_events.csv, placebo.npy, and prints the tables.
"""
import json
import os
import re
import sys

import numpy as np
import pandas as pd
from scipy import stats

DATA, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
H = 3600
NCTL = 10
FRESH_AFTER = pd.Timestamp("2026-09-25", tz="UTC").timestamp()
rng = np.random.default_rng(20261117)

# ------------------------------------------------------------------ price / volume matrices
pairs = json.load(open(os.path.join(DATA, "gate_pairs.json")))
meta = {p["id"]: p for p in pairs}
files = sorted(f for f in os.listdir(os.path.join(DATA, "gate1h")) if f.endswith("_USDT.csv"))
frames = {}
for f in files:
    d = pd.read_csv(os.path.join(DATA, "gate1h", f), usecols=["ts", "close", "quote_vol"])
    if len(d):
        frames[f[:-9]] = d
syms = sorted(frames)
t_min = min(int(d.ts.iloc[0]) for d in frames.values())
t_max = max(int(d.ts.iloc[-1]) for d in frames.values())
T = (t_max - t_min) // H + 1
C = np.full((T, len(syms)), np.nan, dtype=np.float64)
V = np.zeros((T, len(syms)), dtype=np.float32)
for j, s in enumerate(syms):
    d = frames[s]
    idx = ((d.ts.values - t_min) // H).astype(int)
    C[idx, j] = d.close.values
    V[idx, j] = d.quote_vol.values
del frames
LC = pd.DataFrame(np.log(np.where(C > 0, C, np.nan))).ffill().values  # no trade -> price carried forward
HAS = V > 0
print(f"matrix {T} hours x {len(syms)} pairs, from {pd.Timestamp(t_min, unit='s')}", flush=True)

lev = re.compile(r"\d+[LS]$")
STABLE = {"USDC", "FDUSD", "TUSD", "DAI", "USDE", "USD1", "BUSD", "PYUSD", "USDP", "EUR", "EURI", "AEUR", "USDS", "RLUSD", "GUSD", "USDD", "FRAX", "LUSD", "XAUT", "PAXG"}
stockish = {s for s in syms if "stock" in json.dumps(meta.get(s + "_USDT", {})).lower()}
ctl_ok = np.array([not (lev.search(s) or s in STABLE or s in stockish) for s in syms])
col = {s: j for j, s in enumerate(syms)}

# ------------------------------------------------------------------ events
ev = pd.read_csv(os.path.join(DATA, "events.csv"))
ev = ev[ev.identity_ok == 1].copy()
ann_all = json.load(open(os.path.join(DATA, "announcements.json"), encoding="utf-8"))["articles"]
named = {}  # coin -> list of announcement times (any catalog-48 article naming it in the title)
for a in ann_all.values():
    for s in set(re.findall(r"\(([0-9A-Z]{2,15})\)", a["title"])) | set(re.findall(r"\b([0-9A-Z]{2,15}?)USDT\b", a["title"])):
        named.setdefault(s, []).append(a["releaseDate"] // 1000)
for s, ts in ev.groupby("sym").release:
    named.setdefault(s, []).extend(ts.tolist())
named_arr = {s: np.array(sorted(v)) for s, v in named.items()}
# EXC[h, j]: pair j has a Binance announcement within +-30 days of hour h (precomputed once)
EXC = np.zeros((T, len(syms)), dtype=bool)
for s, arr in named_arr.items():
    j = col.get(s)
    if j is None:
        continue
    for a in arr:
        ha = int((a - t_min) // H)
        EXC[max(0, ha - 720):max(0, min(T, ha + 721)), j] = True
CS = np.vstack([np.zeros((1, len(syms)), np.int32), np.cumsum(HAS, axis=0, dtype=np.int32)])  # CS[i] = sum HAS[:i]


def excluded_near(h):
    return EXC[h]


def coverage(h):
    """share of hours with volume in [h-192, h+24)"""
    return (CS[h + 24] - CS[h - 192]) / 216.0


def windows(h, hl=None):
    out = {"pre24": LC[h - 1] - LC[h - 25], "pre4": LC[h - 1] - LC[h - 5], "post24": LC[h + 23] - LC[h - 1]}
    if hl is not None:
        out["ann2list"] = LC[max(hl - 1, h - 1)] - LC[h - 1]
    base = V[h - 192:h - 24].mean(0) * 24
    out["vol24"] = np.log((V[h - 24:h].sum(0) + 1.0) / (base + 1.0))
    return out


def match(h, j_event, k=NCTL, extra=None, vol_match=False):
    elig = ctl_ok & (coverage(h) >= 0.9) & ~excluded_near(h) & np.isfinite(LC[h - 193]) & np.isfinite(LC[h + 23])
    elig[j_event] = False
    if extra is not None:
        elig &= extra
    mom = LC[h - 25] - LC[h - 193]
    dist = np.abs(mom - mom[j_event])
    if vol_match:
        lv = np.log1p(V[h - 192:h - 24].sum(0))
        dist = dist / np.nanstd(mom[elig]) + np.abs(lv - lv[j_event]) / np.nanstd(lv[elig])
    dist[~elig] = np.inf
    idx = np.argpartition(dist, k)[:k]
    return idx[np.isfinite(dist[idx])]


rows = []
cache_excl = {}
for _, e in ev.iterrows():
    j = col.get(e.sym)
    h = int((e.release // H) * H - t_min) // H
    hl = int((e.listing // H) * H - t_min) // H
    if j is None or h - 193 < 0 or h + 24 >= T:
        continue
    cov = coverage(h)[j]
    if cov < 0.9:
        rows.append(dict(sym=e.sym, code=e.code, type=e.type, release=e.release, dropped="coverage", cov=cov))
        continue
    ctl = match(h, j)
    w = windows(h, hl)
    r = dict(sym=e.sym, code=e.code, type=e.type, release=e.release, listing=e.listing, h=h, cov=cov,
             lag_h=(e.listing - e.release) / H, nctl=len(ctl))
    for k, v in w.items():
        r[k] = v[j]
        r["ar_" + k] = v[j] - np.nanmean(v[ctl])
        r["armed_" + k] = v[j] - np.nanmedian(v[ctl])
    for k5 in (5, 20):
        c2 = match(h, j, k=k5)
        r[f"ar{k5}_pre24"] = w["pre24"][j] - np.nanmean(w["pre24"][c2])
    c3 = match(h, j, vol_match=True)
    r["arvm_pre24"] = w["pre24"][j] - np.nanmean(w["pre24"][c3])
    rows.append(r)
A = pd.DataFrame(rows)
A.to_csv(os.path.join(OUT, "ar_events.csv"), index=False)
kept = A[A.get("dropped").isna()] if "dropped" in A else A
print(f"events: {len(ev)} identity-ok, {len(kept)} analysed, {len(A) - len(kept)} dropped for coverage", flush=True)


def clustered(x, g):
    x, g = np.asarray(x, float), np.asarray(g)
    ok = np.isfinite(x)
    x, g = x[ok], g[ok]
    n, m = len(x), x.mean()
    S = pd.Series(x - m).groupby(g).sum().values
    G = len(S)
    se = np.sqrt(G / (G - 1) * (S ** 2).sum()) / n
    t = m / se
    p = 2 * stats.t.sf(abs(t), G - 1)
    cm = pd.Series(x).groupby(g).mean().values
    pw = stats.wilcoxon(cm).pvalue if len(cm) > 5 and np.any(cm != 0) else np.nan
    return dict(n=int(n), clusters=int(G), mean=float(m), median=float(np.median(x)), se=float(se), t=float(t),
                p=float(p), p_wilcoxon=float(pw), share_pos=float((x > 0).mean()))


def summarize(D, label):
    res = {}
    for k in ["ar_pre24", "ar_pre4", "ar_ann2list", "ar_post24", "ar_vol24", "armed_pre24", "ar5_pre24", "ar20_pre24", "arvm_pre24"]:
        if k in D and D[k].notna().sum() > 2:
            res[k] = clustered(D[k], D.code)
    w = D.ar_pre24.clip(D.ar_pre24.quantile(0.01), D.ar_pre24.quantile(0.99))
    res["ar_pre24_winsor"] = clustered(w, D.code)
    print(f"\n== {label}: n={len(D)}")
    for k, v in res.items():
        print(f"  {k:16s} mean {100 * v['mean']:+7.2f}%  median {100 * v['median']:+6.2f}%  t {v['t']:+5.2f}  p {v['p']:.4f}  "
              f"wilcoxon {v['p_wilcoxon']:.4f}  pos {100 * v['share_pos']:.0f}%  (n {v['n']}, G {v['clusters']})")
    return res


R = {"primary": summarize(kept[kept.type.isin(["S", "F"])], "PRIMARY (S+F)")}
P = kept[kept.type.isin(["S", "F"])]
p2 = {"post24": R["primary"]["ar_post24"]["p"], "vol24": R["primary"]["ar_vol24"]["p"]}
order = sorted(p2, key=p2.get)
adj, run = {}, 0.0
for i, k in enumerate(order):
    run = max(run, min(1.0, (2 - i) * p2[k]))
    adj[k] = run
R["holm_H2_H3"] = adj
R["fresh"] = summarize(P[P.release > FRESH_AFTER], "FRESH (announced after 2026-09-24)") if (P.release > FRESH_AFTER).sum() > 2 else {}
for t in ("S", "F", "F2"):
    D = kept[kept.type == t]
    if len(D) > 2:
        R["type_" + t] = summarize(D, "type " + t)
P = P.assign(year=pd.to_datetime(P.release, unit="s").dt.year, wkend=pd.to_datetime(P.release, unit="s").dt.dayofweek >= 5)
for y, D in P.groupby("year"):
    if len(D) > 2:
        R[f"year_{y}"] = summarize(D, f"year {y}")
R["weekday_only"] = summarize(P[~P.wkend], "weekday announcements")

# ------------------------------------------------------------------ placebo: 1,000 random pseudo-event times per event
print("\nplacebo ...", flush=True)
hs = np.arange(200, T - 30)
pools = []
for s in P.sym:
    j = col[s]
    cov_ok = (CS[hs + 24, j] - CS[hs - 192, j]) / 216.0 >= 0.9
    pools.append((j, hs[~EXC[hs, j] & cov_ok]))
R_meta_pool = [len(p) for _, p in pools]
B = 1000
plac = np.full(B, np.nan)
for b in range(B):
    vals = []
    for j, pool in pools:
        if len(pool) == 0:
            continue
        h = int(rng.choice(pool))
        ctl = match(h, j)
        x = LC[h - 1] - LC[h - 25]
        vals.append(x[j] - np.nanmean(x[ctl]))
    plac[b] = np.nanmean(vals)
    if b % 100 == 0:
        print(f"  placebo {b}/{B}", flush=True)
np.save(os.path.join(OUT, "placebo.npy"), plac)
obs = R["primary"]["ar_pre24"]["mean"]
R["placebo"] = dict(B=B, mean=float(np.nanmean(plac)), sd=float(np.nanstd(plac)), q95=float(np.nanquantile(plac, 0.95)),
                    p_upper=float((np.sum(plac >= obs) + 1) / (B + 1)))
print("placebo:", R["placebo"])
R["meta"] = dict(hours=int(T), pairs=len(syms), start=str(pd.Timestamp(t_min, unit="s")), end=str(pd.Timestamp(t_max, unit="s")),
                 events_identity_ok=int(len(ev)), analysed=int(len(kept)), primary=int(len(P)))
json.dump(R, open(os.path.join(OUT, "results.json"), "w"), indent=1)
print("written", os.path.join(OUT, "results.json"))
