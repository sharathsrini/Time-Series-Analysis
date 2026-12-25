"""Where it breaks: every number in the README comes from here.

    python examples/limits.py           print the tables
    python examples/limits.py --write   also put them in README.md
    python examples/limits.py --check   fail if README.md says something else

Setup, unless a table says otherwise: a model sees 104 weeks (two years) and
forecasts the next 8. The error of one start date is the mean absolute error
over those weeks. Real series use every possible start date. Simulated series
use the seeds given in the table. "a to b" is the 10th to 90th percentile.
"""
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lazyforecast import MODELS, SERIES, load, rolling, simulate  # noqa: E402
from lazyforecast.datasets import NOISE  # noqa: E402

README = ROOT / "README.md"
NAMES = {**{k: v[0] for k, v in SERIES.items()}, "simulated": "Simulated"}
SEEDS = 1000        # seeds 0-999 for the calm simulated series
JUMP_SEEDS = 200    # seeds 0-199 for each case with a sudden change
JUMP = -200.0       # five times the noise
BEFORE = (0, 1, 4, 8, 26, 52)
AHEAD = (1, 4, 8, 26, 52)
YEARS = (2, 3, 4, 6, 8)
HW, LAZY = "Holt-Winters", "seasonal naive"


# ---- the runs. Each job is independent, so they share the processor cores. ----

def real_job(name, model, horizon):
    dates, y = load(name)
    r = rolling(y, MODELS[model], horizon=horizon)
    return {"error": np.abs(r.truth - r.mean), "covered": r.covered, "group": [dates[o][:4] for o in r.origins]}


