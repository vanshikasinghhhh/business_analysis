import warnings
import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing


def _next_quarter_labels(last_date: pd.Timestamp, steps: int = 4) -> list[str]:
    labels = []
    curr = last_date
    for _ in range(steps):
        curr = curr + pd.DateOffset(months=3)
        labels.append(curr.strftime("%b %Y"))
    return labels


def forecast_metric(series: pd.Series, steps: int = 4) -> tuple[np.ndarray, np.ndarray, np.ndarray, str]:
    clean = series.dropna().values.astype(float)
    n = len(clean)

    if n < 4:
        val = np.full(steps, clean[-1] if n > 0 else 0.0)
        return val, val * 0.9, val * 1.1, "Naive Last Value"

    if n >= 8 and np.all(clean > 0):
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                model = ExponentialSmoothing(
                    clean, trend="add", damped_trend=True, seasonal="mul", seasonal_periods=4
                ).fit(optimized=True)
                pred = model.forecast(steps)
                resid_std = np.std(model.resid)
                ci_width = 1.645 * resid_std * np.sqrt(np.arange(1, steps + 1))
                return pred, pred - ci_width, pred + ci_width, "Holt-Winters Seasonal (Damped)"
        except Exception:
            pass

    x = np.arange(n)
    slope, intercept = np.polyfit(x, clean, 1)
    future_x = np.arange(n, n + steps)
    pred = intercept + slope * future_x
    resid_std = np.std(clean - (intercept + slope * x))
    ci_width = 1.645 * resid_std * np.sqrt(np.arange(1, steps + 1))
    return pred, pred - ci_width, pred + ci_width, "Linear Trend"


def generate_forecasts(df: pd.DataFrame, steps: int = 4) -> pd.DataFrame:
    last_date = df["Quarter_Date"].iloc[-1]
    future_quarters = _next_quarter_labels(last_date, steps=steps)

    sales_pred, sales_lo, sales_hi, sales_method = forecast_metric(df["sales"], steps)
    pat_pred, pat_lo, pat_hi, pat_method = forecast_metric(df["net_profit"], steps)

    return pd.DataFrame({
        "Quarter": future_quarters,
        "Sales_Forecast": np.round(sales_pred, 1),
        "Sales_Lower_90": np.round(sales_lo, 1),
        "Sales_Upper_90": np.round(sales_hi, 1),
        "Sales_Method": sales_method,
        "Net_Profit_Forecast": np.round(pat_pred, 1),
        "PAT_Lower_90": np.round(pat_lo, 1),
        "PAT_Upper_90": np.round(pat_hi, 1),
        "PAT_Method": pat_method,
    })
