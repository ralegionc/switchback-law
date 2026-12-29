# Do big animals zigzag up hills?

If you walk up a steep slope, you don't go straight up. You go in zigzags. It's longer, but easier.

For large animals this should matter even more. For every kilogram, walking on the flat costs a cat much more energy than an elk, but climbing costs both the same. So for an elk, a hill makes a big difference. **My prediction: the heavier the animal, the sooner it zigzags. The data didn't agree.**

![The paths of five animals through the hills](figures/hero_tracks.png)

## The data

Researchers put GPS collars on animals and share the tracks. I took 1.25 million steps from 12 kinds, from house cats to moose. I laid these over height maps.

## How do you see a zigzag?

For every step, I know two things: how steep is the **ground**, and how steep was the **path**? If the ground gets steeper but the path doesn't, the animal is cutting across.

At some point the path should stop getting steeper. I call that the **ceiling**.

**Compared with what?** Even an animal walking at random rarely goes straight up. So for every real step, I also calculate one in a random direction from the same place. Only if the animals climb *less* than chance is it a zigzag.

## What I found

**Most show no clear ceiling.** Only three of nine did, and only when I looked at longer steps: bobcat, sheep and elk.

**And for those three it's the same:** a slope of about 20%. A bobcat weighs 6 kg and an elk 241 kg. Yet both turn at the same point. So size doesn't matter here.

![Body weight and ceiling](figures/mass_test_200m.png)

**The energy formula doesn't fit either.** By that calculation, slopes of 30% to 43% would be the cheapest. The animals turn much sooner. Maybe because of loose stones, or because they want to keep an eye out. I don't know.

## The second try

I improved the method and tested it on 9,435 hikes by people, because we know more about how *they* walk. **The method failed that test.** The slopes it gave weren't right.

That's disappointing, but useful. It means that GPS collars with one point every few minutes are too rough for this question. The zigzags are smaller than the gaps between the points. I'd rather know that than believe a wrong result.

## Try it yourself

```bash
git clone https://github.com/ralegionc/switchback-law
cd switchback-law
pip install -r requirements.txt
python tests/test_synthetic.py
```

This tests the method on invented animals whose ceiling I know. The steps for the full study are in the technical write-up. It downloads about 1.2 GB.

And on your next hike, watch the narrow paths that animals have made. Do they go straight up?

## What it can't tell you

- **"Not visible" isn't "not there".** Small zigzags disappear between two GPS points.
- **Twelve kinds isn't many,** and they live in very different landscapes.
- **Animals don't only save energy.** They also eat, hide and follow each other.

## Finding your way around the code

| File | What it does |
|---|---|
| `src/download_tracks.py` | Gets the tracks |
| `src/dem.py` | Gets the height maps |
| `src/steps.py` | Works out how steep each step was |
| `src/ceiling.py` | Looks for the ceiling |
| `src/synthetic.py` | Invents animals for testing |

Start with `synthetic.py`.

## Want the details?

The [technical write-up](docs/TECHNICAL.md) has both rounds, and [PREREGISTRATION.md](PREREGISTRATION.md) has the predictions.
