"""Rolling tests that cannot look into the future.

For every start date the model receives a fresh copy of the weeks before it.
A copy matters: a numpy slice still points at the full array, so a careless
model could follow it (slice.base) and read the answer.
"""
from typing import NamedTuple

import numpy as np


class Rolled(NamedTuple):
    origins: np.ndarray  # index of the first forecast week
    truth: np.ndarray    # one row per origin, one column per week ahead
    mean: np.ndarray
    low: np.ndarray
    high: np.ndarray

    @property
    def mae(self):
        """Mean absolute error of each start date."""
        return np.abs(self.truth - self.mean).mean(axis=1)

    @property
    def covered(self):
        """Whether each truth fell inside its 90% range."""
        return (self.truth >= self.low) & (self.truth <= self.high)


def rolling(y, model, m=52, window=104, horizon=8, step=1):
    """Forecast from every start date that has `window` weeks before it."""
    y = np.asarray(y, float)
    origins = np.arange(window, len(y) - horizon + 1, step)
    if not len(origins):
        raise ValueError(f"series of {len(y)} is too short for {window} + {horizon}")
    made = [model(y[o - window:o].copy(), horizon, m) for o in origins]
    return Rolled(
        origins,
        np.array([y[o:o + horizon] for o in origins]),
        *(np.array([getattr(f, part) for f in made]) for part in ("mean", "low", "high")),
    )
