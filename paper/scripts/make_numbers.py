r"""Every number in the paper comes from here. Reads the frozen result files copied from titan (paper/inputs/) and
writes paper/generated/values.tex (\V{key} look-ups), the tables tab_*.tex and the figures fig_*.pdf.
Nothing is typed by hand in main.tex.

Inputs (all copied unchanged from titan:/mnt/data1/thanh/listing_leakage):
  inputs/results/       primary hourly sample      (analyze.py, 2026-11-17 20:44 UTC)
  inputs/results_4h/    secondary 4-hour sample    (analyze.py, 2026-11-17 22:45 UTC)
  inputs/d1/d1/         deviation D1 rerun of the 4-hour sample (2026-12-07, after results; see DEVIATIONS.md)
  inputs/data/          events*.csv, events_log*.json, gate_fetch_log*.json, announcement_index.json (titles and
                        release times of the Binance feed; scripts/make_announcement_index.py)
  inputs/news_check.csv the pre-registered descriptive news check of the ten largest run-ups (sources in the file)
  inputs/gate_spans.json, inputs/diag_fresh.json   (scripts/remote_gate_spans.py, scripts/diag_fresh.py)
Run: python scripts/make_numbers.py   (from paper/)
"""
import json
import os
import re
from datetime import datetime, timezone

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PAPER = os.path.dirname(HERE)
IN = os.path.join(PAPER, "inputs")
OUT = os.path.join(PAPER, "generated")
os.makedirs(OUT, exist_ok=True)

V = {}  # key -> LaTeX string


def put(key, val):
    assert re.fullmatch(r"[A-Za-z0-9_.]+", key), key
    V[key] = val


def pct(x, d=1, sign=True):
    if x is None or not np.isfinite(x):
        return "n/a"
    s = f"{100 * x:+.{d}f}" if sign else f"{100 * x:.{d}f}"
    s = s.replace("-", "-")
    return r"\ensuremath{" + s + r"\%}"


def lp(x, d=2):
    """abnormal volume is a difference of log ratios: report in log points, not percent"""
    if x is None or not np.isfinite(x):
        return "n/a"
    return r"\ensuremath{" + f"{x:+.{d}f}" + "}"


def pval(p):
    if p is None or not np.isfinite(p):
        return "n/a"
    if p < 0.001:
        return r"\ensuremath{<0.001}"
    return r"\ensuremath{" + f"{p:.3f}" + "}"


def tval(t):
    return r"\ensuremath{" + f"{t:+.2f}" + "}"


def integer(n):
    return f"{int(n):,}".replace(",", "{,}")


def utc(ts, fmt="%Y-%m-%d %H:%M"):
    return datetime.fromtimestamp(int(ts), timezone.utc).strftime(fmt)


def load(p):
    return json.load(open(os.path.join(IN, p), encoding="utf-8"))


R = {"prim": load("results/results.json"), "sec": load("results_4h/results.json"), "dev": load("d1/d1/results_4h/results.json")}
AR = {"prim": pd.read_csv(os.path.join(IN, "results/ar_events.csv")),
      "sec": pd.read_csv(os.path.join(IN, "results_4h/ar_events.csv")),
      "dev": pd.read_csv(os.path.join(IN, "d1/d1/results_4h/ar_events.csv"))}
for k in AR:
    A = AR[k]
    AR[k] = A[A["dropped"].isna()].copy() if "dropped" in A else A
LOGS = {"prim": load("data/events_log.json"), "sec": load("data/events_log_4h.json"), "dev": load("d1/d1/data/events_log_4h.json")}
EV = {"prim": pd.read_csv(os.path.join(IN, "data/events.csv")), "sec": pd.read_csv(os.path.join(IN, "data/events_4h.csv")),
      "dev": pd.read_csv(os.path.join(IN, "d1/d1/data/events_4h.csv"))}
PLAC = {"prim": np.load(os.path.join(IN, "results/placebo.npy")), "sec": np.load(os.path.join(IN, "results_4h/placebo.npy")),
        "dev": np.load(os.path.join(IN, "d1/d1/results_4h/placebo.npy"))}

