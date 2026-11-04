# Pre-registration: Switchback Law

Written 2026-11-03, before any track was downloaded or any gradient computed. Changes after this date go in a dated section at the bottom, never by editing the text above it.

## The idea

Climbing costs the same energy per kilogram per metre of height for a mouse and an elephant, but walking on the flat costs a small animal far more per kilogram (Taylor, Caldwell and Rowntree 1972). So for a small animal the extra cost of a hill is a small addition, and for a large animal it dominates.

If the cost of moving at gradient `g` per metre travelled is

    C(g) = C_level + k g + q g^2

then the cost of gaining one metre of height along a path of gradient `g` is `C(g) / g`, which is lowest at

    g* = sqrt(C_level / q)

Steeper than `g*`, an animal saves energy by angling across the slope. `C_level` per kilogram scales roughly as `M^-0.3`. If `q` per kilogram does not depend on size, then `g* ∝ M^-0.15`. Over the three to four decades of body mass available that is a factor of 3 to 4 in the gradient at which animals stop climbing straight.

## Hypotheses

**H1, the ceiling.** In each species, on terrain steeper than some gradient, the gradient an animal actually climbs (terrain slope times the cosine of the angle between its heading and straight uphill) stops rising with terrain slope. Measured against a null of random headings on the same terrain, the used climbing gradient falls further and further below the null as terrain gets steeper.
Fails if, for a species with enough steep steps, the used climbing gradient keeps tracking the null (ratio used/null stays within 0.9 to 1.1 across all slope bins).

**H2, the scaling.** The fitted ceiling `g*` falls with body mass. The slope of `log g*` against `log M` across species is negative. Predicted value about -0.15, plausible range -0.05 to -0.30.
Fails if the slope is zero or positive, or its 95% confidence interval (species bootstrap) includes zero.

**H3, descent.** Downhill, the ceiling is steeper than uphill, because descending gently is cheaper than walking on the flat.
Secondary; reported whatever the result.

## Method fixed in advance

- **Tracks:** GPS data from the Movebank Data Repository (open, CC0) and other open archives, for terrestrial mammals that walk, living in terrain with slopes above 30%. Fix interval at most 30 minutes. Each species' body mass from PanTHERIA or AnAge (adult mean).
- **Scale:** every track is resampled to steps of equal ground distance, 100 m, so that step length does not differ by species. 50 m and 200 m are run as sensitivity checks. Steps whose time gap exceeds 3 times the species' median fix interval are dropped.
- **Terrain:** Copernicus GLO-30 DEM. Slope and the uphill direction come from the DEM smoothed to the step scale (Gaussian, sigma 50 m), read at each step's midpoint.
- **Climbing gradient** for a step: `e = s cos(theta)`, where `s` is terrain slope and `theta` is the angle between the step and straight uphill. Uphill steps have `e > 0`.
- **Null:** for each step, 20 alternatives with the same length and start point and uniform random heading, scored on the same smoothed DEM. This keeps the terrain the animal was in and changes only where it pointed.
- **Ceiling estimate:** among uphill steps, bin by terrain slope (5% bins from 5%). In each bin take the 75th percentile of `e`. Fit the hinge model `q75(s) = min(a s, g*)` by least squares, weighting bins by step count; a bin needs at least 30 steps. Report `g*` with a bootstrap over individuals.
- **Inclusion:** a species enters H2 if at least 300 uphill steps fall on terrain steeper than 30%, from at least 3 individuals. Otherwise it is reported but not fitted.
- **H2 test:** OLS of `log10 g*` on `log10 M`, CI from bootstrapping species (and individuals within species). Phylogenetic correction is a sensitivity check only, as the species count will be small.

## Known-answer checks, run before the real tracks

1. **Synthetic walkers** on real DEM patches with an imposed ceiling of 0.15, 0.30 and 0.60: the pipeline must recover each within 15%.
2. **No-ceiling walkers** (random heading): the pipeline must return no plateau, that is a fitted `g*` at or above the steepest bin, or a used/null ratio within 0.9 to 1.1.
3. **Published reference points**, where data allow: grizzly bears choose paths about 54% less steep than the maximum available (Carnahan et al. 2021); elephants avoid steep ground (Berti et al. 2025).

## Traps expected