def simulated_job(model, seeds, jump_before=None, years=2):
    n = 52 * years
    error, covered = [], []
    for seed in seeds:
        jump_at = None if jump_before is None else n - jump_before
        y, _ = simulate(seed, n=n + 8, jump_at=jump_at, jump=JUMP)
        r = rolling(y, MODELS[model], window=n)
        error.append(np.abs(r.truth - r.mean)[0])
        covered.append(r.covered[0])
    return {"error": np.array(error), "covered": np.array(covered), "group": [s // 100 for s in seeds]}


def measure():
    jobs = {}
    for model in MODELS:
        for name in SERIES:
            jobs["real", name, model] = (real_job, name, model, 8)
            jobs["far", name, model] = (real_job, name, model, 52)
        for start in range(0, SEEDS, 250):
            jobs["sim", start, model] = (simulated_job, model, range(start, start + 250))
        for before in BEFORE:
            jobs["jump", before, model] = (simulated_job, model, range(JUMP_SEEDS), before)
    for years in YEARS[1:]:
        jobs["years", years, HW] = (simulated_job, HW, range(JUMP_SEEDS), None, years)
    with ProcessPoolExecutor() as pool:
        waiting = {key: pool.submit(*job) for key, job in jobs.items()}
        out = {key: f.result() for key, f in waiting.items()}
    for model in MODELS:  # put the simulated chunks back together
        parts = [out.pop(("sim", s, model)) for s in range(0, SEEDS, 250)]
        out["real", "simulated", model] = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    return out


# ---- turning runs into text ----

def percent(x):
    return f"{100 * x:.0f}%"


def number(x):
    return f"{x:,.0f}" if abs(x) >= 20 else f"{x:.1f}" if abs(x) >= 2 else f"{x:.2f}"


def middle(values, show=number):
    low, mid, high = np.percentile(values, [10, 50, 90])
    return f"{show(mid)} ({show(low)} to {show(high)})"


def by_group(values, groups):
    """Lowest and highest group mean. Groups with fewer than 20 runs are left out."""
    groups = np.asarray(groups)
    means = [np.mean(values[groups == g]) for g in np.unique(groups) if np.sum(groups == g) >= 20]
    return f"{percent(min(means))} to {percent(max(means))}"


def table(head, rows):
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    return "\n".join(lines + ["| " + " | ".join(r) + " |" for r in rows])


def share(values):
    return percent(np.mean(values))


def sections(runs):
    mae = {k: r["error"].mean(axis=1) for k, r in runs.items()}
    names = [*SERIES, "simulated"]
    win = {(n, m): mae["real", n, m] < mae["real", n, LAZY] for n in names for m in MODELS}

    summary = (
        f"Holt-Winters beat the lazy forecast on {share(win['co2', HW])} of start dates for CO2, "
        f"{share(win['seattle', HW])} for Seattle temperature and {share(win['births', HW])} for US births. "
        f"Its \"90%\" ranges held the truth only {share(runs['real', 'births', HW]['covered'])} to "
        f"{share(runs['real', 'seattle', HW]['covered'])} of the time."
    )

    first = table(
        ["Series", "Runs", "Naive beats lazy", "Holt-Winters beats lazy", "Holt-Winters, worst to best group", "Holt-Winters error ÷ lazy error"],
        [[NAMES[n], f"{len(win[n, HW]):,}", share(win[n, "naive"]), share(win[n, HW]),
          by_group(win[n, HW], runs["real", n, HW]["group"]),
          middle(mae["real", n, HW] / mae["real", n, LAZY], lambda v: f"{v:.2f}")] for n in names])

    def cell(n, m, h):
        e = runs["far", n, m]["error"][:, h - 1]
        return f"{number(e.mean())} ({number(np.percentile(e, 10))} to {number(np.percentile(e, 90))})"
    second = table(
        ["Series", "Model", "Runs", *[f"{h} week{'s' * (h > 1)} ahead" for h in AHEAD]],
        [[NAMES[n], m, str(len(mae["far", n, m])), *[cell(n, m, h) for h in AHEAD]] for n in SERIES for m in MODELS])

    when = {0: "Starts with the forecast", 52: "**52 weeks before**"}
    third = table(
        ["When the level drops by 200", "Naive", "Lazy", "Holt-Winters", "Holt-Winters beats lazy"],
        [[when.get(b, f"{b} week{'s' * (b > 1)} before"), *[middle(mae["jump", b, m]) for m in MODELS],
          share(mae["jump", b, HW] < mae["jump", b, LAZY])] for b in BEFORE])

    fourth = table(
        ["Series", "Runs", *[f"{m}, truth inside" for m in MODELS]],
        [[NAMES[n], f"{len(mae['real', n, HW]):,}", *[
            f"{share(runs['real', n, m]['covered'])} ({by_group(runs['real', n, m]['covered'], runs['real', n, m]['group'])})"
            for m in MODELS]] for n in names])
    longer = {2: {k: v[:JUMP_SEEDS] for k, v in runs["real", "simulated", HW].items()}, **{y: runs["years", y, HW] for y in YEARS[1:]}}
    fifth = table(
        ["Years of history", *map(str, YEARS)],
        [["Truth inside the 90% range", *[f"{share(longer[y]['covered'])} ({by_group(longer[y]['covered'], np.arange(JUMP_SEEDS) // 20)})" for y in YEARS]]])

    block = f"""
**1. How often does a model beat the lazy forecast?** Real series: every start date. Simulated: seeds 0–{SEEDS - 1}. A group is a calendar year with at least 20 start dates, or 100 seeds. Neighbouring start dates share most of their weeks, so these runs are not independent.

{first}

Why it fails: births move up and down from year to year, and two years of history do not show which way the next move goes.

**2. How fast does the error grow?** Mean absolute error at each distance, with the 10th to 90th percentile. Every start date with 52 weeks after it. No random seeds.

{second}

Why it fails: Holt-Winters carries its last level and slope forward, so an early mistake grows with distance, while the lazy forecast is one year old at every distance. A year ahead on US births, the lazy forecast wins.

**3. What does a sudden level change do?** Simulated series with noise of {NOISE:.0f}, seeds 0–{JUMP_SEEDS - 1}, {JUMP_SEEDS} runs per row. Median error, with the 10th to 90th percentile.

{third}

Why it fails: no model can see a drop that has not happened, and afterwards Holt-Winters needs weeks of new data to move its level.

**The case we did not expect** is the last row. The drop happened exactly a year before the forecast. The lazy forecast is back to normal, but Holt-Winters is as wrong as when the drop is still to come. With two years of data, one drop a year ago looks the same as a drop that comes every year on that date, so it forecasts a second one. Take the noise away and the fit is perfect, and every forecast is still 200 too low.

**4. Do the 90% ranges hold the truth 90% of the time?** Same runs as table 1. In brackets: worst to best group.

{fourth}

Why it fails: Holt-Winters has to learn 52 weekly offsets from two examples of each, and its range formula treats those offsets as exact. The simulated series has no surprises in it, and the range is still too narrow. The naive range is too wide on series with noise, because it takes the noise for real movement, and too narrow on CO2, because it knows nothing of the season.

More history helps. Simulated, seeds 0–{JUMP_SEEDS - 1}. In brackets: worst to best block of 20 seeds.

{fifth}

With six years or more the ranges end up slightly too wide instead.
"""
    return {"summary": f"\n{summary}\n", "limits": block}


def markers(name):
    return f"<!-- {name}: written by examples/limits.py -->", f"<!-- end {name} -->"


def in_readme(text, name):
    start, end = markers(name)
    return text.split(start)[1].split(end)[0]


def main(args):
    parts = sections(measure())
    for body in parts.values():
        print(body)
    text = README.read_text(encoding="utf-8") if args else ""
    if "--write" in args:
        for name, body in parts.items():
            start, end = markers(name)
            before, after = text.split(start)[0], text.split(end)[1]
            text = before + start + body + end + after
        README.write_text(text, encoding="utf-8")
    if "--check" in args:
        wrong = [name for name, body in parts.items() if in_readme(text, name) != body]
        if wrong:
            sys.exit(f"README.md does not match this script: {', '.join(wrong)}. Run it with --write.")
        print("README.md matches.")


if __name__ == "__main__":
    main(sys.argv[1:])