# ------------------------------------------------------------------ result blocks -> \V{prim.primary.ar_pre24.mean} etc.
for s, res in R.items():
    for block, d in res.items():
        if block in ("holm_H2_H3", "placebo", "meta", "fresh"):
            continue
        for key, st in d.items():
            base = f"{s}.{block}.{key}"
            put(base + ".n", integer(st["n"]))
            put(base + ".G", integer(st["clusters"]))
            f = lp if "vol" in key else pct
            put(base + ".mean", f(st["mean"]))
            put(base + ".median", f(st["median"]))
            put(base + ".se", f(st["se"]) if "vol" in key else pct(st["se"], sign=False))
            put(base + ".t", tval(st["t"]))
            put(base + ".p", pval(st["p"]))
            put(base + ".pw", pval(st["p_wilcoxon"]))
            put(base + ".pos", pct(st["share_pos"], d=0, sign=False))
    for k, v in res["holm_H2_H3"].items():
        put(f"{s}.holm.{k}", pval(v))
    pl = res["placebo"]
    put(f"{s}.placebo.B", integer(pl["B"]))
    put(f"{s}.placebo.mean", pct(pl["mean"], d=2))
    put(f"{s}.placebo.sd", pct(pl["sd"], d=2, sign=False))
    put(f"{s}.placebo.q95", pct(pl["q95"], d=2))
    put(f"{s}.placebo.p", pval(pl["p_upper"]))
    m = res["meta"]
    put(f"{s}.meta.bars", integer(m["bars"]))
    put(f"{s}.meta.pairs", integer(m["pairs"]))
    put(f"{s}.meta.stocks", integer(m["tokenized_stocks_excluded"]))
    put(f"{s}.meta.start", m["start"][:16])
    put(f"{s}.meta.end", m["end"][:16])
    put(f"{s}.meta.identityok", integer(m["events_identity_ok"]))
    put(f"{s}.meta.analysed", integer(m["analysed"]))
    put(f"{s}.meta.primary", integer(m["primary"]))
    put(f"{s}.fresh.n", integer(len(res["fresh"])))  # 0 = empty block
    lg = LOGS[s]
    put(f"{s}.log.articles", integer(lg["articles"]))
    for kk in ("None", "F", "S"):
        put(f"{s}.log.kind{kk}", integer(lg["by_kind"][kk]))
    put(f"{s}.log.candidates", integer(lg["candidates"]))
    put(f"{s}.log.confirmed", integer(lg["confirmed"]))
    put(f"{s}.log.idfail", integer(len(lg["identity_fail"]) if isinstance(lg["identity_fail"], list) else lg["identity_fail"]))
    put(f"{s}.log.binerr", integer(lg["binance_errors"]))
    E = EV[s]
    put(f"{s}.ev.rows", integer(len(E)))
    for t in ("S", "F", "F2"):
        put(f"{s}.ev.ok{t}", integer(((E.type == t) & (E.identity_ok == 1)).sum()))
    A = AR[s]
    put(f"{s}.ar.analysed", integer(len(A)))
    for t in ("S", "F", "F2"):
        D = A[A.type == t]
        put(f"{s}.lag.{t}", r"\ensuremath{" + f"{D.lag_h.median():.1f}" + "}" if len(D) else "n/a")
        put(f"{s}.n.{t}", integer(len(D)))
    P = A[A.type.isin(["S", "F"])]
    put(f"{s}.lag.SF", r"\ensuremath{" + f"{P.lag_h.median():.1f}" + "}")
    put(f"{s}.first", utc(P.release.min(), "%Y-%m-%d"))
    put(f"{s}.last", utc(P.release.max(), "%Y-%m-%d"))
    put(f"{s}.minctl", integer(A.nctl.min()))
    put(f"{s}.ar.dropcov", integer(len(EV[s][EV[s].identity_ok == 1]) - len(A)))

# identity-check details for D1
fails = LOGS["sec"]["identity_fail"]
gaps = np.array([g for _, g in fails])
put("sec.idfail.small", integer(int(((gaps >= 0.05) & (gaps < 0.25)).sum())))
put("sec.idfail.max_small", r"\ensuremath{" + f"{gaps[gaps < 1].max():.2f}" + "}")
put("sec.idfail.big", integer(int((gaps > 1).sum())))
e1, e4 = EV["prim"].set_index("sym"), EV["sec"].set_index("sym")
for sym in ("ZKP", "AIA", "ZEST"):
    put(f"idgap.{sym}.h1", r"\ensuremath{" + f"{e1.loc[sym, 'identity_logdiff']:.4f}" + "}")
    put(f"idgap.{sym}.h4", r"\ensuremath{" + f"{e4.loc[sym, 'identity_logdiff']:.4f}" + "}")
put("dev.idfail.list", ", ".join(f"{s_} ({g:.2f})" for s_, g in LOGS["dev"]["identity_fail"]))
put("prim.idfail.list", ", ".join(f"{s_} ({g:.2f})" for s_, g in LOGS["prim"]["identity_fail"]))

# ------------------------------------------------------------------ Gate history depth and fetch errors
spans = load("gate_spans.json")
g1 = [v for v in spans["gate1h"].values() if v]
g4 = [v for v in spans["gate4h"].values() if v]
put("gate.files", integer(len(spans["gate1h"])))
put("gate.nonempty", integer(len(g1)))
nmax = max(v[2] for v in g1)
put("gate.h1.maxbars", integer(nmax))
put("gate.h1.atmax", integer(sum(v[2] == nmax for v in g1)))
put("gate.h1.first", utc(min(v[0] for v in g1)))
put("gate.h1.last", utc(max(v[1] for v in g1)))
put("gate.h4.first", utc(min(v[0] for v in g4)))
put("gate.h4.last", utc(max(v[1] for v in g4)))
fl = load("data/gate_fetch_log.json")
put("gate.pairs", integer(fl["pairs"]))
put("gate.err400", integer(sum(str(e[1]) == "400" for e in fl["error_pairs"])))
put("gate.errunicode", integer(sum("Unicode" in str(e[1]) for e in fl["error_pairs"])))
put("gate.fetched", fl["fetched_utc"].replace("T", " ")[:16])

