# Data

Weekly values, one row per week. `week` is the first day of the week, except for CO2, where it is the date given by the source. `prepare.py` rebuilds all three files. No missing value was filled in.

| File | What | Source | Terms |
|---|---|---|---|
| `co2_weekly.csv` | CO2 in the air at Mauna Loa, ppm, 1985–2001 | C.D. Keeling and T.P. Whorf (2004), Carbon Dioxide Information Analysis Center, Oak Ridge National Laboratory. Copied from `statsmodels.datasets.co2`. | Marked "This is public domain" in statsmodels |
| `births_weekly.csv` | Births in the United States per week, 2000–2014 | US Social Security Administration, daily counts. Copied from the npm package `@stdlib/datasets-ssa-us-births-2000-2014` 0.2.3 and added up by week. | Data under PDDL 1.0, contents under CC0 1.0, as stated by the package |
| `seattle_weekly.csv` | Daily high temperature in Seattle, °C, weekly mean, 2012–2015 | NOAA National Climatic Data Center. Copied from the npm package `vega-datasets` 3.3.1 and averaged by week. | Marked "U.S. Government Dataset", public domain, in the package |

- CO2 starts after the last gap in the source, so every week was measured.
- The weekly files are 52 weeks to a "year". A real year is one or two days longer, so holidays slide slowly against the copy of last year. That is part of the lazy forecast's error.

The museum series is simulated by `lazyforecast.simulate`: a straight line, two sine waves and normal noise, all from a seed.
