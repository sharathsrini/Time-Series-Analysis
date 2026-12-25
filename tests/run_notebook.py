"""Runs five_questions.ipynb in a fresh kernel and fails on any error.

    python tests/run_notebook.py          run it
    python tests/run_notebook.py --save   run it and keep the output

Without --save it also fails if a printed number differs from the saved one.
"""
import pathlib
import sys

import nbformat
from nbclient import NotebookClient

ROOT = pathlib.Path(__file__).resolve().parent.parent
PATH = ROOT / "five_questions.ipynb"


def printed(nb):
    return ["".join(o.text for o in c.outputs if o.output_type == "stream") for c in nb.cells if c.cell_type == "code"]


saved = nbformat.read(PATH, as_version=4)
fresh = nbformat.read(PATH, as_version=4)
NotebookClient(fresh, timeout=300, kernel_name="python3", resources={"metadata": {"path": str(ROOT)}}).execute()
print("\n".join(printed(fresh)))
if "--save" in sys.argv:
    for cell in fresh.cells:
        cell.metadata.pop("execution", None)
    nbformat.write(fresh, PATH)
elif printed(saved) != printed(fresh):
    sys.exit("The saved output of five_questions.ipynb is out of date. Run this with --save.")
