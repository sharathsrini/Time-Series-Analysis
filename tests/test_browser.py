"""The page's modules, run in Node, against the Python code."""
import json
import pathlib
import subprocess

import numpy as np
import pytest

from lazyforecast import MODELS, SERIES, load, simulate
from lazyforecast import holtwinters as hw

HERE = pathlib.Path(__file__).resolve().parent
SEEDS = list(range(1, 41))


def windows():
    out = []
    for name in SERIES:
        y = load(name)[1]
        out += [y[at:at + 104] for at in np.linspace(0, len(y) - 112, 12).astype(int)]
    out += [simulate(s, jump_at=80, jump=j)[0][:104] for s in range(6) for j in (0, -200)]
    return out


@pytest.fixture(scope="module")
def page():
    job = {"windows": [w.tolist() for w in windows()], "seeds": SEEDS}
    done = subprocess.run(["node", HERE / "browser.mjs"], input=json.dumps(job), capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


def test_forecasts_match(page):
    for y, theirs in zip(windows(), page["windows"], strict=True):
        for name, model in MODELS.items():
            ours = model(y, 60, 52)
            for part in ("mean", "low", "high"):
                assert np.allclose(theirs[name][part], getattr(ours, part), rtol=1e-9), name
        fit = hw.fit(y.tolist(), 52)
        for key in ("alpha", "beta", "gamma", "sse", "sigma", "level", "slope"):
            assert theirs["fit"][key] == pytest.approx(fit[key], rel=1e-7, abs=1e-9), key


def mulberry32(seed):
    a, mask = seed, 0xFFFFFFFF
    while True:
        a = (a + 0x6D2B79F5) & mask
        t = ((a ^ (a >> 15)) * (1 | a)) & mask
        t = ((t + (((t ^ (t >> 7)) * (61 | t)) & mask)) & mask) ^ t
        yield ((t ^ (t >> 14)) & mask) / 2**32


def test_random_numbers_match(page):
    for seed, got in zip(SEEDS, page["random"]):
        source = mulberry32(seed)
        assert got == [next(source) for _ in range(3)]


def test_every_game_is_fair(page):
    for rounds in page["games"]:
        assert sorted(r["key"] for r in rounds) == ["births", "calm", "co2", "jump", "seattle"]
        assert [r["key"] for r in rounds if not r["counts"]] == ["jump"]
        for r in rounds:
            assert (len(r["past"]), len(r["truth"])) == (104, 8)
            assert r["lazy"] == r["past"][52:60], "lazy is the same weeks one year ago"
            assert np.allclose(r["hw"], MODELS["Holt-Winters"](r["past"], 8, 52).mean, rtol=1e-9), "the page's model saw only the past"
            if r["key"] in SERIES:
                y = load(r["key"])[1].tolist()
                assert any(y[i:i + 112] == r["past"] + r["truth"] for i in range(len(y) - 111)), "real weeks, unchanged"


def test_the_change_is_after_the_forecast_date_and_admitted(page):
    for rounds in page["games"]:
        r = next(r for r in rounds if r["key"] == "jump")
        assert 2 <= r["jump"]["week"] <= 5 and 150 <= abs(r["jump"]["size"]) <= 250
        assert "Nobody could see it coming" in r["line"] and f"In week {r['jump']['week']} " in r["line"]


def test_scores_by_hand(page):
    for rounds, tally in zip(page["games"], page["tallies"]):
        for r in rounds:
            error = r["result"]["error"]
            assert error["you"] == pytest.approx(1)  # the test draws truth + 1
            assert error["lazy"] == pytest.approx(np.abs(np.subtract(r["truth"], r["lazy"])).mean())
            assert error["hw"] == pytest.approx(np.abs(np.subtract(r["truth"], r["hw"])).mean())
            assert r["result"]["winner"] == min(error, key=error.get)
            assert r["result"]["beatLazy"] == (error["you"] < error["lazy"])
        assert tally["counted"] == 4 and tally["wins"]["you"] == tally["youBeatLazy"] == 4  # a perfect player
    assert page["refused"] == "draw all eight weeks first"
