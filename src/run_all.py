"""Rebuilds every result and figure.

    python src/run_all.py data/openpowerlifting_2026-12-19.parquet --quick     (test: 2 repetitions, results in results_quick)
    python src/run_all.py data/openpowerlifting_2026-12-19.parquet             (full run, needs an NVIDIA GPU for TabICLv2)
"""
import argparse
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument("parquet", type=Path)
ap.add_argument("--quick", action="store_true")
ap.add_argument("--without-tabicl", action="store_true", help="simulation with the two standard methods only")
a = ap.parse_args()
data = a.parquet.resolve()
out = SRC.parent / ("results_quick" if a.quick else "results_new")
out.mkdir(exist_ok=True)


def run(script, *args):
    print(f"\n== {script}", flush=True)
    code = subprocess.run([sys.executable, str(SRC / script), *map(str, args)]).returncode
    if code:
        raise SystemExit(f"{script} stopped (code {code}); see the message above.")


methods = ["polynomial", "spline"] + ([] if a.without_tabicl else ["TabICL"])
run("cross_system.py", data, out / "cross_system.csv")
if not a.without_tabicl and not a.quick:
    run("explore.py", data, out / "exploration_table.csv")
run("simulate.py", out / "simulation_results.csv", "--reps", 2 if a.quick else 200, "--methods", *methods)
run("summarise.py", out / "simulation_results.csv")
if not a.without_tabicl:
    run("figure.py", data, out / "cross_system.csv", out / "simulation_results.csv", out / "living_on_the_limit.png")
print(f"\nDone. Results are in {out}")
