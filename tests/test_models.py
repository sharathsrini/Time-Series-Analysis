"""Every formula against an answer that does not come from this code."""
import math

import numpy as np
import pytest
from scipy.optimize import differential_evolution
from statsmodels.tsa.exponential_smoothing.ets import ETSModel
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from lazyforecast import SERIES, holt_winters, load, naive, seasonal_naive, simulate
from lazyforecast import holtwinters as hw
from lazyforecast.models import Z90

M = 52


def make_windows():
    for name in SERIES:
        y = load(name)[1]
        for at in np.linspace(0, len(y) - 112, 3).astype(int):
            yield pytest.param(y[at:at + 104], id=f"{name}-{at}")
    yield pytest.param(simulate(5)[0][:104], id="simulated")


WINDOWS = list(make_windows())


def statsmodels_model(y, m, states):
    level, slope, season = states
    return ExponentialSmoothing(y, trend="add", seasonal="add", seasonal_periods=m, initialization_method="known",
                                initial_level=level, initial_trend=slope, initial_seasonal=season)


# ---- naive and lazy, by hand ----

def test_naive_by_hand():
    f = naive([1, 2, 4, 7], 3, 2)  # steps 1, 2, 3
    assert f.mean.tolist() == [7, 7, 7]
    sigma = math.sqrt((1 + 4 + 9) / 3)
    assert np.allclose(f.high - f.mean, Z90 * sigma * np.sqrt([1, 2, 3]))
    assert np.allclose(f.mean - f.low, f.high - f.mean)


def test_lazy_by_hand():
    f = seasonal_naive([1, 2, 3, 5, 7, 9], 7, 3)  # year on year: 4, 5, 6
    assert f.mean.tolist() == [5, 7, 9, 5, 7, 9, 5]
    sigma = math.sqrt((16 + 25 + 36) / 3)
    assert np.allclose(f.high - f.mean, Z90 * sigma * np.sqrt([1, 1, 1, 2, 2, 2, 3]))


def test_z_is_the_90_percent_point():
    assert math.erf(Z90 / math.sqrt(2)) == pytest.approx(0.9, abs=1e-12)


# ---- Holt-Winters ----

@pytest.mark.parametrize("y", WINDOWS)
def test_start_is_least_squares(y):
    """Line plus one offset per week, solved by a general least-squares routine."""
    t = np.arange(1, 105)
    X = np.column_stack([t, *[(t - 1) % M == k for k in range(M)]]).astype(float)
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    level, slope, season = hw.initial_states(y, M)
    assert slope == pytest.approx(coef[0], rel=1e-8, abs=1e-10)
    assert np.allclose(level + np.array(season), coef[1:], rtol=1e-9)
    assert sum(season) == pytest.approx(0, abs=1e-6)


@pytest.mark.parametrize("y", WINDOWS)
@pytest.mark.parametrize("a,b,g", [(0.3, 0.1, 0.2), (0.9, 0.5, 0.05), (0.05, 0.9, 0.9), (0.4, 0.0, 0.0)])
def test_same_as_statsmodels_with_fixed_parameters(y, a, b, g):
    states = hw.initial_states(y, M)
    theirs = statsmodels_model(y, M, states).fit(smoothing_level=a, smoothing_trend=b, smoothing_seasonal=g, optimized=False)
    sse, level, slope, season = hw.run(y, M, a, b, g, states)
    assert sse[0] == pytest.approx(theirs.sse, rel=1e-9)
    state = {"level": level[0], "slope": slope[0], "season": season[:, 0], "n": len(y)}
    ours, h = hw.predict(state, 110, M), np.arange(1, 111)
    # statsmodels has two implementations. ETSModel agrees everywhere.
    ets = ETSModel(y, error="add", trend="add", seasonal="add", seasonal_periods=M, initialization_method="known",
                   initial_level=states[0], initial_trend=states[1], initial_seasonal=states[2])
    assert np.allclose(ours, ets.smooth([a, a * b, g]).forecast(110), rtol=1e-9)
    # ExponentialSmoothing (0.15.0) skips the last seasonal update at exactly one, two, ...
    # seasons ahead, so those distances are left out. This project forecasts 8 weeks ahead.
    keep = h % M != 0
    assert np.allclose(ours[keep], theirs.forecast(110)[keep], rtol=1e-9)


