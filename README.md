<p align="center"><img src="assets/banner.svg" width="100%" alt="Time Series Analysis: Forecasting daily ridership: from naive guesses to SARIMAX"></p>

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

### Files

| File | What it is |
|---|---|
| [`Time_Series.ipynb`](Time_Series.ipynb) | The whole analysis, with notes at each step |
| [`Time_Series_Prediction_data/`](Time_Series_Prediction_data) | Training and test data, and the submitted forecasts from Holt linear, Holt-Winters and SARIMAX |

### Run it

```bash
git clone https://github.com/sharathsrini/Time-Series-Analysis.git
cd Time-Series-Analysis
pip install pandas numpy matplotlib statsmodels scikit-learn jupyter
jupyter notebook Time_Series.ipynb
```

---

<sub>By <a href="https://github.com/sharathsrini">Sharath Srinivasan</a> · more work at <a href="https://sharathsrini.github.io">sharathsrini.github.io</a></sub>
