# Thirty days of benchmark work

Start after the first public review. Each row names a change and the evidence for accepting it. Use a synthetic fixture based on a cited public schema unless redistribution terms explicitly permit a sample. If a check fails, carry the question forward and publish the result when reproducible. A day is a work unit, not a commit quota.

| Day | Investigation or change | Evidence to publish |
| --: | --- | --- |
| 1 | Specify an adapter record for dish, view, component, quantity and unit. | A versioned example and a rejected mixed-unit record. |
| 2 | Parse the repeating ingredient fields in Nutrition5k dish metadata. | Synthetic dishes with one and three ingredients and a truncated tuple. |
| 3 | Check Nutrition5k totals against ingredient sums. | A rounding budget and a test that catches duplicate mass. |
| 4 | Resolve overhead and side views to the same dish. | A split manifest that fails on a cross-split view. |
| 5 | Map Food Portion Benchmark instances to scene predictions. | A diagram and a test of two foods sharing one class. |
| 6 | Score unmatched food instances explicitly. | A two-by-two match example including a miss and an extra detection. |
| 7 | Document detection-conditioned and full-scene error. | Recomputed numerators and denominators for the same fixture. |
| 8 | Validate NutritionVerse-Real dish and component keys. | A valid join and a diagnostic for an orphan component. |
| 9 | Compare independent-dish and repeated-view uncertainty. | Seeded intervals and an example of why duplicating frames changes naive estimates. |
| 10 | Map LeFood-Set observation levels to an ordered scale. | A codebook with a test that rejects gram conversion. |
| 11 | Add weighted agreement for leftover categories. | A hand-calculated confusion matrix and its degenerate case. |
| 12 | Parse SimpleFood45 item and pose fields. | Per-item grouping checks under reordered views. |
| 13 | Keep weight and volume separate when density is absent. | Unit conversion tests with a known density and a missing one. |
| 14 | Compare the five adapters on shared fields. | A generated support table with links to the schema versions checked. |
| 15 | Integrate a cylindrical vessel with a flat fill line. | Error against the analytic volume at three grid pitches. |
| 16 | Test a tapered bowl at partial fill. | Frustum volumes and a convergence plot. |
| 17 | Model a sloped support plane. | Rotation and translation invariance checks in world coordinates. |
| 18 | Separate cropped rims from completely hidden contents. | A small decision table and tests for four visibility cases. |
| 19 | Introduce masked cells and uncertainty about missing volume. | Lower and upper volume bounds under a stated height cap. |
| 20 | Audit false accepts across repeated views of one opaque scene. | An aggregation rule and an example of the wrong frame denominator. |
| 21 | Add a planning calculator for zero observed false accepts. | Minimal trial counts proved on both sides of each threshold. |
| 22 | Plot coverage and width by prespecified vessel and capture group. | A sparse group with an explicitly unbounded interval. |
| 23 | Check conformal ties and the smallest attainable finite rank. | Exact residual lists and a boundary regression test. |
| 24 | Compare symmetric intervals with physically clipped intervals. | Coverage and width before and after clipping nonnegative targets. |
| 25 | Stress calibration under a controlled prevalence shift. | Both marginal and within-group curves with fixed seeds. |
| 26 | Compare capture policies under a common time budget. | A Pareto table with a dominated alternative and a tie. |
| 27 | Vary fallback policies across the same rejected attempts. | A crossover calculation with paired intervals. |
| 28 | Audit a prespecified family of paired comparisons. | Exact sign-flip results checked against a small enumeration and Holm adjustment. |
| 29 | Review the instrument with keyboard navigation and narrow layouts. | A repeatable accessibility checklist and corrected rendering evidence. |
| 30 | Rebuild from the lockfile in a clean checkout. | Wheel and site checksums, test results, limitations and release notes. |
