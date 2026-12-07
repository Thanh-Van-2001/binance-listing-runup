"""Run on titan (stdin): print first/last bar time and row count of every Gate candle file, as JSON."""
import json
import os

out = {}
for d in ("gate1h", "gate4h"):
    res = {}
    p = os.path.join("data", d)
    for fn in sorted(os.listdir(p)):
        if not fn.endswith("_USDT.csv"):
            continue
        with open(os.path.join(p, fn), "rb") as fh:
            lines = fh.read().splitlines()
        rows = lines[1:]
        if rows:
            res[fn[:-9]] = [int(rows[0].split(b",")[0]), int(rows[-1].split(b",")[0]), len(rows)]
        else:
            res[fn[:-9]] = None
    out[d] = res
print(json.dumps(out, ensure_ascii=False))
