"""Writes every table and quoted number of the report from results/*.csv, so that text and data cannot drift apart.

    python tools/make_tables.py
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
R, T = ROOT / "results", ROOT / "paper" / "tables"
T.mkdir(parents=True, exist_ok=True)
e = pd.read_csv(R / "exploration_table.csv"); c = pd.read_csv(R / "cross_system.csv"); s = pd.read_csv(R / "simulation_results.csv")
e["limit"], s["limit"] = e.limit.astype(str), s.limit.astype(str)
M = [("polynomial", "Polynomial"), ("spline", "Spline"), ("TabICL", "TabICLv2")]
G = [("IPF", "M", "IPF men"), ("IPF", "F", "IPF women"), ("Traditional", "M", "Traditional men"), ("Traditional", "F", "Traditional women")]
ci = lambda r: f"{100 * r.est:.1f} [{100 * r.lo:.1f}, {100 * r.hi:.1f}]".replace("-", "$-$")
num = lambda v, d=1: f"{v:.{d}f}".replace("-", "$-$")

pool = e[(e.kind == "limit") & (e.limit == "all limits")]
L = []
for sy, x, name in G:
    g = pool[(pool.system == sy) & (pool.sex == x)]
    for i, (a, lab) in enumerate((("missing above", "missing above"), ("surplus below", "surplus below"))):
        row = [ci(g[(g.answer == a) & (g.method == m)].iloc[0]) for m, _ in M]
        L.append(" & ".join([name if i == 0 else "", f"{g.lifters.iloc[0]:,}".replace(",", "\\,") if i == 0 else "", lab] + row) + r" \\")
(T / "pooled.tex").write_text("\n".join(L) + "\n\\bottomrule%\n")

p = e[(e.kind == "limit") & (e.limit != "all limits") & (e.answer == "missing above") & (e.method == "polynomial")]
L = []
for sy, x, name in G:
    for i, (_, r) in enumerate(p[(p.system == sy) & (p.sex == x)].iterrows()):
        w = c[(c.limit_of == sy) & (c.sex == x) & (np.isclose(c.limit, float(r.limit)))]
        q = [f"{t.per100:.1f} [{t.lo:.1f}, {t.hi:.1f}]" for k in ("own limit", "other system") for _, t in w[w.lifters == k].iterrows()] or ["--", "--"]
        L.append(" & ".join([name if i == 0 else "", f"{float(r.limit):g}", ci(r)] + q) + r" \\")
    L.append(r"\addlinespace")
(T / "limits.tex").write_text("\n".join(L[:-1]) + "\n\\bottomrule%\n")

z = s[s.limit == "all limits"].copy()
z["err"], z["hit"], z["width"] = 100 * (z.est - z.truth), (z.lo <= z.truth) & (z.truth <= z.hi), 100 * (z.hi - z.lo)
W = [("nobody moves", "Nobody moves"), ("cutters only", "Cutters only"), ("cutters and fillers", "Cutters and fillers")]
t = z.groupby(["world", "answer", "method"]).agg(reps=("rep", "nunique"), truth=("truth", lambda v: 100 * v.mean()), bias=("err", "mean"),
                                                rmse=("err", lambda v: np.sqrt((v ** 2).mean())), cov=("hit", "mean"), width=("width", "median"))
L = []
for w, name in W:
    for i, (m, lab) in enumerate(M):
        a, b = t.loc[(w, "missing above", m)], t.loc[(w, "surplus below", m)]
        L.append(" & ".join([name if i == 0 else "", lab] + [num(v) for r in (a, b) for v in (r.truth, r.bias, r.rmse)] + []) .replace("  ", " ")
                 + f" & {100 * a['cov']:.0f} & {100 * b['cov']:.0f}" + r" \\")
    L.append(r"\addlinespace")
(T / "simulation.tex").write_text("\n".join(L[:-1]) + "\n\\bottomrule%\n")

g = c.groupby("lifters")[["above", "below"]].sum()
v = {"OwnAbove": int(g.above["own limit"]), "OwnBelow": int(g.below["own limit"]), "OtherAbove": int(g.above["other system"]), "OtherBelow": int(g.below["other system"]),
     "OwnRatio": f"{100 * g.above['own limit'] / g.below['own limit']:.0f}", "OtherRatio": f"{100 * g.above['other system'] / g.below['other system']:.0f}",
     "OwnMin": f"{c[c.lifters == 'own limit'].per100.min():.0f}", "OwnMax": f"{c[c.lifters == 'own limit'].per100.max():.0f}",
     "OtherMin": f"{c[c.lifters == 'other system'].per100.min():.0f}", "OtherMax": f"{c[c.lifters == 'other system'].per100.max():.0f}",
     "NLimits": len(c) // 2, "NTotal": f"{pool.groupby(['system', 'sex']).lifters.first().sum():,}".replace(",", "\\,"), "SimReps": int(t.reps.min())}
for (sy, x, _), k in zip(G, ("IM", "IF", "TM", "TF")):
    r = pool[(pool.system == sy) & (pool.sex == x) & (pool.answer == "missing above") & (pool.method == "polynomial")].iloc[0]
    v[f"Miss{k}"], v[f"Ci{k}"] = f"{100 * r.est:.0f}", f"{100 * r.lo:.0f} to {100 * r.hi:.0f}"
for w, k in (("nobody moves", "None"), ("cutters only", "Cut"), ("cutters and fillers", "Fill")):
    for m, j in (("polynomial", "Poly"), ("spline", "Spl"), ("TabICL", "Tab")):
        v[f"Bias{k}{j}"] = num(t.loc[(w, "missing above", m)].bias)
v["TruthCut"] = num(t.loc[("cutters only", "missing above", "polynomial")].truth)
f = lambda q: f"{q:,}".replace(",", "\\,") if isinstance(q, int) else q
(T / "numbers.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{f(q)}}}\n" for k, q in v.items()))
print("\n".join(f"{k}: {q}" for k, q in v.items()))


# the rehearsal of the registered analysis (src/confirm.py --rehearsal), run on the exploration sample
q = pd.read_csv(R / "confirm_rehearsal.csv")


def plan(name, quantity, d=1, f=1, share=0.3, **where):
    """Estimate, interval, and the half-width expected in the locked sample, which is (1 - share) / share times as large."""
    w = q[q.quantity == quantity]
    for k, x in where.items(): w = w[w[k] == x]
    w = w.iloc[0]; half = f * (w.hi - w.lo) / 2 * np.sqrt(share / (1 - share))
    p[name], p[name + "Ci"], p[name + "Half"], p[name + "Power"] = num(f * w.estimate, d), f"{num(f * w.lo, d)} to {num(f * w.hi, d)}", num(half, d), num(half * 2.8 / 1.96, d)


p = {}
plan("PlanRatio", "H1 ratio, own limit to other system", 2)
z = q[q.quantity.str.contains("missing above, polynomial") & ~q.quantity.str.contains("surplus zone|5% above")]; z3 = q[q.quantity.str.contains("surplus zone to 3")]; z5 = q[q.quantity.str.contains("zone to 5")]
for k, w in (("Main", z), ("Three", z3), ("Five", z5)): p[f"Zone{k}Lo"], p[f"Zone{k}Hi"] = f"{100 * w.estimate.min():.0f}", f"{100 * w.estimate.max():.0f}"
with open(T / "numbers.tex", "a") as h: h.write("".join(f"\\newcommand{{\\{k}}}{{{x}}}\n" for k, x in p.items()))
