<p align="center"><img src="assets/banner.svg" width="100%" alt="Time Series Analysis: Forecasting daily ridership: from naive guesses to SARIMAX"></p>

<p align="center"><a href="https://github.com/sharathsrini/Time-Series-Analysis/actions/workflows/run.yml"><img src="https://github.com/sharathsrini/Time-Series-Analysis/actions/workflows/run.yml/badge.svg" alt="Run the forecasts"></a></p>

A walk through forecasting a busy time series, the hourly passenger counts of a new rail service, written so each step explains itself. It starts with the simplest possible guess and adds one idea at a time, measuring every model by its error on held-out months.

### The models, in order

```mermaid
flowchart LR
    F["Date features<br/>hour · day · month<br/>weekend flag"] --> E["Explore<br/>trend and<br/>seasonality"]
    E --> N["Naive<br/>tomorrow = today"]
    N --> MA["Moving<br/>average"]
    MA --> SES["Simple exponential<br/>smoothing"]
    SES --> HL["Holt linear<br/>+ trend"]
    HL --> HW["Holt-Winters<br/>+ weekly season"]
    HW --> SX(["SARIMAX<br/>seasonal ARIMA"])
```

Each step fixes what the one before missed: smoothing handles noise, Holt adds the upward trend, Holt-Winters adds the weekly pattern, and SARIMAX models the remaining structure in the errors. All are scored with root mean squared error on a validation split.

### Rerun on every push

GitHub Actions runs the whole notebook from a fresh kernel with [`ci/run_notebook.py`](ci/run_notebook.py), saves every figure in [`results/figures/`](results/figures) and collects the error each model prints.

<table>
<tr>
<td width="50%" align="center"><img src="results/rmse_by_model.png" width="100%" alt="Validation RMSE for each model"><br><sub>Error on the held-out months for each model the notebook scores; SARIMAX is lowest</sub></td>
<td width="50%" align="center"><img src="results/figures/figure_33.png" width="100%" alt="SARIMAX forecast against the validation months"><br><sub>SARIMAX forecast (orange) over the validation months</sub></td>
</tr>
</table>

The run fails if any cell raises an error. Latest numbers: [`results/summary.md`](results/summary.md).

### Files

| File | What it is |
|---|---|
| [`Time_Series.ipynb`](Time_Series.ipynb) | The whole analysis, with notes at each step |
| [`Time_Series_Prediction_data/`](Time_Series_Prediction_data) | Training and test data, and the submitted forecasts from Holt linear, Holt-Winters and SARIMAX |

### Run it

```bash
git clone https://github.com/sharathsrini/Time-Series-Analysis.git
cd Time-Series-Analysis
pip install -r ci/requirements.txt jupyter   # Python 3.8; library versions the notebook expects
jupyter notebook Time_Series.ipynb
```

---

<sub>By <a href="https://github.com/sharathsrini">Sharath Srinivasan</a> · more work at <a href="https://sharathsrini.github.io">sharathsrini.github.io</a></sub>
