# Can you beat the lazy forecast?

[![Drawing eight weeks by hand, then the truth, last year's copy and Holt-Winters appear](assets/play.gif)](https://sharathsrini.github.io/forecast/)

**[Play it: sharathsrini.github.io/forecast](https://sharathsrini.github.io/forecast/)**

You see two years of a series. You draw the next eight weeks. Then the truth appears, next to a copy of last year and a classic model called Holt-Winters.

Most forecasting tutorials end with a complicated model. Ask a simpler question first: does it beat copying last year? The first version of this repository is a good example. It tried five models after the naive guess, and three of the five models did worse than the guess. Its README never pointed that out.

<!-- summary: written by examples/limits.py -->
Holt-Winters beat the lazy forecast on 98% of start dates for CO2, 78% for Seattle temperature and 58% for US births. Its "90%" ranges held the truth only 76% to 86% of the time.
<!-- end summary -->

## Where it breaks

A model sees 104 weeks and forecasts the next 8, unless a table says otherwise. "Lazy" (seasonal naive) means the same week last year. "Naive" means the last value, repeated. Every number in this section is printed by [`examples/limits.py`](examples/limits.py), and a test fails if this page and the script disagree.

<!-- limits: written by examples/limits.py -->
**1. How often does a model beat the lazy forecast?** Real series: every start date. Simulated: seeds 0–999. A group is a calendar year with at least 20 start dates, or 100 seeds. Neighbouring start dates share most of their weeks, so these runs are not independent.

| Series | Runs | Naive beats lazy | Holt-Winters beats lazy | Holt-Winters, worst to best group | Holt-Winters error ÷ lazy error |
|---|---|---|---|---|---|
| CO2 at Mauna Loa | 745 | 65% | 98% | 81% to 100% | 0.28 (0.14 to 0.60) |
| US births | 671 | 35% | 58% | 23% to 90% | 0.88 (0.39 to 1.81) |
| Seattle daily high | 97 | 23% | 78% | 61% to 92% | 0.82 (0.67 to 1.31) |
| Simulated | 1,000 | 55% | 92% | 88% to 97% | 0.63 (0.42 to 0.94) |

Why it fails: births move up and down from year to year, and two years of history do not show which way the next move goes.

**2. How fast does the error grow?** Mean absolute error at each distance, with the 10th to 90th percentile. Every start date with 52 weeks after it. No random seeds.

| Series | Model | Runs | 1 week ahead | 4 weeks ahead | 8 weeks ahead | 26 weeks ahead | 52 weeks ahead |
|---|---|---|---|---|---|---|---|
| CO2 at Mauna Loa | naive | 701 | 0.42 (0.10 to 0.90) | 1.11 (0.30 to 1.90) | 2.0 (0.70 to 3.3) | 3.8 (0.80 to 6.5) | 1.53 (0.50 to 2.6) |
| CO2 at Mauna Loa | seasonal naive | 701 | 1.59 (0.60 to 2.7) | 1.59 (0.50 to 2.7) | 1.59 (0.50 to 2.7) | 1.58 (0.50 to 2.7) | 1.53 (0.50 to 2.6) |
| CO2 at Mauna Loa | Holt-Winters | 701 | 0.42 (0.05 to 0.87) | 0.45 (0.06 to 0.91) | 0.49 (0.08 to 0.96) | 0.67 (0.08 to 1.36) | 0.89 (0.12 to 1.84) |
| US births | naive | 627 | 1,881 (171 to 4,508) | 2,197 (238 to 5,555) | 3,028 (455 to 6,179) | 4,693 (1,005 to 8,223) | 1,612 (251 to 3,342) |
| US births | seasonal naive | 627 | 1,625 (244 to 3,387) | 1,622 (244 to 3,387) | 1,625 (244 to 3,387) | 1,629 (248 to 3,387) | 1,612 (251 to 3,342) |
| US births | Holt-Winters | 627 | 1,261 (173 to 2,555) | 1,337 (204 to 2,713) | 1,412 (196 to 2,822) | 1,641 (251 to 3,169) | 1,834 (264 to 3,738) |
| Seattle daily high | naive | 53 | 2.6 (0.43 to 6.0) | 3.8 (1.05 to 7.0) | 5.7 (1.00 to 10.0) | 11.5 (3.9 to 18.8) | 2.3 (0.37 to 5.4) |
| Seattle daily high | seasonal naive | 53 | 2.9 (0.43 to 5.5) | 2.7 (0.38 to 5.0) | 2.8 (0.43 to 5.0) | 2.8 (0.38 to 5.8) | 2.3 (0.37 to 5.4) |
| Seattle daily high | Holt-Winters | 53 | 2.2 (0.15 to 4.4) | 2.2 (0.23 to 4.2) | 2.2 (0.23 to 4.3) | 2.2 (0.33 to 4.1) | 1.90 (0.28 to 4.5) |

Why it fails: Holt-Winters carries its last level and slope forward, so an early mistake grows with distance, while the lazy forecast is one year old at every distance. A year ahead on US births, the lazy forecast wins.

**3. What does a sudden level change do?** Simulated series with noise of 40, seeds 0–199, 200 runs per row. Median error, with the 10th to 90th percentile.

| When the level drops by 200 | Naive | Lazy | Holt-Winters | Holt-Winters beats lazy |
|---|---|---|---|---|
| Starts with the forecast | 188 (102 to 289) | 148 (123 to 174) | 200 (173 to 230) | 0% |
| 1 week before | 59 (33 to 116) | 148 (123 to 174) | 193 (167 to 224) | 1% |
| 4 weeks before | 59 (33 to 116) | 148 (123 to 174) | 108 (71 to 169) | 86% |
| 8 weeks before | 59 (33 to 116) | 148 (123 to 174) | 73 (47 to 112) | 100% |
| 26 weeks before | 59 (33 to 116) | 148 (123 to 174) | 41 (26 to 59) | 100% |
| **52 weeks before** | 59 (33 to 116) | 61 (46 to 84) | 200 (170 to 227) | 0% |

Why it fails: no model can see a drop that has not happened, and afterwards Holt-Winters needs weeks of new data to move its level.

**The case we did not expect** is the last row. The drop happened exactly a year before the forecast. The lazy forecast is back to normal, but Holt-Winters is as wrong as when the drop is still to come. With two years of data, one drop a year ago looks the same as a drop that comes every year on that date, so it forecasts a second one. Take the noise away and the fit is perfect, and every forecast is still 200 too low.

**4. Do the 90% ranges hold the truth 90% of the time?** Same runs as table 1. In brackets: worst to best group.

| Series | Runs | naive, truth inside | seasonal naive, truth inside | Holt-Winters, truth inside |
|---|---|---|---|---|
| CO2 at Mauna Loa | 745 | 81% (72% to 88%) | 90% (64% to 100%) | 80% (71% to 90%) |
| US births | 671 | 98% (96% to 100%) | 90% (67% to 100%) | 76% (44% to 92%) |
| Seattle daily high | 97 | 98% (96% to 99%) | 90% (90% to 91%) | 86% (85% to 88%) |
| Simulated | 1,000 | 98% (97% to 98%) | 90% (87% to 92%) | 81% (79% to 84%) |

Why it fails: Holt-Winters has to learn 52 weekly offsets from two examples of each, and its range formula treats those offsets as exact. The simulated series has no surprises in it, and the range is still too narrow. The naive range is too wide on series with noise, because it takes the noise for real movement, and too narrow on CO2, because it knows nothing of the season.

More history helps. Simulated, seeds 0–199. In brackets: worst to best block of 20 seeds.

| Years of history | 2 | 3 | 4 | 6 | 8 |
|---|---|---|---|---|---|
| Truth inside the 90% range | 82% (72% to 89%) | 85% (81% to 88%) | 89% (84% to 95%) | 92% (89% to 95%) | 93% (89% to 95%) |

With six years or more the ranges end up slightly too wide instead.
<!-- end limits -->

## Five questions

[`five_questions.ipynb`](five_questions.ipynb) answers each one with an experiment:

1. How far off is the lazy forecast?
2. When is it enough to repeat last week?
3. Does Holt-Winters earn its keep?
4. How much history does it need?
5. Can one test period fool you?

The last one matters most. If you test on a single period, you can easily crown the wrong model.

## What is in here

| Path | What it is |
|---|---|
| [`lazyforecast/`](lazyforecast) | Naive, seasonal naive, Holt-Winters written from the equations, and rolling tests |
| [`playground/`](playground) | The page: plain HTML and JavaScript modules, no build step |
| [`examples/limits.py`](examples/limits.py) | Produces every number above |
| [`data/`](data) | Three public-domain weekly series, with sources |
| [`tests/`](tests) | Checks against statsmodels, closed forms and brute force |
| [`archive/`](archive) | The original notebook, with credit to the tutorial it follows |

The rolling tests cannot look ahead. For each start date the model gets a copy of the weeks before it, and nothing else. [`tests/test_no_peeking.py`](tests/test_no_peeking.py) replaces the future with nonsense and checks that no forecast changes. It also runs a model that tries to cheat, and checks that it cannot.

## Run it

```bash
git clone https://github.com/sharathsrini/Time-Series-Analysis.git
cd Time-Series-Analysis
python3 -m http.server -d playground      # the page, at http://localhost:8000

pip install -r requirements.txt           # tested with Python 3.13
python examples/limits.py                 # the tables above
python -m pytest -n auto                  # needs Node 20 or newer
```

```python
from lazyforecast import MODELS, load, rolling

dates, births = load("births")
for name, model in MODELS.items():
    result = rolling(births, model)       # two years in, eight weeks out, every start date
    print(name, result.mae.mean(), result.covered.mean())
```

---

By [Sharath Srinivasan](https://github.com/sharathsrini). More at [sharathsrini.github.io](https://sharathsrini.github.io).
