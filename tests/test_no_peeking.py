"""Fails if any model can see data from the forecast date onwards."""
import numpy as np
import pytest

from lazyforecast import MODELS, SERIES, load, rolling
from lazyforecast.models import Forecast


@pytest.mark.parametrize("name", SERIES)
@pytest.mark.parametrize("model", MODELS)
def test_changing_the_future_changes_nothing(name, model):
    y = load(name)[1]
    for origin in np.linspace(104, len(y) - 8, 6).astype(int):
        spoiled = y.copy()
        spoiled[origin:] = 1e9 * np.random.default_rng(origin).normal(size=len(y) - origin)
        # The start date at `origin` is the first row when the series is cut there.
        a = rolling(y[origin - 104:], MODELS[model], step=10**6)
        b = rolling(spoiled[origin - 104:], MODELS[model], step=10**6)
        for part in ("mean", "low", "high"):
            assert np.array_equal(getattr(a, part), getattr(b, part))
        # The same start date reached in the middle of a longer rolling test.
        start = max(0, origin - 106)
        c = rolling(spoiled[start:origin + 12], MODELS[model])
        row = list(c.origins).index(origin - start)
        assert np.array_equal(c.mean[row], a.mean[0])


def test_each_model_gets_exactly_the_window_before_the_date():
    y, seen = np.arange(200.0), []

    def spy(history, horizon, m):
        seen.append((history[0], history[-1], len(history)))
        return Forecast(*[np.zeros(horizon)] * 3)

    r = rolling(y, spy)
    assert seen == [(o - 104, o - 1, 104) for o in r.origins]
    assert r.truth[0].tolist() == list(range(104, 112))
    assert r.origins[-1] + 8 == len(y)


def test_a_cheat_cannot_reach_the_full_series():
    """A numpy slice remembers the array it was cut from. A model must not get one."""
    y = np.arange(200.0)

    def cheat(history, horizon, m):
        full = history if history.base is None else history.base
        at = np.flatnonzero(full == history[-1])[0] + 1
        found = full[at:at + horizon]
        answer = found if len(found) == horizon else np.zeros(horizon)
        return Forecast(answer, answer, answer)

    assert np.array_equal(cheat(y[:104], 8, 52).mean, np.arange(104, 112)), "the cheat works on a plain slice"
    assert rolling(y, cheat).mae.min() > 0, "a model read the answer"
