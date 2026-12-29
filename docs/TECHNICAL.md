# Switchback Law: technical write-up

For a plain-language introduction, start with the [README](../README.md).

**Do big animals zigzag up hills sooner than small ones?**

Climbing costs every animal about the same energy per kilogram per metre of height. Walking on the flat does not: per kilogram, a cat pays several times what an elk pays (Taylor and colleagues, 1972 and 1982). So for a small animal a hill is a small surcharge on an already expensive walk, and for a large animal it is most of the bill. If animals pick their paths to save energy, there should be a gradient beyond which each one stops climbing straight up and starts cutting across the slope, and that gradient should be lower for big animals.

This project tests that on 1.25 million GPS steps from 12 species of mammal, from house cats to moose, on 30 m terrain, with hypotheses and methods written down before any track was scored.

![Tracks on shaded relief, from bobcat to moose](../figures/hero_tracks.png)

## What it finds

- **Most animals do not have a hard climbing ceiling at the scale GPS can see.** At the pre-registered 100 m step scale only two of nine eligible species pass the test for a ceiling: domestic sheep in the Romanian Carpathians (20%, 95% CI 13% to 29%) and elk in Banff (23%, 21% to 24%). The other seven climb their steepest steps at 92% to 100% of what random headings on the same ground would give.
- **Where a ceiling shows up, it does not depend on body size.** At 200 m steps (a pre-registered sensitivity scale) three species pass: bobcat 20%, domestic sheep 19%, elk 19%. A 6 kg cat and a 241 kg deer turn off the fall line at the same gradient. The slope of log ceiling on log mass is -0.02 (95% CI -0.10 to +0.03). The pre-registered prediction was about -0.15. **H2 is not supported.**
- **Ceilings appear only as steps get longer.** At 50 m no species passes (sheep and elk come closest, at 0.915 and 0.910 against the 0.9 gate), at 100 m two do, at 200 m three. Sheep and elk pass at both 100 and 200 m and bobcats join at 200 m, all with ceilings of 19% to 23%. Short steps carry more GPS heading noise, which pulls every curve toward random headings.
- **The ceilings that exist sit far below the energy-saving optimum.** Combining Taylor's flat-ground costs with Minetti's measured cost of human walking on slopes puts the cheapest climbing gradient at 30% to 43% across this mass range. The measured ceilings are about 20%, half that, and flat in mass.
- **Typical climbs avoid the fall line strongly; extreme ones do not.** In an exploratory check that measures climb from the raw elevation difference along each step, the median uphill step of bobcats, wolves, sheep and elk on slopes of 30% and up climbs only 58% to 65% of what a random heading would. Their steepest tenth climbs at 84% to 93%. Cats on suburban hills, baboons, bighorn and moose sit at 92% to 104% even for the median. Avoidance has no trend with mass (Spearman rho -0.23, 9 species).
- **Descent (H3) mostly goes the predicted way but rarely clears the bar.** The fitted downhill ceiling is steeper than the uphill one in 6 of 9 species, but only elk passes the gate downhill.
- **A second pre-registered round did not rescue the size prediction, and showed why GPS cannot settle it yet.** Looking only at climbing bouts, with 10 m US terrain and 9,435 hikr.org hikes as a check with known behaviour, body size still shows no trend (slope +0.02, CI -0.04 to +0.10). But the simulation calibration needed to compare species failed on the hikers, so absolute climbing gradients for animals cannot be trusted. Details in [Round 2](#round-2-climbing-bouts-hikers-and-10-m-terrain).

![How hard each species avoids climbing straight up](../figures/avoidance_by_mass_100m.png)

## The idea in one picture

If the extra cost of a slope per kilogram is the same for every animal, and only the flat-ground cost changes with size, the energy per metre of height gained has a minimum at some path gradient, and that minimum moves to gentler gradients as mass grows. The curves below use Taylor's flat-ground cost and Minetti's human incline cost; the dots are the cheapest gradients. Steeper ground than the dot is cheaper to cross at an angle.

![Why big animals should zigzag sooner](../figures/mechanism.png)

The data say the shape is wrong: the gradients animals avoid are much gentler than this sketch, and do not shift with size.

![Ceiling against body mass at 200 m](../figures/mass_test_200m.png)

## Pre-registration, and what changed before the data were scored

[PREREGISTRATION.md](../PREREGISTRATION.md) was written before any track was downloaded. Two dated amendments followed, both forced by the synthetic known-answer checks and both made before any real track was scored:

1. The pre-registered estimator (a hinge fitted to the 75th percentile of climbing gradient) missed imposed ceilings by up to 22%, and the miss grew with path tortuosity, which differs by species. It moved to the 90th percentile.
2. That still failed on a new seed, because GPS error turns steps by a roughly constant angle, which inflates climbing gradient on steep ground. The fit moved to angle space with a fitted noise term (bounded at 20 degrees). Chasing this turned up three more faults, all fixed before any real scoring: climbing gradient is now height gained per metre walked, so switchbacks finer than a step count; the null keeps each step's own location, slope and straightness and randomises only direction (the pre-registered null compared steps with neighbouring ground, which is steeper on average when steps are binned by slope); and a ceiling must clear an explicit gate, used/null below 0.9 beyond the knee.

On the final synthetic grid (three ceilings and none, GPS error 5 and 15 m, two levels of tortuosity, two seeds) 28 of 32 cases pass, every free walker shows no ceiling, and the 4 failures are all at 15 m error with the most tortuous paths, where ceilings read low. That bias is against H2.

## Round 2: climbing bouts, hikers and 10 m terrain

Round 1 left four ways a null could be wrong: no real-world positive control, steps pooled whether or not the animal was trying to climb, a statistic that used only the steepest tenth of steps, and coarse terrain. [PREREGISTRATION_ROUND2.md](../PREREGISTRATION_ROUND2.md) addressed all four before any round 2 code touched real data, then took two dated amendments when its own checks failed.

**What changed.** Only steps inside climbing bouts count (runs that gain at least 50 m, found from the elevation profile, never from gradient). Each bout step is compared with 20 random-direction steps from the same start. Terrain is USGS 3DEP 10 m inside the United States. Hikers from hikr.org, each hike graded T1 (marked path) to T6 (pathless alpine), are the check with known behaviour. Galapagos tortoises (carapace 89 to 151 cm) give a test within one species, and bobcats, guardian dogs and cats a test between sexes.

**The estimator had to change twice before the real data.** The registered step-selection peak overshot synthetic climbers by 2.5 to 3 times: where the slope is gentle a climber goes straight up, the steepest option, and the fitted curve keeps rising. Measured climb itself also reads high, more so as fixes get sparser, because straight lines between fixes cut the corners of switchbacks. The replacement is the median climb of bout steps that had a steeper option, translated to a preferred gradient by a simulation calibration at each dataset's own fix spacing. That passed 11 of 11 synthetic checks and was robust to heading noise, but not to switchback leg length: with 20 to 60 m legs it reads about twice the truth, with 100 to 300 m legs it reads low.

**Results.**

- **H0, the hiker check, fails as registered.** Hikers on T1 to T3 routes climb a median 15% (CI 14.6% to 15.2%) on steps where a steeper line was open to them. That is below anything the simulated climbers produce at the hikers' fix spacing even at a true 10%, so the calibration cannot translate it. The calibration's behavioural assumptions, not the hikers, are wrong; the hikr tracks were also simplified by their publisher before release, which the calibration does not model either. By the rule written in advance, the calibrated animal gradients are therefore not interpretable.
- **The raw measure does pass a sanity check (exploratory).** Hikers' climb rises steadily with route grade, from 11% on T1 to 14%, 16%, 18%, 19% and 24% on T6, where routes leave the trail and go more directly up. The secondary step-selection peak puts graded-trail hikers at 12% to 15%, close to typical mountain trail grades.
- **H2 is not supported again.** Among the three species whose observed climb fell inside the calibrated range (cat, bighorn, moose), the slope of log gradient on log mass is +0.02 (CI -0.04 to +0.10).
- **H4 cannot be tested.** Only 3 tortoises had enough steep climbing steps at hourly fixes.
- **Sexes (secondary).** Male cats prefer a gentler gradient than females (30% against 37%), but the interval spans zero (-22 to +7 points); bobcat and dog comparisons are undefined.
- **Better terrain barely mattered.** On US steps, climb from 30 m and 10 m terrain agrees at r = 0.98 for bobcats, elk and moose (0.83 for bighorn on cliffy ground). Round 1's motivating figure of 0.48 came mostly from a flawed diagnostic of mine, which placed step ends 50 m from the midpoint whatever the step's real chord and included flat steps.

![Round 2: hikers by route grade, animals by mass](../figures/round2.png)

**What this means.** The size prediction has now failed under two designs. But round 2 also shows that GPS collars at minutes-apart fixes cannot measure a preferred climbing gradient without knowing how finely an animal zigzags, which the fixes themselves hide. The way forward is a direct measurement of zigzag scale: fixes every few seconds on a few animals, or trail mapping in the field, to calibrate against.

## Method

1. **Tracks.** 28 track files from the Movebank Data Repository in or near steep terrain (see [DATA.md](../DATA.md)). Each animal whose median fix interval is over 30 minutes is dropped, which removes most ungulate and large-carnivore studies (fixes every 1 to 4 hours), the Galapagos tortoises and all pronghorn, cougars, coyotes, horses and caribou.
2. **Steps.** Fixes closer than 30 m to the last kept fix are dropped (GPS jitter at rest), tracks break at gaps over three times the median interval, and each track is resampled to equal steps of 100 m of path (50 m and 200 m as checks).
3. **Terrain.** Copernicus GLO-30, smoothed with a 50 m Gaussian, read straight from the public bucket. Each step gets the slope `s` at its midpoint and a climbing gradient `e = s cos(theta) x straightness`, where `theta` is the angle between the step and straight uphill.
4. **Ceiling.** Per 5% slope bin, the 10th percentile of the angle between uphill steps and straight uphill is fitted with `max(theta0, arccos(min(1, g/s)) - delta)`. A ceiling counts if the knee lies inside the data with three bins beyond it and, there, the 90th percentile of used climb is below 0.9 of the null's. Confidence intervals bootstrap individuals.
5. **H2.** OLS of log ceiling on log mass across species with a ceiling, bootstrap over species and individuals.

## Limits

- **The noise term sits on its bound for almost every real species.** Real tracks scatter in heading more than the noisiest synthetic walker. Straight-line interpolation between fixes minutes apart is the likely cause; round 2 found that 30 m and 10 m terrain agree closely (r = 0.98), so the DEM is not. Both pull every species toward the null, which may hide ceilings rather than create them.
- **Fix interval rules out most large animals.** The mass range that survives (3 to 462 kg) is set by which studies log fixes every 30 minutes or faster, and species sit in very different landscapes (New Zealand suburbs, Carpathian pasture, Rocky Mountain valleys).
- **Animals go where they need to go.** Ridges, trails, roads and valleys channel movement for reasons other than climbing cost. The null keeps each step's location, so it controls for where an animal is but not for why it was heading that way.
- **One study per species, mostly.** Species and study are confounded; the cat result is about pet cats in New Zealand suburbs, the elk result about elk in Banff.
- **The physics curve is a sketch.** Minetti's incline cost is for humans; no comparable measurements exist across body sizes.

## Run it

```bash
pip install -r requirements.txt
python src/catalog.py            # list candidate studies and file sizes
python src/download_tracks.py    # download and reduce, one study at a time
python tests/test_synthetic.py   # known-answer checks on synthetic walkers
python src/make_steps.py 100 200 50
python src/analyze.py 100 up
python src/analyze.py 200 up
python src/analyze.py 50 up
python src/analyze.py 100 down
python src/explore_raw.py 100m   # exploratory raw-elevation check
python src/figures.py 100m && python src/figures.py 200m
python src/hero.py "Bobcat" "Domestic sheep" "Livestock guardian dog" "Elk" "Moose"

# round 2 (hikr data: kaggle datasets download roccoli/gpx-hike-tracks -p data/raw/hikr --unzip)
python tests/test_r2_bouts.py
python src/calibrate_r2.py
python tests/test_calibration_r2.py
python src/make_r2.py animals tortoises hikers
python src/spacing_r2.py
python src/analyze_r2.py
python src/terrain_check.py
```

Downloads are about 1.2 GB transient (each raw file is deleted after reduction) and 180 MB kept; terrain is streamed and never stored.

## References

- Taylor, C. R., Caldwell, S. L. and Rowntree, V. J. (1972). Running up and down hills: some consequences of size. *Science* 178, 1096-1097.
- Taylor, C. R., Heglund, N. C. and Maloiy, G. M. O. (1982). Energetics and mechanics of terrestrial locomotion. *J. Exp. Biol.* 97, 1-21.
- Minetti, A. E. et al. (2002). Energy cost of walking and running at extreme uphill and downhill slopes. *J. Appl. Physiol.* 93, 1039-1046.
- Carnahan, A. M. et al. (2021). Quantifying energetic costs and defining energy landscapes experienced by grizzly bears. *J. Exp. Biol.* 224, jeb241083.
- Berti et al. (2025). Energy landscapes direct the movement preferences of elephants. *J. Anim. Ecol.*
- Jones, K. E. et al. (2009). PanTHERIA. *Ecology* 90, 2648.
