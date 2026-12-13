# Plate Metrology Eval

How much does a portion estimate miss by, and which meals did the system decline to measure? This package reports both answers from one ledger. The static [instrument](docs/index.html) explores five ways a benchmark can mislead. All examples are synthetic.

## Score a ledger

Use [Pixi](https://pixi.sh) on Apple silicon or x86-64 Linux. From the project root, run

```sh
pixi install --locked
pixi run --locked python -m plate_metrology_eval examples/attempts.json
pixi run --locked check
```

The example has four attempts in three clusters. Three estimates have 8 g mean absolute error (MAE). Substituting the specified fallback on the fourth attempt raises all-attempt MAE to 18.5 g. The JSON includes both denominators, signed errors and seeded 95% percentile limits. The installed wheel provides the same command as `plate-eval`.

Each object needs a unique `key`, an independent-unit `cluster`, a reference `truth`, and exactly one of `estimate` or `fallback`. Each portion contains numeric `grams` and `kcal`. Use a fixed fallback policy chosen before looking at outcomes. A true zero and a missing estimate have different meanings. Keep repeated views of one meal in one cluster. If the same person contributes several meals, resample at the person level when that is the independent sampling unit.

```python
from plate_metrology_eval import cluster_mean, holm, opaque_upper, set_f1

# Paired loss differences in grams, ordered by attempt.
difference = cluster_mean([-4, 1, 7, -2], ["a", "a", "b", "c"], seed=41)
adjusted = holm({"photo_vs_sweep": 0.012, "photo_vs_depth": 0.04})
upper = opaque_upper(0, 59)
raw = set_f1(["rice bowl"], ["rice", "beans"])
expanded = set_f1(["rice bowl"], ["rice", "beans"],
                  constituents={"rice bowl": ["rice", "beans"]})
```

## Estimands and limits

- Bias is the mean prediction minus reference. MAE averages the absolute differences. A cluster draw samples the observed number of clusters with replacement and carries along every attempt. The mean weights attempts equally, including repeated draws. One cluster gives no interval. Few clusters give coarse percentile limits. Pair systems on identical keys before differencing, preserving sign and units.
- [Holm adjustment](https://stat.ethz.ch/R-manual/R-devel/library/stats/help/p.adjust.html) takes prespecified, valid p-values for one family. Compare the adjusted values with the chosen family error rate. Use `paired_contrasts(baseline, methods, clusters)` with per-attempt losses keyed by ID, named candidate loss dictionaries and a cluster ID per key. A negative mean favors the candidate. The two-sided test flips one sign per independent cluster under the null of exchangeable method labels. It enumerates all signs through 14 clusters and uses seeded Monte Carlo with a plus-one correction above that. Intervals are marginal. Only the p-values are adjusted.
- For [Mondrian split conformal prediction](https://github.com/scikit-learn-contrib/MAPIE/blob/master/doc/content/conformal-prediction/conditional-guarantees.md), pass disjoint lists of `Observation(unit, group, truth, estimate)` to `mondrian(calibration, test, target=0.9)`. Define groups in advance. Each independent unit occurs once. In each group take absolute residual rank ⌈(n + 1) × target⌉, counting from one. The symmetric interval includes endpoints and has width twice the radius, with no clipping. An unavailable rank gives an unbounded interval, represented by a null width and radius. A new group has the same fallback. Report test counts with coverage. The guarantee needs exchangeability within groups and does not cover arbitrary capture shifts.
- Count one false accept for each independent, fully opaque trial that receives a portion estimate. [Exact binomial inversion](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html) gives a one-sided upper limit, even after zero errors. Repeated frames of one lid are not independent trials.
- Report both literal and expanded label sets. Freeze the recipe map before scoring. Recursively expand composites on both sides, deduplicate and compute 2 × intersection size divided by the sum of set sizes. Two empty sets score one. Portion error still requires a separate measurement.
- `physics.check_panel` checks a simplified [4/4/9 calculation](https://www.fda.gov/files/food/published/Food-Labeling-Guide-%28PDF%29.pdf) and tests whether protein, carbohydrate and fat exceed serving mass. Supply explicit rounding tolerances. Fiber, polyols, alcohol and food-specific factors can change energy. These flags describe an arithmetic model, not regulatory compliance.

## Public reference schemas

| Source | Evaluation unit | Preserve when mapping |
| --- | --- | --- |
| [Nutrition5k](https://github.com/google-research-datasets/Nutrition5k) | Dish ID | Separate dish totals from repeating ingredient fields. Group camera views before resampling. |
| [Food Portion Benchmark](https://huggingface.co/datasets/issai/Food_Portion_Benchmark) | Annotated food occurrence | Match detection and weight before aggregating a scene. Keep missed items in the denominator. |
| [NutritionVerse-Real](https://arxiv.org/abs/2401.08598) | Dish with multiple images | Keep all views in one split and retain component weights where available. |
| [LeFood-Set](https://data.mendeley.com/datasets/cchsk79jkt/1) | Food remaining on a tray | Distinguish observer levels from measured leftovers. Never read an ordinal level as grams. |
| [SimpleFood45](https://lorenz.ecn.purdue.edu/~gvinod/simplefood45/) | Food item across poses | Keep mass and volume separate. A conversion requires density. |

These are mapping notes. This repository redistributes no source images or records and reports no dataset scores. Check the terms for each release before obtaining data. The [roadmap](ROADMAP.md) lists planned importers and their acceptance tests.

## Inspect the instrument

Serve `docs/` with a static HTTP server. GitHub Pages can publish the directory directly. Run `pixi run python scripts/build_pages.py` to regenerate the synthetic curves. The `pages` task checks them against the source and validates the site. To stage the exact static files, pass `--check --output` with an empty destination directory to the builder.

The design follows a **measurement bench**. A researcher picks one failure mode, moves one control and reads the changed denominator or error next to the plot. A gold marker links the control to the selected measurement. Line patterns and text carry the distinction in both themes. The method, underlying values and download stay with the figure. On a phone the control precedes the plot so the comparison stays within reach.
