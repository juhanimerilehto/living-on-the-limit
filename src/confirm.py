"""The registered analysis of weight classes. The locked 70% of lifters open only with a link to the registration.

    python src/confirm.py data/openpowerlifting_2026-12-19.parquet --rehearsal --out results_new                               (exploration sample, as a test)
    python src/confirm.py data/openpowerlifting_2026-12-19.parquet --registration https://doi.org/10.5281/zenodo.XXXXXXX --out results_confirm   (locked sample)
"""
import argparse
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

import ll_common as u

BOOTS, THIRD, HALF = 200, 1 / 3, 0.5


def arguments(what):
    """The locked sample opens only with the link of the registration; --rehearsal uses the exploration sample."""
    ap = argparse.ArgumentParser(); ap.add_argument("data", type=Path, help=what); ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rehearsal", action="store_true"); ap.add_argument("--registration"); ap.add_argument("--without-gpu", action="store_true")
    a = ap.parse_args()
    if a.rehearsal == bool(a.registration):
        raise SystemExit("Give either --rehearsal or --registration LINK.")
    if a.registration and not re.fullmatch(r"https://doi\.org/10\.5281/zenodo\.\d+|https://github\.com/juhanimerilehto/living-on-the-limit/releases/tag/v[\w.-]+", a.registration):
        raise SystemExit("The locked sample stays closed: give the link of the published plan, such as https://doi.org/10.5281/zenodo.1234567")
    a.out.mkdir(parents=True, exist_ok=True)
    return a


def save(a, rows, verdicts):
    t, name = pd.DataFrame(rows), "rehearsal" if a.rehearsal else "confirm"
    t.to_csv(a.out / f"{name}.csv", index=False)
    (a.out / f"{name}.json").write_text(json.dumps(dict(sample="exploration" if a.rehearsal else "locked", registration=a.registration, verdicts=verdicts), indent=1))
    print(t.round(3).to_string(index=False)); print(json.dumps(verdicts, indent=1))


def jumps(d, boots=1000):
    """Weigh-ins within 1% above per 100 within 1% below, pooled over limits, for lifters under the limit and for the other system. Lifters resampled."""
    F = np.zeros((len(d), 4))
    for (s, x), lim in u.LIMITS.items():
        o = "Traditional" if s == "IPF" else "IPF"
        for L in lim:
            if min(abs(np.log(q / L)) for q in u.LIMITS[(o, x)]) < 0.02: continue
            r, sex, own = np.log(d.bw.to_numpy() / L), (d.Sex == x).to_numpy(), (d.system == s).to_numpy()
            up, down = (r > 1e-9) & (r <= 0.01) & sex, (r <= 1e-9) & (r > -0.01) & sex
            for j, k in enumerate((up & own, down & own, up & ~own, down & ~own)): F[:, j] += k
    P = pd.DataFrame(F).groupby(d.id.to_numpy()).sum().to_numpy(); g = np.random.default_rng(11)
    f = lambda c: np.array([100 * c[0] / c[1], 100 * c[2] / c[3], (c[0] / c[1]) / (c[2] / c[3])])
    B = np.log([f(g.poisson(1.0, len(P)) @ P) for _ in range(boots)]); e, s = f(P.sum(0)), B.std(0, ddof=1)
    return [dict(quantity=n, group="all limits", estimate=v, lo=v * np.exp(-1.96 * q), hi=v * np.exp(1.96 * q)) for n, v, q in
            zip(("above per 100 below, own limit", "above per 100 below, other system", "H1 ratio, own limit to other system"), e, s)]


def shares(bw, lim, methods, boots, seed=1):
    """Pooled missing and surplus shares for several methods on the same redrawn counts."""
    e = u.edges(lim); y = u.count(bw, e); g = np.random.default_rng(seed); f = lambda v: np.array([u.estimate(v, e, lim, m)["all limits"] for m in methods])
    return f(y), np.array([f(g.poisson(y).astype(float)) for _ in range(boots)])


if __name__ == "__main__":
    a = arguments("OpenPowerlifting file"); d = u.build(a.data, a.rehearsal, ids=True); rows = jumps(d); v = {}
    v["H1"] = "supported: the jump belongs to the rules" if rows[2]["hi"] < HALF else "not supported"
    M = ["polynomial", "spline"] + ([] if a.without_gpu else ["TabICL"]); low, zones, gap, gaps = [], [], [], []
    for (s, x), lim in u.LIMITS.items():
        bw, name = d.bw[(d.system == s) & (d.Sex == x)].to_numpy(), f"{s} {'men' if x == 'M' else 'women'}"
        e, B = shares(bw, lim, M[:2], BOOTS)
        if len(M) == 3: e3, B3 = shares(bw, lim, ["polynomial", "TabICL"], 50, 2); gap.append(e3[1, 0] - e3[0, 0]); gaps.append(B3[:, 1, 0] - B3[:, 0, 0]); e, S = np.vstack([e, e3[1]]), [B.std(0, ddof=1)[0], B.std(0, ddof=1)[1], B3.std(0, ddof=1)[1]]
        else: S = list(B.std(0, ddof=1))
        for i, m in enumerate(M):
            for j, q in enumerate(("missing above", "surplus below")):
                rows.append(dict(quantity=("H2 " if i == j == 0 else "") + f"{q}, {m}", group=name, estimate=e[i, j], lo=e[i, j] - 1.96 * S[i][j], hi=e[i, j] + 1.96 * S[i][j], weigh_ins=len(bw)))
        low.append(e[0, 0] - 1.96 * S[0][0])
        for label, kw in (("zone to 5% above", dict(OUT=0.05)), ("surplus zone to 3% below", dict(BELOW=0.03))):      # the same estimator with other zones
            old = {k: getattr(u, k) for k in kw}; [setattr(u, k, w) for k, w in kw.items()]
            rows.append(dict(quantity=f"missing above, polynomial, {label}", group=name, estimate=shares(bw, lim, ["polynomial"], 0)[0][0, 0], weigh_ins=len(bw))); zones.append(rows[-1]["estimate"]); [setattr(u, k, w) for k, w in old.items()]
    v["H2"] = "not supported in every group" if min(low) <= THIRD else "supported: at least a third are missing in every group, whichever zone is used" if min(zones) > THIRD else "supported with the registered zones only: report the range over zones"
    if len(M) == 3:
        q, s = np.mean(gap), np.mean(gaps, axis=0).std(ddof=1); rows.append(dict(quantity="H3 missing above, TabICLv2 minus polynomial", group="mean of four groups", estimate=q, lo=q - 1.96 * s, hi=q + 1.96 * s))
        v["H3"] = "supported: the foundation model reads lower" if q + 1.96 * s < 0 else "not supported"
    save(a, rows, v)
