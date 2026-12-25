"""Executes Time_Series.ipynb from a fresh kernel and collects its results.

Every figure goes to results/figures/, the validation RMSE that each model
cell prints is gathered into results/summary.md and a bar chart, and the
run fails if any cell raises an error.
"""
import base64
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import nbformat
from nbclient import NotebookClient

os.makedirs("results/figures", exist_ok=True)
nb = nbformat.read("Time_Series.ipynb", as_version=4)
nb.cells.insert(0, nbformat.v4.new_code_cell('import matplotlib; matplotlib.use("Agg")'))
NotebookClient(nb, timeout=600, kernel_name="python3", allow_errors=True).execute()

errors, scores, n_fig, heading = [], [], 0, ""
for i, cell in enumerate(nb.cells[1:], start=1):
    if cell.cell_type == "markdown":
        heading = re.sub(r"[*#]", "", cell.source.strip().splitlines()[0]).strip(" '")
        continue
    for out in cell.get("outputs", []):
        if out.get("output_type") == "error":
            errors.append(f"cell {i}: {out['ename']}")
        png = out.get("data", {}).get("image/png")
        if png:
            n_fig += 1
            with open(f"results/figures/figure_{n_fig:02d}.png", "wb") as f:
                f.write(base64.b64decode(png))
    if "mean_squared_error" in cell.source:
        for out in cell.get("outputs", []):
            text = out.get("text") or out.get("data", {}).get("text/plain", "")
            m = re.search(r"\d+\.\d+", str(text))
            if m:
                name = re.sub(r"(?i)(calculate|rmse?|rms|error|for|model|approach)", "", heading)
                scores.append((re.sub(r"\s+", " ", name).strip(" -:"), float(m.group())))

fig, ax = plt.subplots(figsize=(8, 4), dpi=140)
fig.patch.set_facecolor("#0d1117"); ax.set_facecolor("#0d1117")
names, vals = zip(*scores) if scores else ([], [])
bars = ax.barh(names, vals, color=["#3fb950" if v == min(vals) else "#58a6ff" for v in vals])
for b, v in zip(bars, vals):
    ax.text(v + 2, b.get_y() + b.get_height() / 2, f"{v:.0f}", va="center", color="#c9d1d9", fontsize=8)
ax.invert_yaxis(); ax.tick_params(colors="#c9d1d9", labelsize=8)
ax.set_xlabel("RMSE on the validation months (passengers per day)", color="#c9d1d9", fontsize=8)
for s in ax.spines.values(): s.set_color("#30363d")
fig.tight_layout(); fig.savefig("results/rmse_by_model.png")

with open("results/summary.md", "w") as f:
    f.write("| Model | Validation RMSE |\n|---|---|\n")
    for name, v in scores:
        f.write(f"| {name} | {v:.1f} |\n")
    f.write(f"\n{n_fig} figures saved. Cells with errors: {', '.join(errors) or 'none'}.\n")
print(open("results/summary.md").read())
sys.exit(1 if errors or not scores else 0)
