# Living on the limit

**How strongly do weight classes bend the body weights of competitive powerlifters?**

![Weigh-ins pile up under whichever limits apply](paper/figures/living_on_the_limit.png)

For every 100 weigh-ins within 1% below a class limit, there are 12 within 1% above it. Among lifters of another class system, for whom the same weight is no limit, there are 115.

The report is in [`paper/living-on-the-limit.pdf`](paper/living-on-the-limit.pdf).

> **Exploratory stage.** These results use 30% of lifters. The other 70% stay locked until the analysis plan is registered.

## Findings so far

- An estimated 45–53% of the lifters expected within 3% above a limit are missing from there, depending on sex and class system. Other reasonable zones around the limits give 29–57%.
- In simulations with a known answer, a seventh-degree polynomial is unbiased when lifters only cut weight. If others also gain weight up to a limit, it reads about 9 points too low.
- TabICLv2, a tabular foundation model, is biased in every scenario, including the one in which nobody moves.

## Reproduce

```powershell
conda env create -f environment.yml
conda activate living-on-the-limit
python src/run_all.py data/openpowerlifting_2026-12-19.parquet --quick
python src/run_all.py data/openpowerlifting_2026-12-19.parquet
```

`--quick` runs two simulation repetitions as a test. The full run needs an NVIDIA GPU for TabICLv2: allow about 2 hours on an RTX 4070 that is doing nothing else. Add `--without-tabicl` to run only the standard methods. New results go to `results_new`, so the deposited ones stay untouched.

The registered analysis can be rehearsed on the exploration sample. It refuses the locked sample without the link of the published plan, [`PREREGISTRATION.md`](PREREGISTRATION.md):

```powershell
python src/confirm.py data/openpowerlifting_2026-12-19.parquet --rehearsal --out results_new
```

To rebuild the report's tables and numbers from the deposited results, no data or GPU needed:

```powershell
python tools/make_tables.py
cd paper
latexmk -pdf living-on-the-limit.tex
```

## Contents

| Path | What it holds |
|---|---|
| `PREREGISTRATION.md` | The analysis plan, fixed before the locked data are opened |
| `src/ll_common.py` | Sample, class limits, bins and the three estimators |
| `src/cross_system.py` | Jump at each limit, compared between the two class systems |
| `src/explore.py` | Missing share and surplus at every limit; also the failed placebo test |
| `src/simulate.py`, `src/summarise.py` | Known-answer simulation |
| `src/confirm.py` | The registered analysis; locked until registration |
| `src/figure.py` | The figure |
| `results/` | Result files behind every number in the report |
| `tools/make_tables.py` | Writes the report's tables and quoted numbers from `results/` |
| `paper/` | LaTeX source, bibliography and PDF |
| `data/README.md` | How to get the data |

## Citing and licence

See `CITATION.cff`. Code is under the MIT licence. The report, figure and result tables are under CC BY 4.0.