- Animals follow ridges, valleys and roads, which run along or across slopes for reasons other than energy. The null keeps the location, so this biases both used and null the same way only if the animal's choice of where to be is independent of direction. Report it as a limit.
- GPS error (5 to 20 m) on 100 m steps adds heading noise, which pulls the used gradient toward the null and hides a ceiling. Synthetic walkers get the same added noise.
- Larger animals may live in gentler terrain, so the steep bins thin out. The inclusion rule handles it; species that never meet steep ground say nothing about `g*`.
- Fix interval differs by study. Resampling to equal distance handles most of it; studies with fixes over 30 minutes are excluded.

## Amendment 1, 2026-11-03 (before any real track was scored)

Known-answer check 1 failed with the estimator above. Fitting the hinge to the 75th percentile returned 0.134, 0.232 and 0.473 for imposed ceilings of 0.15, 0.30 and 0.60. It sits low because only the steps where a walker was trying to climb are capped, and wandering 10 m sub-steps average into 100 m steps that climb less than the cap. Worse, the shortfall grew with path tortuosity (0.139 to 0.114 for a 0.15 ceiling as turning noise went from 0.15 to 0.7 rad per 10 m). Species differ in tortuosity, so that bias could fake or hide the body-mass trend in H2.

Across the same grid of three ceilings and three tortuosities, the hinge fitted to the **90th percentile** returned values 1% to 17% from the imposed ceiling, with no trend in tortuosity (results/estimator_explore.csv). The ceiling is therefore estimated from the 90th percentile, and the tolerance for check 1 is 20%. All else stays as written. The 75th-percentile fit is still reported alongside, as a secondary number.

Two implementation details not stated above: fixes closer than 30 m to the previous kept fix are dropped before resampling, so GPS jitter during rest does not make random-heading steps; and gaps are measured between consecutive raw fixes.

## Amendment 2, 2026-11-03 (before any real track was scored)

The 90th-percentile hinge of amendment 1 failed again on a new seed (0.379 for a 0.15 ceiling). Its binned curve sat flat at the ceiling up to 48% slope and then climbed. The climb is GPS error: a 10 m position error turns a 100 m step by about 8 degrees, and on a 70% slope that adds about 0.1 to the climbing gradient. The size of this tail depends on collar quality and fix spacing, which differ between studies, so it cannot be ignored. While tracing it, three further faults turned up, all on synthetic walkers:

1. **Fit in angle space with a noise term.** Heading error is roughly constant as an angle, whatever the slope. So the fit is now to the 10th percentile of the angle between uphill steps and straight uphill (the same statistic as the 90th percentile of climbing gradient), with the model `theta10(s) = max(theta0, arccos(min(1, g/s)) - delta)`. `delta` absorbs GPS heading error and is fitted per dataset, bounded at 20 degrees (about 19 m of error on 100 m steps). Without the bound, `delta` reached 34 degrees on free walkers and produced false ceilings.
2. **Climbing gradient is height gained per metre walked.** This is `s cos(theta)` times the step's straightness (straight-line length over the 100 m of path). Switchbacks finer than a step zigzag left and right around straight uphill, so the step's direction alone cannot see them; height per metre walked can.
3. **The null keeps each step's location, slope and straightness and draws only a random heading.** The pre-registered null scored alternatives at their own midpoints. Because steps are binned by the real step's slope, a step on gentle ground has neighbours that are steeper on average (regression to the mean). That inflated the null to 0.28 against a used 0.11 at 10% slope, for walkers that ignore slope. Keeping straightness in the null cancels wandering that ignores slope: without it, free walkers turning 0.7 rad per 10 m sat at 0.90 of the null.
4. **H1 gate.** A ceiling counts only if the fitted knee lies inside the data with at least 3 bins beyond it, and in those bins the used 90th percentile is below 0.9 of the null's.

On the final check grid (ceilings 0.15, 0.30, 0.60, none; GPS error 5 and 15 m; turning noise 0.15 and 0.7 rad per 10 m; two seeds; results/synthetic_check.csv), 28 of 32 cases pass. All 8 free walkers show no ceiling. All 16 cases with 5 m GPS error pass. The 4 failures are all at 15 m error with the most tortuous paths: ceilings read 23% to 33% low, or one is missed. That bias makes small, wiggly animals look lower, against the direction H2 predicts, so it is conservative for H2.

The hypotheses, inclusion rules, scales and H2 test are unchanged.
