"""Shared code for 'Living on the limit'.

One result per lifter and class system. Counts of weigh-ins in 0.5% wide bins of log body weight. The counterfactual is a smooth
curve fitted only to bins away from the limits. Main answer: of the lifters who would naturally weigh up to 3% above a
limit, the share missing from there. Second answer: the surplus just below the limit, on the same scale.
"""
import hashlib
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
LIMITS = {("IPF", "M"): [66, 74, 83, 93, 105, 120], ("IPF", "F"): [52, 57, 63, 72, 84],
          ("Traditional", "M"): [67.5, 75, 82.5, 90, 100, 110, 125], ("Traditional", "F"): [52, 56, 60, 67.5, 75, 82.5]}
STEP, BELOW, ABOVE, OUT = 0.005, 0.02, 0.03, 0.04   # bin width; surplus zone; missing zone; end of the excluded zone


def is_exploration(name):
    h = int(hashlib.sha256(("living-on-the-limit|" + name).encode()).hexdigest()[:8], 16)
    return h / 0xFFFFFFFF < 0.30


def build(parquet, exploration=True, ids=False):
    """Raw full meets 2012 to 2019; one meet per lifter and system, picked by a fixed hash."""
    import duckdb
    d = duckdb.sql(f"""select Name, Sex, Date, BodyweightKg bw, WeightClassKg wc,
            case when coalesce(ParentFederation, Federation)='IPF' then 'IPF' else 'Traditional' end system
        from '{parquet}' where Event='SBD' and Equipment='Raw' and TotalKg>0 and BodyweightKg>0 and Sex in ('M','F')
          and Date>='2012-01-01' and Date<'2020-01-01' and WeightClassKg is not null""").df()
    names = pd.Series(d.Name.unique())
    d = d[d.Name.isin(names[[is_exploration(n) == exploration for n in names]])]
    ok = np.zeros(len(d), bool)
    lab = d.wc.astype(str).str.rstrip("+")
    for (s, x), l in LIMITS.items():
        extra = {"IPF": {"M": [53, 59], "F": [43, 47]}, "Traditional": {"M": [52, 56, 60, 140], "F": [44, 48, 90]}}[s][x]
        ok |= ((d.system == s) & (d.Sex == x) & lab.isin([f"{v:g}" for v in l + extra])).to_numpy()
    d = d[ok].copy()
    d["pick"] = [hashlib.sha256(f"{n}|{t}".encode()).hexdigest() for n, t in zip(d.Name, d.Date)]
    d = d.sort_values("pick").drop_duplicates(["Name", "system"])
    d["id"] = pd.factorize(d.Name)[0]
    return d[["system", "Sex", "bw"] + ["id"] * ids].sample(frac=1, random_state=0).reset_index(drop=True)


def edges(limits):
    """Bins of equal log width in each gap, with every limit exactly on an edge (a weigh-in at the limit counts as below)."""
    l = np.log(np.asarray(limits, float))
    pts = np.concatenate([[l[0] - 0.12], l, [l[-1] + 0.12]])
    e = [np.linspace(a, b, int(round((b - a) / STEP)) + 1)[:-1] for a, b in zip(pts[:-1], pts[1:])]
    return np.concatenate(e + [[pts[-1]]])


def count(bw, e):
    return np.histogram(-np.log(bw) - 1e-9, bins=-e[::-1])[0][::-1].astype(float)   # intervals open below, closed above


def zones(e, L):
    m, l = (e[:-1] + e[1:]) / 2, np.log(L)
    return (m > l - BELOW) & (m < l), (m > l) & (m < l + ABOVE), (m > l - BELOW) & (m < l + OUT)


def fit(method, x, y, w, keep):
    """Counterfactual density (count per unit width) for every bin, from the bins in keep."""
    z = 2 * (x - x.min()) / (x.max() - x.min()) - 1
    if method == "polynomial":      # classic bunching estimator: 7th-degree polynomial in the counts
        c = np.polynomial.chebyshev.chebfit(z[keep], (y / w)[keep], 7)
        return np.clip(np.polynomial.chebyshev.chebval(z, c), 0, None) * w
    if method == "spline":          # penalised spline for counts, penalty by cross-validation
        from sklearn.linear_model import RidgeCV
        from sklearn.preprocessing import SplineTransformer
        B = SplineTransformer(n_knots=12, degree=3).fit(z[:, None]).transform(z[:, None])
        r = np.sqrt(y + 0.375)
        return np.clip(RidgeCV(np.logspace(-4, 2, 13)).fit(B[keep], r[keep]).predict(B), 0, None) ** 2 - 0.375
    if method == "TabICL":          # tabular foundation model, square-root counts
        global _M
        from tabicl import TabICLRegressor
        r = np.sqrt(y + 0.375)
        return np.clip(TabICLRegressor(random_state=0).fit(z[keep, None], r[keep]).predict(z[:, None]), 0, None) ** 2 - 0.375
    raise ValueError(method)


def estimate(y, e, limits, method, extra=()):
    """{limit: (missing share, surplus share)}; limits in extra are placebo points, also left out of the fit."""
    x, w = (e[:-1] + e[1:]) / 2, np.diff(e) / STEP
    keep = np.ones(len(x), bool)
    for L in list(limits) + list(extra):
        keep &= ~zones(e, L)[2]
    c = fit(method, x, y, w, keep)
    out, tot = {}, np.zeros(4)
    for L in (list(extra) or list(limits)):
        b, a, _ = zones(e, L)
        v = np.array([y[a].sum(), c[a].sum(), y[b].sum(), c[b].sum()])
        tot += v
        out[L] = (1 - v[0] / v[1], (v[2] - v[3]) / v[1])
    out["all limits"] = (1 - tot[0] / tot[1], (tot[2] - tot[3]) / tot[1])
    return out


def with_interval(y, e, limits, method, boots, seed, extra=()):
    est, g = estimate(y, e, limits, method, extra), np.random.default_rng(seed)
    d = [estimate(g.poisson(y).astype(float), e, limits, method, extra) for _ in range(boots)]
    rows = []
    for L, v in est.items():
        for i, k in enumerate(("missing above", "surplus below")):
            se = np.std([q[L][i] for q in d], ddof=1)
            rows.append(dict(limit=str(L), answer=k, method=method, est=v[i], lo=v[i] - 1.96 * se, hi=v[i] + 1.96 * se))
    return rows