# ------------------------------------------------------------------ fresh-sample diagnosis and hourly-period funnel
df = load("diag_fresh.json")
put("fresh.after", df["fresh_after_utc"][:10])
put("fresh.lastart", df["latest_article_utc"][:10])
put("fresh.articles", integer(df["articles_fresh"]))
put("fresh.skipped", integer(df["skipped_by_title_filter"]))
put("fresh.S", integer(df["kind_S"]))
put("fresh.F", integer(df["kind_F"]))
cm = {r["sym"]: r for r in df["coin_mentions"]}
put("fresh.CT.days", r"\ensuremath{" + f"{cm['CT']['gate_days_before']:.1f}" + "}")
put("fresh.CT.date", cm["CT"]["release"][:10])
put("fresh.PREDICT.date", cm["PREDICT"]["release"][:10])
hp = df["hourly_period"]
put("hp.articles", integer(hp["articles"]))
put("hp.skipped", integer(hp["skipped_by_title_filter"]))
put("hp.other", integer(hp["other_titles"]))
put("hp.S", integer(hp["S"]))
put("hp.F", integer(hp["F"]))
put("hp.notgate", integer(hp["funnel"]["not on Gate"]))
put("hp.short", integer(hp["funnel"]["on Gate < 8 days before"]))
put("hp.cand", integer(hp["funnel"]["candidate"]))
put("hp.mentions", integer(sum(hp["funnel"].values())))

# ------------------------------------------------------------------ exploratory (NOT pre-registered): same formula as analyze.py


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
    cm_ = pd.Series(x).groupby(g).mean().values
    pw = stats.wilcoxon(cm_).pvalue if len(cm_) > 5 and np.any(cm_ != 0) else np.nan
    return dict(n=int(n), clusters=int(G), mean=float(m), median=float(np.median(x)), se=float(se), t=float(t), p=float(p),
                p_wilcoxon=float(pw), share_pos=float((x > 0).mean()))


# check: the replicated formula reproduces the stored primary estimates exactly
for s in AR:
    P = AR[s][AR[s].type.isin(["S", "F"])]
    chk = clustered(P.ar_pre24, P.code)
    assert abs(chk["mean"] - R[s]["primary"]["ar_pre24"]["mean"]) < 1e-12 and abs(chk["p"] - R[s]["primary"]["ar_pre24"]["p"]) < 1e-12, s

