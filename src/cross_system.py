"""python cross_system.py openpowerlifting.parquet cross_system.csv     (exploration sample)

Placebo without a model. For every limit: weigh-ins within 1% above it per 100 within 1% below it, among lifters competing
under that limit and among lifters of the other class system, for whom it is just another body weight. Limits with a limit of
the other system less than 2% away are left out. 100 would mean no jump. Intervals: normal approximation on the log ratio."""
import sys
import numpy as np
import pandas as pd
import ll_common as u

d, rows = u.build(sys.argv[1]), []
for (s, x), lim in u.LIMITS.items():
    o = "Traditional" if s == "IPF" else "IPF"
    for L in lim:
        if min(abs(np.log(q / L)) for q in u.LIMITS[(o, x)]) < 0.02:
            continue
        for who, sys_ in (("own limit", s), ("other system", o)):
            r = np.log(d.bw[(d.system == sys_) & (d.Sex == x)] / L)
            a, b = ((r > 1e-9) & (r <= 0.01)).sum(), ((r <= 1e-9) & (r > -0.01)).sum()
            se = np.sqrt(1 / max(a, 1) + 1 / max(b, 1))
            rows.append(dict(sex=x, limit=L, limit_of=s, lifters=who, above=a, below=b, per100=100 * a / b,
                             lo=100 * a / b * np.exp(-1.96 * se), hi=100 * a / b * np.exp(1.96 * se)))
t = pd.DataFrame(rows); t.to_csv(sys.argv[2], index=False); print(t.round(1).to_string(index=False))
g = t.groupby("lifters")[["above", "below"]].sum(); print((100 * g.above / g.below).round(1).to_string())
