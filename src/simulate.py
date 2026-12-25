"""Known-answer simulation: a smooth made-up population, made-up weight cutting at the IPF men's limits.

    python simulate.py simulation_results.csv --reps 200

"cutters only": some lifters up to 4% above a limit cut to it. "cutters and fillers": lifters 2% to 5% below a limit also
gain up to it, which breaks the surplus answer but not the missing answer. "nobody moves": both answers should be zero.
"""
import argparse
import os
import time

import numpy as np
import pandas as pd

import ll_common as u

LIM = u.LIMITS[("IPF", "M")]
WORLDS = {"nobody moves": (0.0, 0.0), "cutters only": (0.6, 0.0), "cutters and fillers": (0.6, 0.25)}


def draw(g, n):
    """Mixture with a slightly different shape in every repetition."""
    k = g.random(n)
    m = g.normal(0, 0.02, 3)
    return np.exp(np.where(k < .45, g.normal(np.log(80) + m[0], .13, n), np.where(k < .85, g.normal(np.log(95) + m[1], .15, n),
                  g.normal(np.log(118) + m[2], .17, n))))


def world(g, bw, cut, fill):
    new = bw.copy()
    truth, tot = {}, np.zeros(3)
    for L in LIM:
        d = np.log(bw / L)
        go = (d > 0) & (d < u.OUT) & (g.random(len(bw)) < cut * (1 - d / u.OUT))
        up = (d > -0.05) & (d < -0.02) & (g.random(len(bw)) < fill)
        mv = go | up
        new[mv] = L * np.exp(-np.minimum(g.exponential(0.005, mv.sum()), 0.019))
        a = (d > 0) & (d < u.ABOVE)
        truth[str(L)] = np.array([(go & a).sum(), mv.sum()]) / a.sum()   # missing above; everyone who moved to the limit
        tot += [(go & a).sum(), mv.sum(), a.sum()]
    truth["all limits"] = tot[:2] / tot[2]
    return new, truth


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--reps", type=int, default=200); ap.add_argument("--n", type=int, default=20000)
    ap.add_argument("--boots", type=int, default=25)
    ap.add_argument("--methods", nargs="+", default=["polynomial", "spline", "TabICL"])
    a = ap.parse_args()
    e = u.edges(LIM)
    rows = pd.read_csv(a.out).to_dict("records") if os.path.exists(a.out) else []
    done, start = {(r["rep"], r["world"]) for r in rows}, time.time()
    for rep in range(a.reps):
        for wi, (w, p) in enumerate(WORLDS.items()):
            if (rep, w) in done:
                continue
            g = np.random.default_rng([4713, rep])
            bw, truth = world(g, draw(g, a.n), *p)
            y = u.count(bw, e)
            for m in a.methods:
                rows += [r | dict(rep=rep, world=w, truth=truth[r["limit"]][int(r["answer"] == "surplus below")]) for r in u.with_interval(y, e, LIM, m, a.boots, rep)]
            pd.DataFrame(rows).to_csv(a.out, index=False)
        print(rep + 1, round(time.time() - start), "s", flush=True)