# (a) D3: drop events whose coin is named in an earlier catalog-48 title (same naming rule as analyze.py)
arts = load("data/announcement_index.json")["articles"]  # titles + release times (scripts/make_announcement_index.py)
named = {}
for a in arts.values():
    for sym in set(re.findall(r"\(([0-9A-Z]{2,15})\)", a["title"])) | set(re.findall(r"\b([0-9A-Z]{2,15}?)USDT\b", a["title"])):
        named.setdefault(sym, []).append(a["releaseDate"] // 1000)
EXPL = {}
for s in AR:
    P = AR[s][AR[s].type.isin(["S", "F"])].copy()
    P["earlier"] = [min(named.get(sym, [rel])) < rel - 60 for sym, rel in zip(P.sym, P.release)]
    Q = P[~P.earlier]
    EXPL[f"d3.{s}"] = clustered(Q.ar_pre24, Q.code) if len(Q) > 2 else None
    put(f"d3.{s}.dropped", integer(P.earlier.sum()))
    put(f"d3.{s}.droplist", ", ".join(sorted(P[P.earlier].sym)) if s == "prim" else "")
# (a2) D4, found by the news check: spot-listing titles with a prefixed ticker (e.g. "(1MBABYDOGE)") are not stripped
# by the event builder, and its Binance spot lookup tries only SYMUSDT. A coin whose first Binance spot listing used a
# prefixed symbol therefore lost its S event, and a perpetual launch hours later was typed F. Flag such events.
spot_pref = {}
for a in arts.values():
    t = a["title"]
    if re.search(r"Binance Will List|HODLer Airdrops|Launchpool|Megadrop|Launchpad", t) and "Futures" not in t:
        for tk in re.findall(r"\(([0-9A-Z]{2,15})\)", t):
            mp = re.fullmatch(r"(1000000|1000|1M)([A-Z][0-9A-Z]{1,14})", tk)
            if mp:
                spot_pref.setdefault(mp.group(2), []).append((a["releaseDate"] // 1000, tk))
put("d4.titles", integer(sum(len(v) for v in spot_pref.values())))
for s in AR:
    P = AR[s][AR[s].type.isin(["S", "F"])].copy()
    hit = [[(rel - r0, tk) for r0, tk in spot_pref.get(sym, []) if r0 <= rel] for sym, rel in zip(P.sym, P.release)]
    P["d4"] = [bool(h) for h in hit]
    put(f"d4.{s}.n", integer(P.d4.sum()))
    put(f"d4.{s}.list", ", ".join(f"{sym} ({h[0][1]}, {h[0][0] / 3600:.1f}\\,h earlier, AR {pct(ar)})"
                                  for sym, h, ar in zip(P.sym, hit, P.ar_pre24) if h) or "none")
    Q = P[~P.d4]
    if P.d4.any():
        EXPL[f"d4.{s}"] = clustered(Q.ar_pre24, Q.code)
        QF = Q[Q.type == "F"]
        EXPL[f"d4F.{s}"] = clustered(QF.ar_pre24, QF.code)
# the September 2026 exploration, as described in PLAN.md (the only numbers not from result files; quoted from the plan)
plan = open(os.path.join(PAPER, "..", "PLAN.md"), encoding="utf-8").read()
m = re.search(r"on (\d+) events with 4-hour bars found \+([\d.]+) pp .*?\(t = ([\d.]+)\)", plan)
put("explo.n", m.group(1))
put("explo.pp", r"\ensuremath{+" + m.group(2) + "}")
put("explo.t", r"\ensuremath{" + m.group(3) + "}")
put("prim.firstelig", utc(datetime(2025, 11, 7, 18, tzinfo=timezone.utc).timestamp() + 8 * 86400, "%Y-%m-%d"))
assert V["gate.h1.first"].startswith("2025-11-07 18:00")  # the date used for the early/late split below
# (b) same events at both bar sizes: hourly primary events that are also in the D1 4-hour sample
mm = AR["prim"].merge(AR["dev"], on=["sym", "release"], suffixes=("_1h", "_4h"))
put("ov.n", integer(len(mm)))
put("ov.mean1h", pct(mm.ar_pre24_1h.mean()))
put("ov.mean4h", pct(mm.ar_pre24_4h.mean()))
put("ov.corr", r"\ensuremath{" + f"{np.corrcoef(mm.ar_pre24_1h, mm.ar_pre24_4h)[0, 1]:.2f}" + "}")
put("ov.signagree", integer(int((np.sign(mm.ar_pre24_1h) == np.sign(mm.ar_pre24_4h)).sum())))
# (c) 4-hour sample restricted to the period the hourly sample covers (first eligible announcement date onward)
t0 = datetime(2025, 11, 7, 18, tzinfo=timezone.utc).timestamp() + 8 * 86400
for s in ("sec", "dev"):
    P = AR[s][AR[s].type.isin(["S", "F"])]
    Q = P[P.release >= t0]
    EXPL[f"late.{s}"] = clustered(Q.ar_pre24, Q.code) if len(Q) > 2 else None
    P2 = P[P.release < t0]
    EXPL[f"early.{s}"] = clustered(P2.ar_pre24, P2.code)
for k, st in EXPL.items():
    if st is None:
        put(k + ".n", "0")
        continue
    put(k + ".n", integer(st["n"]))
    put(k + ".G", integer(st["clusters"]))
    put(k + ".mean", pct(st["mean"]))
    put(k + ".median", pct(st["median"]))
    put(k + ".t", tval(st["t"]))
    put(k + ".p", pval(st["p"]))
    put(k + ".pw", pval(st["p_wilcoxon"]))

# (d) power of the primary test: minimum detectable mean AR at 5% (two-sided) and 80% power, given the realised SE
for s in ("prim", "sec", "dev"):
    st = R[s]["primary"]["ar_pre24"]
    df_ = st["clusters"] - 1
    mde = (stats.t.ppf(0.975, df_) + stats.t.ppf(0.80, df_)) * st["se"]
    put(f"{s}.mde", pct(mde, sign=False))

# (e) placebo reproducibility: an earlier run of the same D1 code (event rows in a different order)
prev = json.load(open(os.path.join(IN, "d1/d1_prev_overlapping/results_4h/results.json"), encoding="utf-8"))
same = all(abs(prev["primary"][k]["mean"] - R["dev"]["primary"][k]["mean"]) < 1e-12 for k in R["dev"]["primary"])
assert same
put("dev.rerun.placebo.mean", pct(prev["placebo"]["mean"], d=2))
put("dev.rerun.placebo.p", pval(prev["placebo"]["p_upper"]))

# ------------------------------------------------------------------ timeline (git log of the local repository, file times on titan)
TL = {}
for line in open(os.path.join(IN, "git_log.txt"), encoding="utf-8"):
    h, iso, subj = line.rstrip("\n").split("|", 2)
    TL[h] = (datetime.fromisoformat(iso).astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M"), subj)
for h, key in (("eb152cf", "plan"), ("2664fa6", "amend1"), ("d6d7cbb", "fetchers"), ("02162bc", "code"), ("7d244e6", "amend2")):
    put(f"tl.{key}", TL[h][0])
    put(f"tl.{key}.hash", h)
ST = {}
for line in open(os.path.join(IN, "titan_stat.txt"), encoding="utf-8"):
    if "|" in line:
        t, n = line.strip().split("|")
        ST[n] = t[:16]
for n, key in (("data/FETCH_DONE", "fetchdone"), ("data/announcements.json", "anndone"), ("data/events.csv", "events1h"),
               ("data/events_4h.csv", "events4h"), ("results/results.json", "res1h"), ("results_4h/results.json", "res4h"),
               ("d1/D1_STARTED", "d1start"), ("d1/results_4h/results.json", "d1done")):
    put(f"tl.{key}", ST[n])
put("tl.d1logged", "2026-12-07 12:56")  # DEVIATIONS.md, written before the D1 run was started (see tl.d1start)

# ------------------------------------------------------------------ tables


def cell(st, what, vol=False):
    if st is None:
        return "--"
    if what == "mean":
        return lp(st["mean"]) if vol else pct(st["mean"])
    if what == "median":
        return lp(st["median"]) if vol else pct(st["median"])
    if what == "t":
        return tval(st["t"])
    if what == "p":
        return pval(st["p"])
    if what == "pw":
        return pval(st["p_wilcoxon"])
    if what == "nG":
        return f"{st['n']}/{st['clusters']}"
    raise KeyError(what)


def write(name, body):
    with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(body)


# Table 1: sample construction
rows = [
    ("Catalog-48 articles in the feed", "log.articles"),
    ("\\quad classified as spot listing (S)", "log.kindS"),
    ("\\quad classified as perpetual launch (F)", "log.kindF"),
    ("Coin--announcement pairs with $\\ge 8$ days of Gate history", "log.candidates"),
    ("\\quad with Binance listing confirmed within 14 days", "log.confirmed"),
    ("\\quad failing the token-identity check", "log.idfail"),
    ("Events passing identity: type S", "ev.okS"),
    ("Events passing identity: type F", "ev.okF"),
    ("Events passing identity: type F2", "ev.okF2"),
    ("Analysed after the 90\\% coverage rule (all types)", "ar.analysed"),
    ("Primary set S+F analysed ($n$)", "meta.primary"),
]
body = ["\\begin{tabular}{@{}p{5.6cm}rrr@{}}", "\\toprule",
        " & Hourly & 4-hour & 4-hour, D1 \\\\",
        " & (primary) & (secondary) & (post-results) \\\\", "\\midrule"]
for lab, key in rows:
    body.append(f"{lab} & {V['prim.' + key]} & {V['sec.' + key]} & {V['dev.' + key]} \\\\")
body.append("Announcement clusters in S+F ($G$) & " + " & ".join(V[f"{s}.primary.ar_pre24.G"] for s in ("prim", "sec", "dev")) + " \\\\")
body.append("First S+F announcement & " + " & ".join(V[s + '.first'] for s in ("prim", "sec", "dev")) + " \\\\")
body.append("Last S+F announcement & " + " & ".join(V[s + '.last'] for s in ("prim", "sec", "dev")) + " \\\\")
body += ["\\bottomrule", "\\end{tabular}"]
write("tab_sample.tex", "\n".join(body) + "\n")

# Table 2: pre-registered tests
WIN = [("ar_pre24", "H1: AR $[-24\\mathrm{h},0)$"), ("ar_post24", "H2: AR $[0,+24\\mathrm{h})$"),
       ("ar_vol24", "H3: abn.\\ volume $[-24\\mathrm{h},0)$"), ("ar_pre4", "AR, last bar before announcement"),
       ("ar_ann2list", "AR, announcement to listing")]
body = ["\\begin{tabular}{@{}p{4.6cm}rrrrrr@{}}", "\\toprule",
        "Measure & Mean & Median & $t$ & $p$ & $p_{\\mathrm{W}}$ & $p_{\\mathrm{Holm}}$ \\\\"]
for s, lab in (("prim", "Hourly sample (primary)"), ("sec", "4-hour sample (secondary)"), ("dev", "4-hour sample, D1 (after results)")):
    st0 = R[s]["primary"]["ar_pre24"]
    body += ["\\midrule", f"\\multicolumn{{7}}{{@{{}}l}}{{\\textit{{{lab}}}, $n={st0['n']}$ events, $G={st0['clusters']}$ announcements}} \\\\"]
    for k, wl in WIN:
        st = R[s]["primary"][k]
        holm = "--"
        if k == "ar_post24":
            holm = V[f"{s}.holm.post24"]
        if k == "ar_vol24":
            holm = V[f"{s}.holm.vol24"]
        vol = "vol" in k
        body.append(f"\\quad {wl} & {cell(st, 'mean', vol)} & {cell(st, 'median', vol)} & {cell(st, 't')} & {cell(st, 'p')} & {cell(st, 'pw')} & {holm} \\\\")
    body.append(f"\\quad Placebo $p$ for H1 & \\multicolumn{{6}}{{l}}{{{V[s + '.placebo.p']} (draws: mean {V[s + '.placebo.mean']}, 95th pct.\\ {V[s + '.placebo.q95']})}} \\\\")
body += ["\\bottomrule", "\\end{tabular}"]
write("tab_tests.tex", "\n".join(body) + "\n")

# Table 3: pre-listed robustness for H1
ROB = [("ar_pre24", "Baseline (10 controls)"), ("ar_pre24_winsor", "Winsorised 1\\%/99\\%"),
       ("armed_pre24", "Median of controls"), ("ar5_pre24", "5 controls"), ("ar20_pre24", "20 controls"),
       ("arvm_pre24", "Momentum + volume match")]
body = ["\\begin{tabular}{@{}lrrrrrrrrr@{}}", "\\toprule",
        " & \\multicolumn{3}{c}{Hourly (primary)} & \\multicolumn{3}{c}{4-hour (secondary)} & \\multicolumn{3}{c}{4-hour, D1} \\\\",
        "\\cmidrule(lr){2-4}\\cmidrule(lr){5-7}\\cmidrule(lr){8-10}",
        "Specification & Mean & $p$ & $n/G$ & Mean & $p$ & $n/G$ & Mean & $p$ & $n/G$ \\\\", "\\midrule"]


def rob_row(lab, getter):
    cells = []
    for s in ("prim", "sec", "dev"):
        st = getter(s)
        cells += [cell(st, "mean"), cell(st, "p"), cell(st, "nG")]
    return f"{lab} & " + " & ".join(cells) + " \\\\"


for k, lab in ROB:
    body.append(rob_row(lab, lambda s, k=k: R[s]["primary"].get(k)))
body.append("\\midrule")
body.append(rob_row("Weekdays only", lambda s: R[s]["weekday_only"].get("ar_pre24")))
for t in ("S", "F", "F2"):
    body.append(rob_row(f"Type {t} only" + (" (not S+F)" if t == "F2" else ""),
                        lambda s, t=t: R[s].get("type_" + t, {}).get("ar_pre24")))
for y in (2023, 2024, 2025, 2026):
    body.append(rob_row(f"Announced in {y}", lambda s, y=y: R[s].get(f"year_{y}", {}).get("ar_pre24")))
body += ["\\bottomrule", "\\end{tabular}"]
write("tab_robust.tex", "\n".join(body) + "\n")

# Table 4: event types in the 4-hour sample (as run and D1)
body = ["\\begin{tabular}{@{}p{4.2cm}rrrrrr@{}}", "\\toprule",
        " & \\multicolumn{3}{c}{4-hour (secondary)} & \\multicolumn{3}{c}{4-hour, D1} \\\\",
        "\\cmidrule(lr){2-4}\\cmidrule(lr){5-7}",
        "Measure & Mean & Median & $p$ & Mean & Median & $p$ \\\\"]
for t, tl in (("S", "S: first spot listing"), ("F", "F: perpetual, coin not on Binance spot"), ("F2", "F2: perpetual, coin already on Binance spot")):
    a0, b0 = R["sec"]["type_" + t]["ar_pre24"], R["dev"]["type_" + t]["ar_pre24"]
    body += ["\\midrule", f"\\multicolumn{{7}}{{@{{}}l}}{{\\textit{{{tl}}}; $n={a0['n']}$ / ${b0['n']}$; median lag to listing {V['sec.lag.' + t]}\\,h}} \\\\"]
    for k, wl in (("ar_pre24", "AR $[-24\\mathrm{h},0)$"), ("ar_ann2list", "AR announcement$\\to$listing"),
                  ("ar_post24", "AR $[0,+24\\mathrm{h})$"), ("ar_vol24", "Abn.\\ volume $[-24\\mathrm{h},0)$, log pts")):
        a_, b_ = R["sec"]["type_" + t][k], R["dev"]["type_" + t][k]
        vol = "vol" in k
        body.append(f"\\quad {wl} & {cell(a_, 'mean', vol)} & {cell(a_, 'median', vol)} & {cell(a_, 'p')} & {cell(b_, 'mean', vol)} & {cell(b_, 'median', vol)} & {cell(b_, 'p')} \\\\")
body += ["\\bottomrule", "\\end{tabular}"]
write("tab_types.tex", "\n".join(body) + "\n")

# Table 5: exploratory analyses (labelled)
body = ["\\begin{tabular}{@{}p{6.4cm}rrrrr@{}}", "\\toprule",
        "Exploratory subset (not pre-registered) & $n/G$ & Mean & Median & $p$ & $p_{\\mathrm{W}}$ \\\\", "\\midrule"]
body[0] = "\\begin{tabular}{@{}lrrrrr@{}}"
for k, lab in (("d3.prim", "Hourly, coins not named earlier"),
               ("d3.sec", "4-hour, coins not named earlier"),
               ("d3.dev", "4-hour D1, coins not named earlier"),
               ("d4.sec", "4-hour, without D4 events"),
               ("d4F.sec", "4-hour, type F without D4 events"),
               ("d4.dev", "4-hour D1, without D4 events"),
               ("d4F.dev", "4-hour D1, type F without D4 events"),
               ("early.sec", f"4-hour, announced before {V['prim.firstelig']}"),
               ("late.sec", f"4-hour, announced {V['prim.firstelig']} or later"),
               ("early.dev", f"4-hour D1, announced before {V['prim.firstelig']}"),
               ("late.dev", f"4-hour D1, announced {V['prim.firstelig']} or later")):
    st = EXPL[k]
    body.append(f"{lab} & {cell(st, 'nG')} & {cell(st, 'mean')} & {cell(st, 'median')} & {cell(st, 'p')} & {cell(st, 'pw')} \\\\")
body += ["\\bottomrule", "\\end{tabular}"]
write("tab_explore.tex", "\n".join(body) + "\n")

# Appendix table: the eleven hourly events
A = AR["prim"].merge(EV["prim"][["sym", "release", "title"]], on=["sym", "release"], how="left").sort_values("release")
body = ["\\begin{tabular}{@{}llrrrrrr@{}}", "\\toprule",
        "Coin & Type & Announced (UTC) & Lag (h) & $[-24\\mathrm{h},0)$ & Last hour & Ann.$\\to$list. & $[0,+24\\mathrm{h})$ \\\\", "\\midrule"]
for _, r in A.iterrows():
    body.append(f"{r.sym} & {r.type} & {utc(r.release)} & {r.lag_h:.1f} & {pct(r.ar_pre24)} & {pct(r.ar_pre4)} & {pct(r.ar_ann2list)} & {pct(r.ar_post24)} \\\\")
body += ["\\bottomrule", "\\end{tabular}"]
write("tab_hourly_events.tex", "\n".join(body) + "\n")

# Appendix table: the ten largest pre-announcement ARs in the 4-hour S+F sample (input for the plan's news check)
A = AR["sec"][AR["sec"].type.isin(["S", "F"])].merge(EV["sec"][["sym", "release", "title"]], on=["sym", "release"], how="left")
A = A.sort_values("ar_pre24", ascending=False).head(10)
put("top10.nF", integer((A.type == "F").sum()))
put("top10.n", integer(len(A)))
body = ["\\begin{tabular}{@{}llrrrr@{}}", "\\toprule",
        "Coin & Type & Announced (UTC) & $[-24\\mathrm{h},0)$ & Ann.$\\to$list. & Abn.\\ vol.\\ (log pts) \\\\", "\\midrule"]
for _, r in A.iterrows():
    body.append(f"{r.sym} & {r.type} & {utc(r.release)} & {pct(r.ar_pre24)} & {pct(r.ar_ann2list)} & {lp(r.ar_vol24)} \\\\")
body += ["\\bottomrule", "\\end{tabular}"]
write("tab_top10.tex", "\n".join(body) + "\n")

# Appendix table: the plan's descriptive news check for the same ten events (inputs/news_check.csv, with source URLs)
NC = pd.read_csv(os.path.join(IN, "news_check.csv"), keep_default_na=False)
assert list(NC.coin) == list(A.sym), (list(NC.coin), list(A.sym))  # same events, same order
assert set(NC.news_in_window) <= {"yes", "unclear", "no"}
put("news.n", integer(len(NC)))
for c in ("yes", "unclear", "no"):
    put(f"news.{c}", integer((NC.news_in_window == c).sum()))
put("news.leakwindow", integer((~NC.leak_found.isin(["none found", "rumour before window"])).sum()))
put("news.yeslist", ", ".join(NC[NC.news_in_window == "yes"].coin))


def tex_escape(s):
    return (s.replace("\\", "").replace("&", "\\&").replace("%", "\\%").replace("$", "\\$").replace("#", "\\#")
            .replace("_", "\\_"))


body = ["\\begin{tabular}{@{}lp{8.6cm}l@{}}", "\\toprule",
        "Coin & Other news found for the 24 hours before the announcement bar & In window \\\\", "\\midrule"]
for _, r in NC.iterrows():
    body.append(f"{r.coin} & {tex_escape(r.finding)} & {r.news_in_window} \\\\")
body += ["\\bottomrule", "\\end{tabular}"]
write("tab_news.tex", "\n".join(body) + "\n")

# Appendix table: timeline
rows = [(V["tl.plan"], "Pre-analysis plan committed", f"git {V['tl.plan.hash']}"),
        (V["tl.fetchers"], "Fetch code committed (Binance feed, Gate candles)", f"git {V['tl.fetchers.hash']}"),
        (V["tl.amend1"], "Amendment 1 committed (fresh sample, identity, coverage, bar timing)", f"git {V['tl.amend1.hash']}"),
        (V["tl.code"], "Event builder and analysis code committed", f"git {V['tl.code.hash']}"),
        (V["tl.fetchdone"], "Gate hourly download finished", "titan file time"),
        (V["tl.events1h"], "Hourly event list built", "titan file time"),
        (V["tl.amend2"], "Amendment 2 committed (control-filter fix, 4-hour sample in full)", f"git {V['tl.amend2.hash']}"),
        (V["tl.res1h"], "Hourly results written", "titan file time"),
        (V["tl.events4h"], "4-hour event list built", "titan file time"),
        (V["tl.res4h"], "4-hour results written", "titan file time"),
        (V["tl.d1logged"], "Deviations D1--D3 logged (after results)", "DEVIATIONS.md"),
        (V["tl.d1start"], "D1 rerun started", "titan file time"),
        (V["tl.d1done"], "D1 results written", "titan file time")]
body = ["\\begin{tabular}{@{}lp{6.6cm}l@{}}", "\\toprule", "Time (UTC) & Step & Source \\\\", "\\midrule"]
body += [f"{a} & {b} & {c} \\\\" for a, b, c in rows]
body += ["\\bottomrule", "\\end{tabular}"]
write("tab_timeline.tex", "\n".join(body) + "\n")

# ------------------------------------------------------------------ figures
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans"], "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})
fig, axes = plt.subplots(1, 2, figsize=(6.8, 2.6))
for ax, s, title in ((axes[0], "prim", "Hourly sample (primary)"), (axes[1], "sec", "4-hour sample (secondary)")):
    x = 100 * PLAC[s][np.isfinite(PLAC[s])]
    obs = 100 * R[s]["primary"]["ar_pre24"]["mean"]
    ax.hist(x, bins=40, color="0.75", edgecolor="0.35", linewidth=0.4, hatch="///")
    ax.axvline(obs, color="black", linewidth=1.6, linestyle="-")
    ax.text(obs, ax.get_ylim()[1] * 0.92, f" observed\n {obs:+.2f}%", ha="left" if obs < np.percentile(x, 90) else "right",
            va="top", fontsize=8)
    ax.set_title(title, fontsize=9)
    ax.set_xlabel("Mean pre-announcement AR of pseudo-events (%)")
    ax.set_ylabel("Count of 1,000 draws")
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_placebo.pdf"))
plt.close(fig)

fig, ax = plt.subplots(figsize=(6.0, 2.9))
A4 = AR["sec"]
rng = np.random.default_rng(1)
marks = {"S": "o", "F": "s", "F2": "^"}
for i, t in enumerate(("S", "F", "F2")):
    y = 100 * A4[A4.type == t].ar_pre24.values
    xj = i + rng.uniform(-0.18, 0.18, len(y))
    ax.scatter(xj, y, s=12, marker=marks[t], facecolors="none", edgecolors="0.25", linewidths=0.6)
    ax.plot([i - 0.28, i + 0.28], [y.mean()] * 2, color="black", linewidth=1.8)
    ax.plot([i - 0.28, i + 0.28], [np.median(y)] * 2, color="black", linewidth=1.0, linestyle="--")
ax.axhline(0, color="0.5", linewidth=0.6)
ax.set_xticks([0, 1, 2])
ax.set_xticklabels([f"S: spot listing\n(n={(A4.type == 'S').sum()})", f"F: perpetual, not on spot\n(n={(A4.type == 'F').sum()})",
                    f"F2: perpetual, on spot\n(n={(A4.type == 'F2').sum()})"])
ax.set_ylabel("AR over [-24h, 0) (%)")
ax.plot([], [], color="black", linewidth=1.8, label="mean")
ax.plot([], [], color="black", linewidth=1.0, linestyle="--", label="median")
ax.legend(frameon=False, fontsize=8, loc="upper left")
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_types.pdf"))
plt.close(fig)

# ------------------------------------------------------------------ values.tex
with open(os.path.join(OUT, "values.tex"), "w", encoding="utf-8", newline="\n") as fh:
    fh.write("% generated by scripts/make_numbers.py -- do not edit\n")
    fh.write("\\makeatletter\n\\newcommand{\\V}[1]{\\ifcsname V@#1\\endcsname\\csname V@#1\\endcsname\\else"
             "\\PackageError{values}{Undefined value #1}{}\\fi}\n\\makeatother\n")
    for k in sorted(V):
        fh.write(f"\\expandafter\\def\\csname V@{k}\\endcsname{{{V[k]}}}\n")
    # p-values with their relation sign, for running text: $p\V{key.rel}$ gives p=0.786 or p<0.001
    for k in sorted(V):
        last = k.rsplit(".", 1)[-1]
        if (last in ("p", "pw") or ".holm." in k) and V[k].startswith("\\ensuremath{"):
            inner = V[k][len("\\ensuremath{"):-1]
            rel = inner if inner.startswith("<") else "=" + inner
            fh.write(f"\\expandafter\\def\\csname V@{k}.rel\\endcsname{{\\ensuremath{{{rel}}}}}\n")
print(f"{len(V)} values, tables and figures written to {OUT}")
