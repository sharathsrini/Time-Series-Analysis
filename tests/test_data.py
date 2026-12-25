"""The data files are what they say they are."""
import datetime
import importlib.util
import pathlib

import numpy as np
import pytest
import statsmodels.api as sm

from lazyforecast import SERIES, load, simulate

ROOT = pathlib.Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("name", SERIES)
def test_every_week_is_there(name):
    dates, y = load(name)
    days = [datetime.date.fromisoformat(d) for d in dates]
    assert {(b - a).days for a, b in zip(days, days[1:])} == {7}
    assert np.isfinite(y).all() and len(y) >= 208


def test_co2_is_the_statsmodels_series():
    dates, y = load("co2")
    theirs = sm.datasets.co2.load_pandas().data["co2"].loc[dates[0]:]
    assert not theirs.isna().any()
    assert np.allclose(theirs.to_numpy(), y)


def test_simulated_series_is_truth_plus_noise():
    noise = np.concatenate([np.subtract(*simulate(s)) for s in range(300)])
    assert noise.mean() == pytest.approx(0, abs=1)
    assert noise.std() == pytest.approx(40, rel=0.02)
    calm, jumped = simulate(4)[1], simulate(4, jump_at=60, jump=-200)[1]
    assert np.allclose((jumped - calm)[:60], 0) and np.allclose((jumped - calm)[60:], -200)


def test_page_data_is_up_to_date():
    path = ROOT / "examples" / "export_playground.py"
    spec = importlib.util.spec_from_file_location("export_playground", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert (ROOT / "playground" / "data.js").read_text(encoding="utf-8") == module.text()
