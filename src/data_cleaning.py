import re
import numpy as np
import pandas as pd

METRIC_ALIASES = {
    "sales": ["sales", "revenue", "total income", "interest earned"],
    "expenses": ["expenses", "expenditure", "operating expenses"],
    "operating_profit": ["operating profit", "financing profit", "ebitda"],
    "opm_pct": ["opm %", "financing margin %"],
    "other_income": ["other income"],
    "interest": ["interest"],
    "depreciation": ["depreciation"],
    "pbt": ["profit before tax", "pbt"],
    "tax_pct": ["tax %"],
    "net_profit": ["net profit", "profit after tax", "pat"],
    "eps": ["eps in rs", "eps"],
}


def _parse_number(val) -> float:
    if pd.isna(val):
        return np.nan
    s = str(val).strip()
    if s in ("", "-", "--", "NA", "N/A", "nan"):
        return np.nan
    s = s.replace(",", "").replace("%", "").replace("₹", "").strip()
    try:
        return float(s)
    except ValueError:
        return np.nan


def _match_metric(raw_name: str) -> str | None:
    clean = re.sub(r"\s+", " ", str(raw_name).strip().lower())
    for std_name, aliases in METRIC_ALIASES.items():
        if any(clean == alias or clean.startswith(alias) for alias in aliases):
            return std_name
    return None


def clean_quarterly_data(raw_df: pd.DataFrame) -> pd.DataFrame:
    '''Transforms wide Screener.in DataFrame into a clean chronological time-series.'''
    df = raw_df.copy()
    df["std_metric"] = df["Metric"].apply(_match_metric)
    df = df.dropna(subset=["std_metric"]).drop_duplicates(subset=["std_metric"])

    quarter_cols = [c for c in raw_df.columns if c != "Metric"]
    melted = df.set_index("std_metric")[quarter_cols].T
    melted.index.name = "Quarter"
    melted.reset_index(inplace=True)

    melted["Quarter_Date"] = pd.to_datetime(melted["Quarter"], format="%b %Y", errors="coerce")
    melted = melted.dropna(subset=["Quarter_Date"]).sort_values("Quarter_Date").reset_index(drop=True)

    numeric_cols = [c for c in melted.columns if c not in ("Quarter", "Quarter_Date")]
    for col in numeric_cols:
        melted[col] = melted[col].apply(_parse_number)

    expected_cols = [
        "sales", "expenses", "operating_profit", "opm_pct",
        "other_income", "interest", "depreciation", "pbt",
        "tax_pct", "net_profit", "eps",
    ]
    for col in expected_cols:
        if col not in melted.columns:
            melted[col] = np.nan

    if melted["opm_pct"].isna().all() and not melted["sales"].isna().all():
        melted["opm_pct"] = (melted["operating_profit"] / melted["sales"].replace(0, np.nan)) * 100

    for col in ["sales", "operating_profit", "pbt", "net_profit"]:
        melted[f"{col}_ttm"] = melted[col].rolling(window=4, min_periods=4).sum()

    melted["opm_ttm_pct"] = (melted["operating_profit_ttm"] / melted["sales_ttm"].replace(0, np.nan)) * 100
    melted["npm_pct"] = (melted["net_profit"] / melted["sales"].replace(0, np.nan)) * 100
    melted["npm_ttm_pct"] = (melted["net_profit_ttm"] / melted["sales_ttm"].replace(0, np.nan)) * 100

    return melted
