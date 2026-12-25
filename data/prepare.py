"""Rebuilds the three weekly files from their sources.

    pip install statsmodels pandas
    npm install --no-save vega-datasets@3.3.1 @stdlib/datasets-ssa-us-births-2000-2014@0.2.3
    python data/prepare.py node_modules
"""
import csv
import pathlib
import sys

import pandas as pd

HERE = pathlib.Path(__file__).resolve().parent


def write(name, series, digits):
    with open(HERE / f"{name}_weekly.csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["week", "value"])
        for day, value in series.items():
            out.writerow([day.date().isoformat(), f"{value:.{digits}f}"])
    print(name, len(series), series.index[0].date(), series.index[-1].date())


def weeks(daily, how):
    """Blocks of seven days from the first day. A short last block is dropped."""
    n = len(daily) // 7
    blocks = daily.to_numpy(float)[:7 * n].reshape(n, 7)
    return pd.Series(getattr(blocks, how)(axis=1), daily.index[:7 * n:7])


def co2():
    """The longest stretch at the end with no missing week, so nothing is filled in."""
    import statsmodels.api as sm
    series = sm.datasets.co2.load_pandas().data["co2"]
    return series[series.index > series.index[series.isna()][-1]]


def births(modules):
    table = pd.read_csv(modules / "@stdlib/datasets-ssa-us-births-2000-2014/data/data.csv")
    days = pd.to_datetime(table.rename(columns={"date_of_month": "day"})[["year", "month", "day"]])
    daily = pd.Series(table["births"].to_numpy(), days)
    return weeks(daily[daily.index >= "2000-01-02"], "sum")  # start on a Sunday


def seattle(modules):
    table = pd.read_csv(modules / "vega-datasets/data/seattle-weather.csv", parse_dates=["date"])
    return weeks(table.set_index("date")["temp_max"], "mean")


if __name__ == "__main__":
    source = pathlib.Path(sys.argv[1])
    write("co2", co2(), 1)
    write("births", births(source), 0)
    write("seattle", seattle(source), 2)
