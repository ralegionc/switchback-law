# Pre-registration, round 2: Switchback Law

Written 2026-11-03, after round 1 results were known (see README) and before any round 2 code was run on real tracks or hikes. Changes after this date go in a dated section at the bottom.

## Why a second round

Round 1 found ceilings in only 2 or 3 of 9 species and no trend with body mass. Four weaknesses could explain a null result without it being true:

1. There was no real-world positive control, so failing to find a ceiling in animals cannot be told apart from the method failing on real tracks.
2. All steps were pooled, but the energy argument only applies when an animal is trying to gain height. A grazing elk drifting across a slope is not.
3. A percentile hinge uses only the steepest tenth of steps and needed a noise term that sat on its bound.
4. The 30 m terrain matched the actual climb of a 100 m step poorly in the mountains (correlation 0.48 for moose).

A fifth limitation was that species and landscape are confounded; round 2 adds tests within a species.

## Data

- **Animals:** the round 1 Movebank tracks and rules (median fix interval at most 30 minutes, 100 m steps, livestock guardian dogs relabelled, 2008 Ya Ha Tinda file dropped).
- **Galapagos tortoises** (Bastille-Rousseau et al. 2016): 47 tortoises of four taxa on volcano slopes, hourly fixes, carapace length for each animal. Tortoises move slowly, so hourly fixes are dense relative to their path; they are analysed at 50 m steps and only in H4. Mass from carapace length with `M = 0.000185 x CL^2.89` (kg, cm) is not used directly; H4 uses log carapace length, which is monotone in mass for any allometry.
- **Hikers:** GPS tracks from hikr.org (Kaggle `roccoli/gpx-hike-tracks`, about 12,000 hikes, mostly the Alps), with the site's difficulty grade T1 to T6. Body mass 80 kg (person plus pack).
- **Terrain:** USGS 3DEP 1/3 arc-second (about 10 m) where available (United States); Copernicus GLO-30 elsewhere. Climb along a step is measured from the raw elevation at its two ends.

## Method

- **Climbing bouts.** Along each track's equal-distance steps, take the elevation profile from the DEM at step ends and smooth it with a 3-step running median. A bout runs from a local minimum to the next local maximum whose net gain is at least 50 m, ignoring dips smaller than 15 m. Bouts are defined by net height gained, never by gradient.
- **Step selection.** For every step inside a bout, 20 alternative steps of the same length start from the same point in uniformly random directions. Climb `c` of each step is the elevation change between its ends over its length. Fit a conditional logistic regression, one stratum per step, with covariates `c+` and `c+^2` (uphill part) and `c-` and `c-^2` (downhill part).
- **Preferred climbing gradient.** `g_pref = -b1 / (2 b2)` from the uphill terms, defined when `b2 < 0`. It is the gradient at which the relative selection strength of an uphill step peaks. 95% CI by bootstrap over individuals (200 resamples).
- **Inclusion.** A group (species, or hiker difficulty grade) is fitted if it has at least 20 bouts from at least 3 individuals and 1,000 bout steps.

## Hypotheses

**H0, positive control (must pass for the rest to mean anything).** Hikers on graded trails (T1 to T3) have an interior preferred climbing gradient: `b2 < 0` with its 95% CI excluding zero, and `g_pref` between 0.10 and 0.40.
If H0 fails, round 2 reports animal results as uninterpretable.

**H1, the peak.** Each eligible species has an interior preferred climbing gradient (`b2 < 0`, CI excluding zero, `g_pref` below the 95th percentile of available uphill climb).

**H2, the scaling.** Across species with an interior peak, the slope of `log10 g_pref` on `log10 M` is negative, with the bootstrap 95% CI excluding zero. The physics sketch (Taylor flat-ground cost plus Minetti incline cost) predicts about -0.08; the round 1 pre-registration said -0.15 (range -0.05 to -0.30).

**H3, trails versus no trails.** Hikers on pathless alpine grades (T5 and T6) have a steeper `g_pref` than hikers on T1 to T3, or no interior peak.

**H4, within a species.** Among tortoises, larger animals prefer gentler climbs: in a model with a `c+ x log(carapace length)` interaction (and its square), the implied `g_pref` falls with carapace length, with the bootstrap CI of the slope excluding zero. Secondary: the same with sex in sexually dimorphic species that have both sexes in the data (bighorn sheep, moose, wolves), reported whatever the result.

## Known-answer checks, run before any real data

1. **Synthetic climbers** on real terrain, which want to gain height and climb at exactly an imposed gradient (0.15, 0.30, 0.50) where the slope allows, otherwise straight up, with heading noise and 10 m GPS error: `g_pref` must come back within 20%.
2. **Straight-up climbers** (no preferred gradient, head up the fall line with the same noise): must give no interior peak, or a `g_pref` at or above the 95th percentile of available climb.
3. **Terrain:** on the United States tracks, report the correlation between step climb on GLO-30 and on 3DEP, and between each and the smoothed-gradient prediction, so the gain from better terrain is measured, not assumed.

## Item not run here

