"""Three forecasters with one signature: model(history, horizon, m) -> Forecast.

A model is handed the past and nothing else. It never sees the answer.
"""
import math
from typing import NamedTuple

import numpy as np

from . import holtwinters

Z90 = 1.6448536269514722  # a normal variable is within +/- Z90 sigma 90% of the time


class Forecast(NamedTuple):
    mean: np.ndarray
    low: np.ndarray
    high: np.ndarray


def _with_range(mean, sd):
    return Forecast(mean, mean - Z90 * sd, mean + Z90 * sd)


def naive(history, horizon, m):
    """Every future week equals the last one seen."""
    y = np.asarray(history, float)
    steps = np.diff(y)
    sigma = math.sqrt(float(np.mean(steps ** 2)))
    return _with_range(np.full(horizon, y[-1]), sigma * np.sqrt(np.arange(1, horizon + 1)))


def seasonal_naive(history, horizon, m):
    """The lazy forecast: every future week equals the same week last year."""
    y = np.asarray(history, float)
    n = len(y)
    if n < m:
        raise ValueError(f"need one full season ({m} points), got {n}")
    mean = np.array([y[n - m + (h % m)] for h in range(horizon)])
    gaps = y[m:] - y[:-m]
    sigma = math.sqrt(float(np.mean(gaps ** 2))) if len(gaps) else math.nan
    return _with_range(mean, sigma * np.sqrt(np.arange(horizon) // m + 1))


def holt_winters(history, horizon, m):
    """Level, slope and season, each updated a little after every week."""
    y = [float(v) for v in history]
    state = holtwinters.fit(y, m)
    return _with_range(holtwinters.predict(state, horizon, m), holtwinters.spread(state, horizon, m))


MODELS = {"naive": naive, "seasonal naive": seasonal_naive, "Holt-Winters": holt_winters}
