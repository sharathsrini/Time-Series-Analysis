# The original notebook (2018)

`Time_Series.ipynb` forecasts passenger counts for "JetRail", a practice problem on Analytics Vidhya.

**Credit.** The first half closely follows a published tutorial: [7 methods to perform Time Series forecasting](https://www.analyticsvidhya.com/blog/2018/02/time-series-forecasting-methods/), Analytics Vidhya, February 2018. The order of the methods, the "Daily Ridership" chart, and the settings (0.6 for simple smoothing, 0.3 and 0.1 for Holt, a season of 7) are the same. The later ARIMA part may follow Analytics Vidhya's free course on the same problem. We could not check that.

**The data is gone.** The files `Train_SU63ISt.csv` and `Test_0qrQsBZ.csv` belong to that practice problem. We found no terms that allow sharing them, so they were removed, together with the forecasts and charts made from them and the saved output in the notebook. The notebook therefore no longer runs as it is.

**What it found.** `results_2026-12-21.md` is the table its last automatic run printed. Lower is better. Three of the five models that came after the naive guess did worse than it. All were scored on one test period, which is a weak test: see question 5 in [`five_questions.ipynb`](../five_questions.ipynb).

`requirements.txt` and `run_notebook.py` are the old setup, kept for reference.