Additional Movebank studies (Alpine ibex, chamois, red deer at 5 to 15 minute fixes) need a Movebank account and approval from each study's owners. They will be added only if the owner of this project obtains access, analysed with exactly these rules.

## Amendment 1, 2026-11-04 (before any real track or hike was scored in round 2)

Known-answer check 1 failed. On synthetic climbers that switchback at 0.15, 0.30 and 0.50, the step-selection peak `g_pref` came back at 0.43, 0.74 and 1.26 (results/r2_synthetic_check.csv). Two causes, separated by rerunning with no GPS error and a fix every 10 m:

1. **The quadratic selection peak is the wrong statistic.** Where the slope is gentler than the preferred gradient, climbers go straight up, which is the steepest option on offer; the fitted selection curve keeps rising there and its peak sits far above the preference (0.30 for an imposed 0.15 even with perfect data).
2. **Measured climb is biased up, and more so as fixes get sparser.** With perfect data, the median climb of bout steps on steep ground read 0.19 for 0.15 and 0.35 for 0.30; with 10 m GPS error and one fix per 100 m of path it read 0.23 and 0.41. Straight lines between fixes cut the corners of switchbacks, so the path looks shorter and steeper than it was. Fix spacing differs by study and so by species, which would bias H2.

A further fault in the check itself was also fixed: the synthetic climbers steered on the smoothed 30 m surface but were scored on raw 10 m 3DEP, and smoothing flattens steep ground, so they climbed more than intended. They now steer on the 10 m surface they are scored on.

**New estimator.** `g_obs` is the median climb of bout steps whose 20 alternatives include a climb of 0.6 or more (the animal had a steep option). **Calibration:** synthetic climbers are run on the Olympic Mountains 3DEP surface over a grid of imposed gradients (0.10 to 0.60) and path lengths per fix (10, 30, 100 and 300 m), with 10 m GPS error, heading noise 0.25 rad per 10 m and switchback legs of 40 to 150 m. For each real dataset, its median path length per fix selects (by interpolation in log spacing) the curve from imposed to observed gradient, which is inverted to give the calibrated `g_cal`. The quadratic `g_pref` is still reported, as a secondary number.

**Revised check 1.** On fresh seeds at path-per-fix spacings of 20, 60 and 200 m (between the calibration grid points), `g_cal` must be within 20% of imposed 0.15, 0.30 and 0.50. **Robustness, reported whatever the result:** the same, but with heading noise 0.15 and 0.40 and switchback legs of 20 to 60 m and 100 to 300 m, which the calibration does not know about.

H0 to H4 are unchanged except that they use `g_cal` in place of `g_pref`. H0's band (0.10 to 0.40) applies to `g_cal`. For H1, an interior preference means `g_cal` is below 0.6 with its bootstrap CI below 0.6.

## Amendment 2, 2026-11-04 (before any round 2 result was computed)

- **H4 uses the observed, not calibrated, gradient.** The calibration grid is built for 100 m steps and tortoises are analysed at 50 m. Within one species with one fix schedule, H4 needs only a relative trend, so it regresses log `g_obs` per tortoise on log carapace length with log path-per-fix as a covariate, CI by bootstrap over tortoises. Galapagos volcano slopes rarely reach 60%, so the steep-option threshold for tortoises is 0.3 instead of 0.6. A tortoise enters if it has at least 30 such steps.
- **Path length per fix** is the 75th percentile of fix-to-fix distance, for the calibration grid and the real tracks alike. The median of moves over 30 m, used first, could not tell 10 m from 30 m spacing apart.
- **Robustness of the calibration (reported, not gated):** heading noise 0.15 and 0.40 rad passed (4 of 4). Switchback leg length did not: with 20 to 60 m legs the calibrated gradient came out about twice the truth, and with 100 to 300 m legs it came out low or undefined (results/r2_calibration_check.csv). Leg length cannot be seen in collar data at these fix spacings, so absolute `g_cal` for animals is uncertain by about a factor of two, and species that zigzag at different scales could differ for that reason alone. Hikers, with fixes seconds apart, are much less exposed.
- The secondary sex comparison runs where both sexes are well represented among eligible animals: bobcats (18 female, 24 male; males about 1.6 times heavier), livestock guardian dogs (17 female, 32 male) and pet cats (111 female, 105 male). Moose (15 female, 1 male), elk (all female), bighorn (3 and 2) and wolves (3 and 4, plus 2 unknown) are too thin. Prediction: males prefer gentler climbs. Reported whatever the result. (An earlier draft of this line wrongly said no species had both sexes; it was corrected before any result was computed.)

## Note added after results, 2026-11-04

The rationale above cites a correlation of 0.48 between 30 m terrain and the actual climb of moose steps. Check 3 found that figure came mostly from a flawed diagnostic (step ends placed 50 m from the midpoint regardless of the step's chord, and flat steps included). Measured properly on US steps, 30 m and 10 m terrain agree at r = 0.98 for bobcats, elk and moose, 0.83 for bighorn (results/r2_terrain_check.csv). The hypotheses and methods above are unaffected.
