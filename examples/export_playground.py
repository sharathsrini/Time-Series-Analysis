"""Writes playground/data.js: the real series and 24 + 24 simulated ones.

    python examples/export_playground.py

Simulated rounds use seeds 1000-1023 (calm) and 2000-2023 (sudden change).
The week, direction and size of each change are drawn from the seed.
"""
import json
import math
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lazyforecast import SERIES, load, simulate  # noqa: E402
from lazyforecast.datasets import NOISE  # noqa: E402

DIGITS = {"co2": 1, "births": 0, "seattle": 1}
UNITS = {"co2": "ppm", "births": "births", "seattle": "°C"}


def rounded(values):
    return [round(float(v), 1) for v in values]


def jump_round(seed):
    rng = np.random.default_rng([seed, 1])
    week = int(rng.integers(2, 6))  # weeks 2 to 5 of the 8 to forecast
    size = float(rng.choice([-1, 1]) * rng.integers(150, 251))
    values, _ = simulate(seed, jump_at=104 + week - 1, jump=size)
    return {"values": rounded(values), "jump": {"week": week, "size": size}}


def build():
    real = {}
    for key, (title, _) in SERIES.items():
        dates, values = load(key)
        real[key] = {"title": title, "unit": UNITS[key], "digits": DIGITS[key], "start": dates[0],
                     "values": [float(v) for v in values]}
    return {"real": real, "simulated": {
        "title": "Visitors to a made-up museum", "unit": "visitors", "digits": 0,
        "floor": NOISE * math.sqrt(2 / math.pi),  # mean absolute value of the noise
        "calm": [{"values": rounded(simulate(s)[0])} for s in range(1000, 1024)],
        "jump": [jump_round(s) for s in range(2000, 2024)],
    }}


def text():
    return ("// Written by examples/export_playground.py. Do not edit by hand.\n"
            "// Sources and licences: data/README.md in the repository.\n"
            "export default " + json.dumps(build(), ensure_ascii=False, separators=(",", ":")) + ";\n")


if __name__ == "__main__":
    out = ROOT / "playground" / "data.js"
    out.write_text(text(), encoding="utf-8")
    print(out.relative_to(ROOT), len(out.read_bytes()), "bytes")
