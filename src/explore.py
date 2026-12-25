"""python explore.py openpowerlifting.parquet exploration_table.csv     (30% of lifters, 2012 to 2019)

Real limits, and placebo points halfway between limits, where nothing should happen."""
import sys
import numpy as np
import pandas as pd
import ll_common as u

d, rows = u.build(sys.argv[1]), []
for (s, x), lim in u.LIMITS.items():
    bw = d.bw[(d.system == s) & (d.Sex == x)].to_numpy()
    e = u.edges(lim); y = u.count(bw, e)
    mids = [float(np.sqrt(a * b)) for a, b in zip(lim[:-1], lim[1:]) if np.log(b / a) > 0.115]
    print(s, x, len(bw), "lifters", flush=True)
    for m in ("polynomial", "spline", "TabICL"):
        rows += [r | dict(system=s, sex=x, lifters=len(bw), kind="limit") for r in u.with_interval(y, e, lim, m, 50, 1)]
        for q in mids:
            rows += [r | dict(system=s, sex=x, lifters=len(bw), kind="placebo", limit=f"{q:.1f}")
                     for r in u.with_interval(y, e, lim, m, 50, 2, extra=[q]) if r["limit"] != "all limits"]
    pd.DataFrame(rows).to_csv(sys.argv[2], index=False)
t = pd.DataFrame(rows)
print(t[(t.limit == "all limits")].round(3).to_string(index=False))
