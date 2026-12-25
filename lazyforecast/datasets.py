"""Weekly series. Sources and licences are in data/README.md."""
import csv
import pathlib

import numpy as np

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"

SERIES = {
    "co2": ("CO2 at Mauna Loa", "ppm"),
    "births": ("US births", "births per week"),
    "seattle": ("Seattle daily high", "°C, weekly mean"),
}


def load(name):
    """Return (dates, values). Each date is the first day of its week."""
    with open(DATA / f"{name}_weekly.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    return [r["week"] for r in rows], np.array([float(r["value"]) for r in rows])


# The simulated museum. These numbers are the truth, so a model can be scored
# against the best forecast anyone could have made.
LEVEL, SLOPE, SEASON, NOISE = 1000.0, 1.0, (120.0, 40.0), 40.0


def simulate(seed, n=112, m=52, jump_at=None, jump=0.0, noise=NOISE):
    """Weekly visitors to a made-up museum.

    A straight line, two sine waves and independent normal noise. The phase of
    the waves is drawn from the seed. Returns (values, truth without noise).
    """
    rng = np.random.default_rng(seed)
    t = np.arange(n)
    phase = rng.uniform(0, 2 * np.pi, 2)
    truth = LEVEL + SLOPE * t
    for k, size in enumerate(SEASON):
        truth = truth + size * np.sin(2 * np.pi * (k + 1) * t / m + phase[k])
    if jump_at is not None:
        truth = truth + jump * (t >= jump_at)
    return truth + rng.normal(0, noise, n), truth
