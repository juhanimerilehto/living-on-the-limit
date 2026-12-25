"""python figure.py openpowerlifting.parquet output/cross_system.csv output/simulation_results.csv living_on_the_limit.png"""
import sys
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import ll_common as u

plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "axes.labelsize": 9, "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 8,
                     "legend.frameon": False, "axes.spines.top": False, "axes.spines.right": False})
BLUE, GREY, OR = "#0B63B5", "#6B6B6B", "#B8500B"
WORLDS = [("nobody moves", "Nobody\nmoves"), ("cutters only", "Some cut\nweight"), ("cutters and fillers", "Some cut,\nothers fill up")]
METHODS = [("polynomial", "Polynomial (standard)", GREY, "o"), ("spline", "Spline", OR, "s"), ("TabICL", "TabICLv2 (new)", BLUE, "D")]
d = u.build(sys.argv[1]); m = d[d.Sex == "M"]; q = pd.read_csv(sys.argv[2]); s = pd.read_csv(sys.argv[3])
s = s[(s.limit.astype(str) == "all limits") & (s.answer == "missing above")]; s = s.assign(err=100 * (s.est - s.truth))
fig = plt.figure(figsize=(7.08, 5.4), layout="constrained")
L, R = fig.subfigures(1, 2, width_ratios=[1.25, 1])
a1, a2, C = L.subplots(3, 1, height_ratios=[1, 1, 1.35]); B = R.subplots()
for ax, k, name in ((a1, "IPF", "IPF classes"), (a2, "Traditional", "traditional classes")):
    v = m.bw[m.system == k]; h = (np.ceil(v / 0.5 - 1e-9) * 0.5).value_counts(normalize=True) * 100
    ax.bar(h.index - 0.25, h.values, width=0.5, color="#4C4C4C", lw=0); lim = u.LIMITS[(k, "M")]
    ax.set(xlim=(63, 128), ylim=(0, 3.8), ylabel="Lifters (%)"); ax.set_xticks(lim, [f"{x:g}" for x in lim])
    ax.set_title(f"Men, {name} (n = {len(v) / 1000:.1f}k)", loc="left")
a2.set_xlabel("Body weight at weigh-in (kg); each tick is a class limit")
q["row"] = [("Men " if x == "M" else "Women ") + f"{l:g} kg" for x, l in zip(q.sex, q.limit)]
y, ticks = 0.0, []
for (o, _), z in q.groupby(["limit_of", "sex"], sort=False):
    if o not in [t[2] for t in ticks]: B.text(1, y - .62, f"{'IPF' if o == 'IPF' else 'Traditional'} limits", ha="right", transform=B.get_yaxis_transform())
    for r, w in z.groupby("row", sort=False):
        for who, c, mk, dy, lab in (("own limit", BLUE, "o", -.13, "Lifters competing under this limit"), ("other system", GREY, "D", .13, "Lifters in the other class system")):
            t = w[w.lifters == who].iloc[0]
            B.errorbar(t.per100, y + dy, xerr=[[t.per100 - t.lo], [t.hi - t.per100]], fmt=mk, ms=4, color=c, lw=1, label=None if ticks else lab)
        ticks.append((y, r, o)); y += 1
    y += .6
B.axvline(100, color="black", lw=.8, zorder=0); B.set_yticks([t[0] for t in ticks], [t[1] for t in ticks])
B.set(ylim=(y - .9, -1.2), xlim=(0, 172), xlabel="Weigh-ins within 1% above the limit\nper 100 within 1% below it"); B.grid(axis="x", color="#E3E3E3", lw=.6); B.set_axisbelow(True)
for i, (w, _) in enumerate(WORLDS):
    for j, (k, lab, c, mk) in enumerate(METHODS):
        e = s[(s.world == w) & (s.method == k)].err
        C.errorbar(i + (j - 1) * .2, e.mean(), yerr=[[e.mean() - e.quantile(.025)], [e.quantile(.975) - e.mean()]], fmt=mk, ms=4.5, color=c, lw=1.2, label=None if i else lab)
C.axhline(0, color="black", lw=.8, zorder=0); C.set_xticks(range(3), [b for _, b in WORLDS]); C.set(xlim=(-.5, 2.5), ylim=(-28, 7), ylabel="Error (points)")
C.set_title("Simulated lifters: error in the share missing", loc="left")
L.legend(*C.get_legend_handles_labels(), loc="outside lower center", ncols=3, handletextpad=.2, columnspacing=1)
R.legend(*B.get_legend_handles_labels(), loc="outside lower center", handletextpad=.3)
for ax, t in ((a1, "a"), (B, "b"), (C, "c")): ax.text(-.12 if ax is not B else -.33, 1.02, t, transform=ax.transAxes, fontsize=10, fontweight="bold")
fig.savefig(sys.argv[4], dpi=400, bbox_inches="tight")