@pytest.mark.parametrize("y", WINDOWS)
def test_fit_is_as_good_as_statsmodels(y):
    states = hw.initial_states(y, M)
    theirs = statsmodels_model(y, M, states).fit(optimized=True)
    assert hw.fit(y, M)["sse"] <= theirs.sse * 1.0005


@pytest.mark.parametrize("y", WINDOWS)
def test_fit_against_a_global_search(y):
    states = hw.initial_states(y, M)

    def sse(p):
        a, b, share = p
        return hw.run(y, M, a, b, share * (1 - a), states)[0]

    best = differential_evolution(sse, [(0, 1)] * 3, seed=0, popsize=20, maxiter=60, tol=1e-8, vectorized=True, updating="deferred")
    assert hw.fit(y, M)["sse"] <= best.fun * 1.005


def test_exact_on_a_series_without_noise():
    y, truth = simulate(1, noise=0)
    f = holt_winters(y[:104], 8, M)
    assert np.allclose(f.mean, truth[104:], rtol=1e-9)


@pytest.mark.parametrize("a,b,g", [(0.3, 0.1, 0.2), (0.8, 0.4, 0.1)])
def test_range_against_the_state_space_formula_and_simulation(a, b, g):
    m, horizon = 4, 10
    state = {"alpha": a, "beta": b, "gamma": g, "sigma": 2.0}
    ours = hw.spread(state, horizon, m)
    # Closed form: variance = sigma^2 (1 + sum of (w F^(j-1) k)^2), states (level, slope, s_t, ..., s_t-3).
    F = np.zeros((m + 2, m + 2))
    F[0, :2] = 1; F[1, 1] = 1; F[2, m + 1] = 1
    for i in range(3, m + 2):
        F[i, i - 1] = 1
    w = np.zeros(m + 2); w[[0, 1, m + 1]] = 1
    k = np.zeros(m + 2); k[:3] = a, a * b, g
    c = [w @ np.linalg.matrix_power(F, j - 1) @ k for j in range(1, horizon)]
    assert np.allclose(ours, 2.0 * np.sqrt(1 + np.cumsum([0, *np.square(c)])))
    # Brute force: run 200,000 futures.
    rng = np.random.default_rng(0)
    n = 200_000
    level, slope, season, got = np.zeros(n), np.zeros(n), np.zeros((m, n)), []
    for h in range(horizon):
        y = level + slope + season[h % m] + rng.normal(0, 2.0, n)
        e = y - (level + slope + season[h % m])
        level, slope = level + slope + a * e, slope + a * b * e
        season[h % m] += g * e
        got.append(y.std())
    assert np.allclose(ours, got, rtol=0.01)


def test_noise_estimate_is_unbiased():
    """On two years the start uses 53 degrees of freedom. The estimate must allow for that."""
    y = np.array([simulate(s)[0][:104] for s in range(400)])
    sse = np.array([hw.run(row, M, 0, 0, 0)[0][0] for row in y])
    assert math.sqrt(sse.mean() / (104 - 53)) == pytest.approx(40, rel=0.02)


def test_one_drop_a_year_ago_becomes_a_second_drop():
    y, truth = simulate(3, jump_at=52, jump=-200, noise=0)
    assert hw.fit(y[:104], M)["sse"] == pytest.approx(0, abs=1e-12)
    assert np.allclose(holt_winters(y[:104], 8, M).mean - truth[104:], -200)
    assert np.allclose(seasonal_naive(y[:104], 8, M).mean - truth[104:], -52)  # only the slope is missing


def test_too_little_history_is_refused():
    with pytest.raises(ValueError, match="two full seasons"):
        holt_winters(np.arange(103.0), 8, M)
    with pytest.raises(ValueError, match="one full season"):
        seasonal_naive(np.arange(51.0), 8, M)
