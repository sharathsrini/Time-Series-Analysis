"""The README may only say what the scripts print."""
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")


def test_readme_matches_limits_script():
    done = subprocess.run([sys.executable, ROOT / "examples" / "limits.py", "--check"], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def test_old_notebook_claim_matches_its_saved_results():
    rows = re.findall(r"^\| (.+?) \| ([\d.]+) \|$", (ROOT / "archive" / "results_2026-12-21.md").read_text(), re.M)
    scores = {name: float(v) for name, v in rows}
    base = scores.pop("Naive")
    worse, words = sum(v > base for v in scores.values()), ["zero", "one", "two", "three", "four", "five"]
    assert f"{words[worse]} of the {words[len(scores)]} models did worse" in README


def test_page_comes_first():
    gif, link = README.index("assets/play.gif"), README.index("https://sharathsrini.github.io/forecast/")
    assert max(gif, link) < README.index("## ")
    assert (ROOT / "assets" / "play.gif").stat().st_size < 3_000_000
    assert README.index("## Where it breaks") < README.index("## Run it")


def test_local_links_exist():
    for target in re.findall(r"\]\((?!http|#)([^)#]+)", README):
        assert (ROOT / target).exists(), target
