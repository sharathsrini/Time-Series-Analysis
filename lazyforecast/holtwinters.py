"""Additive Holt-Winters, written from the equations.

One step, with level l, slope b and one seasonal offset s per week of the year:

    forecast   f = l + b + s_old
    error      e = y - f
    level      l = l + b + alpha * e
    slope      b = b + alpha * beta * e
    season     s = s_old + gamma * e

This is the error-correction form. It is the same arithmetic as the usual
"component" form with alpha, beta* and gamma, which is what statsmodels uses.

playground/forecast.js does the same operations in the same order, so the two
agree to rounding error. Keep them in step.
"""
import math

import numpy as np

GRID = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)
ROUNDS = 12


def initial_states(y, m):
    """Level, slope and season just before y[0], from the first two seasons.

    For two seasons of data this is exactly the least-squares fit of a straight
    line plus one offset per week.
    """
    if len(y) < 2 * m:
        raise ValueError(f"need two full seasons ({2 * m} points), got {len(y)}")
    first = second = 0.0
    for i in range(m):
        first += y[i]
        second += y[i + m]
    slope = (second / m - first / m) / m
    level = (first + second) / (2 * m) - slope * (m + 0.5)
    season = [
        ((y[i] - level - slope * (i + 1)) + (y[i + m] - level - slope * (i + m + 1))) / 2
        for i in range(m)
    ]
    return level, slope, season


def run(y, m, alpha, beta, gamma, states=None):
    """Filter y once. alpha, beta and gamma may be numbers or equal-length arrays.

    Returns (sum of squared one-step errors, level, slope, season).
    """
    alpha, beta, gamma = (np.atleast_1d(np.asarray(v, float)) for v in (alpha, beta, gamma))
    level0, slope0, season0 = states if states is not None else initial_states(y, m)
    level = np.full(alpha.shape, float(level0))
    slope = np.full(alpha.shape, float(slope0))
    season = np.repeat(np.asarray(season0, float)[:, None], alpha.size, axis=1)
    sse = np.zeros(alpha.shape)
    for t, value in enumerate(y):
        k = t % m
        error = value - (level + slope + season[k])
        level = level + slope + alpha * error
        slope = slope + alpha * beta * error
        season[k] = season[k] + gamma * error
        sse = sse + error * error
    return sse, level, slope, season


def fit(y, m):
    """Pick alpha, beta and gamma by least squares: a coarse grid, then zoom in.

    gamma is kept at or below 1 - alpha, the usual admissible range.
    """
    states = initial_states(y, m)
    points = [(a, b, g) for a in GRID for b in GRID for g in GRID]
    best, best_sse, step = None, math.inf, GRID[1]
    for round_ in range(ROUNDS + 1):
        grid = np.array(points)
        a, b, share = grid[:, 0], grid[:, 1], grid[:, 2]
        sse = run(y, m, a, b, share * (1 - a), states)[0]
        i = int(np.argmin(sse))
        if sse[i] < best_sse:
            best, best_sse = points[i], float(sse[i])
        step /= 2
        near = [[min(1.0, max(0.0, v + d * step)) for d in (-2, -1, 0, 1, 2)] for v in best]
        points = [(a, b, g) for a in near[0] for b in near[1] for g in near[2]]
    alpha, beta, share = best
    gamma = share * (1 - alpha)
    sse, level, slope, season = run(y, m, alpha, beta, gamma, states)
    # The fit spends one degree of freedom on the level, one on the slope,
    # m - 1 on the season and three on alpha, beta and gamma.
    free = len(y) - (m + 4)
    return {
        "alpha": alpha, "beta": beta, "gamma": gamma, "sse": float(sse[0]),
        "sigma": math.sqrt(float(sse[0]) / free) if free > 0 else math.nan,
        "level": float(level[0]), "slope": float(slope[0]), "season": season[:, 0], "n": len(y),
    }


def predict(state, horizon, m):
    return np.array([
        state["level"] + h * state["slope"] + state["season"][(state["n"] + h - 1) % m]
        for h in range(1, horizon + 1)
    ])


def spread(state, horizon, m):
    """Standard deviation of the h-step error if the model were exactly right."""
    out, total = [], 1.0
    for h in range(1, horizon + 1):
        out.append(state["sigma"] * math.sqrt(total))
        c = state["alpha"] * (1 + h * state["beta"]) + (state["gamma"] if h % m == 0 else 0.0)
        total += c * c
    return np.array(out)
