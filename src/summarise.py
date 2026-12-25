"""python summarise.py simulation_results.csv     error and coverage, in percentage points, all limits pooled"""
import sys
import numpy as np
import pandas as pd


def table(d):
    d = d[d.limit.astype(str) == "all limits"].copy()
    d["err"] = 100 * (d.est - d.truth); d["hit"] = (d.lo <= d.truth) & (d.truth <= d.hi); d["width"] = 100 * (d.hi - d.lo)
    return d.groupby(["world", "answer", "method"], sort=False).agg(reps=("rep", "nunique"), truth=("truth", lambda v: 100 * v.mean()),
        bias=("err", "mean"), rmse=("err", lambda v: np.sqrt((v ** 2).mean())), coverage=("hit", "mean"), width=("width", "median")).reset_index()


if __name__ == "__main__":
    print(table(pd.read_csv(sys.argv[1])).round(2).to_string(index=False))
