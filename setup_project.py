from pathlib import Path

FILES = {}

FILES[".gitignore"] = r"""venv/
.venv/
__pycache__/
*.pyc
data/raw/*.csv
data/processed/*.csv
reports/*.md
reports/*.xlsx
.DS_Store
"""

FILES["requirements.txt"] = r"""pandas>=2.0.0
numpy>=1.24.0
requests>=2.31.0
beautifulsoup4>=4.12.0
lxml>=4.9.0
statsmodels>=0.14.0
plotly>=5.18.0
streamlit>=1.30.0
openpyxl>=3.1.2
tabulate>=0.9.0
"""

FILES[".vscode/settings.json"] = r"""{
    "python.terminal.activateEnvironment": true,
    "files.exclude": {
        "**/__pycache__": true
    },
    "editor.formatOnSave": true
}
"""

FILES[".vscode/launch.json"] = r"""{
    "version": "0.2.0",
    "configurations": [
        {
            "name": "1. Run Streamlit Dashboard",
            "type": "debugpy",
            "request": "launch",
            "module": "streamlit",
            "args": ["run", "${workspaceFolder}/app.py"],
            "console": "integratedTerminal"
        },
        {
            "name": "2. Run Pipeline (Live Screener Symbol)",
            "type": "debugpy",
            "request": "launch",
            "program": "${workspaceFolder}/run_pipeline.py",
            "args": ["--symbol", "${input:companySymbol}"],
            "console": "integratedTerminal"
        },
        {
            "name": "3. Run Pipeline (Offline Demo)",
            "type": "debugpy",
            "request": "launch",
            "program": "${workspaceFolder}/run_pipeline.py",
            "args": ["--demo"],
            "console": "integratedTerminal"
        }
    ],
    "inputs": [
        {
            "id": "companySymbol",
            "type": "promptString",
            "description": "Enter NSE/BSE Symbol on Screener.in (e.g., TCS, INFY, RELIANCE, HDFCBANK)",
            "default": "TCS"
        }
    ]
}
"""

FILES["src/__init__.py"] = ""

FILES["src/data_ingestion.py"] = r"""import re
import requests
import pandas as pd
import numpy as np
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def fetch_screener_quarterly(symbol: str, consolidated: bool = True) -> tuple[pd.DataFrame, dict]:
    '''Fetches quarterly financial results for an NSE/BSE symbol from Screener.in.'''
    symbol = symbol.strip().upper()
    urls = (
        [
            f"https://www.screener.in/company/{symbol}/consolidated/",
            f"https://www.screener.in/company/{symbol}/",
        ]
        if consolidated
        else [f"https://www.screener.in/company/{symbol}/"]
    )

    last_error = None
    for url in urls:
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            if resp.status_code != 200:
                last_error = f"HTTP {resp.status_code} for {url}"
                continue

            soup = BeautifulSoup(resp.text, "lxml")
            quarters_section = soup.find("section", id="quarters")
            if not quarters_section:
                last_error = f"Quarters section not found at {url}"
                continue

            table = quarters_section.find("table", class_="data-table")
            if not table:
                last_error = f"Quarterly table missing at {url}"
                continue

            header_cells = table.find("thead").find_all("th")
            columns = [th.get_text(strip=True) for th in header_cells]
            if len(columns) < 3:
                continue
            columns[0] = "Metric"

            rows = []
            for tr in table.find("tbody").find_all("tr"):
                cells = tr.find_all("td")
                if not cells:
                    continue
                metric_name = re.sub(r"\s*\+\s*$", "", cells[0].get_text(strip=True))
                values = [td.get_text(strip=True) for td in cells[1:]]
                if len(values) == len(columns) - 1:
                    rows.append([metric_name] + values)

            if not rows:
                continue

            df = pd.DataFrame(rows, columns=columns)
            h1 = soup.find("h1")
            company_name = h1.get_text(strip=True) if h1 else symbol

            meta = {
                "symbol": symbol,
                "company_name": company_name,
                "source_url": url,
                "statement_type": "Consolidated" if "consolidated" in url else "Standalone",
            }
            return df, meta

        except requests.RequestException as e:
            last_error = str(e)

    raise RuntimeError(f"Failed to fetch quarterly data for '{symbol}'. Last error: {last_error}")


def load_from_csv(file_path_or_buffer, company_name: str = "Uploaded Company") -> tuple[pd.DataFrame, dict]:
    '''Loads quarterly data from a Screener/BSE exported CSV.'''
    df = pd.read_csv(file_path_or_buffer)
    df.rename(columns={df.columns[0]: "Metric"}, inplace=True)
    meta = {
        "symbol": company_name.upper().replace(" ", "_")[:12],
        "company_name": company_name,
        "source_url": "Local CSV Upload",
        "statement_type": "User Provided",
    }
    return df, meta


def generate_demo_dataset(company_name: str = "Demo Tech Systems Ltd (Illustrative)") -> tuple[pd.DataFrame, dict]:
    '''Generates a 16-quarter illustrative dataset for offline testing.'''
    quarters = [
        "Jun 2021", "Sep 2021", "Dec 2021", "Mar 2022",
        "Jun 2022", "Sep 2022", "Dec 2022", "Mar 2023",
        "Jun 2023", "Sep 2023", "Dec 2023", "Mar 2024",
        "Jun 2024", "Sep 2024", "Dec 2024", "Mar 2025",
    ]
    np.random.seed(42)
    t = np.arange(len(quarters))
    seasonal = np.array([0.96, 1.00, 1.04, 1.02] * 4)

    sales = np.round((4200 + 185 * t) * seasonal + np.random.normal(0, 60, len(t)), 0)
    opm_pct = np.array([22, 23, 24, 23, 21, 20, 19, 20, 21, 22, 23, 23, 24, 24, 25, 25])
    op_profit = np.round(sales * (opm_pct / 100.0), 0)
    expenses = sales - op_profit
    other_inc = np.round(120 + 5 * t + np.random.normal(0, 15, len(t)), 0)
    other_inc[11] += 380  # Illustrative one-off anomaly
    interest = np.round(np.linspace(85, 60, len(t)), 0)
    depreciation = np.round(140 + 6 * t, 0)
    pbt = op_profit + other_inc - interest - depreciation
    tax_pct = np.full(len(t), 25.0)
    net_profit = np.round(pbt * (1 - tax_pct / 100.0), 0)
    eps = np.round(net_profit / 40.0, 2)

    data = {
        "Metric": [
            "Sales", "Expenses", "Operating Profit", "OPM %",
            "Other Income", "Interest", "Depreciation",
            "Profit before tax", "Tax %", "Net Profit", "EPS in Rs"
        ]
    }
    for i, q in enumerate(quarters):
        data[q] = [
            f"{sales[i]:,.0f}", f"{expenses[i]:,.0f}", f"{op_profit[i]:,.0f}",
            f"{opm_pct[i]}%", f"{other_inc[i]:,.0f}", f"{interest[i]:,.0f}",
            f"{depreciation[i]:,.0f}", f"{pbt[i]:,.0f}", f"{tax_pct[i]:.0f}%",
            f"{net_profit[i]:,.0f}", f"{eps[i]:.2f}",
        ]

    meta = {
        "symbol": "DEMO_TECH",
        "company_name": company_name,
        "source_url": "Synthetic Offline Generator",
        "statement_type": "Illustrative Demo",
    }
    return pd.DataFrame(data), meta
"""

FILES["src/data_cleaning.py"] = r"""import re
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
"""

FILES["src/diagnostics.py"] = r"""import numpy as np
import pandas as pd


def _safe_div(num: pd.Series, den: pd.Series) -> pd.Series:
    return num / den.replace(0, np.nan)


def _pct_change_safe(series: pd.Series, periods: int) -> pd.Series:
    prev = series.shift(periods)
    return np.where(prev.abs() > 1e-6, ((series - prev) / prev.abs()) * 100.0, np.nan)


def compute_diagnostics(df: pd.DataFrame) -> dict:
    '''Runs business performance diagnostics on cleaned quarterly data.'''
    d = df.copy()

    for col in ["sales", "operating_profit", "net_profit", "eps"]:
        d[f"{col}_qoq_pct"] = _pct_change_safe(d[col], 1)
        d[f"{col}_yoy_pct"] = _pct_change_safe(d[col], 4)

    d["expense_ratio_pct"] = _safe_div(d["expenses"], d["sales"]) * 100
    d["ebit"] = d["operating_profit"] - d["depreciation"].fillna(0)
    d["interest_coverage"] = _safe_div(d["ebit"], d["interest"])
    d["other_income_pct_pbt"] = _safe_div(d["other_income"], d["pbt"].abs()) * 100

    for col in ["sales_yoy_pct", "opm_pct", "other_income_pct_pbt"]:
        mean_val = d[col].mean(skipna=True)
        std_val = d[col].std(skipna=True)
        d[f"{col}_zscore"] = (d[col] - mean_val) / std_val if (std_val and std_val > 1e-6) else 0.0

    latest = d.iloc[-1]
    prev_4q = d.tail(4)
    prior_4q = d.iloc[-8:-4] if len(d) >= 8 else d.iloc[:-4]

    ttm_sales = latest.get("sales_ttm", np.nan)
    ttm_pat = latest.get("net_profit_ttm", np.nan)
    ttm_opm = latest.get("opm_ttm_pct", np.nan)
    ttm_npm = latest.get("npm_ttm_pct", np.nan)

    recent_sales_yoy = prev_4q["sales_yoy_pct"].mean(skipna=True)
    recent_pat_yoy = prev_4q["net_profit_yoy_pct"].mean(skipna=True)
    opm_delta_bps = (
        (prev_4q["opm_pct"].mean() - prior_4q["opm_pct"].mean()) * 100
        if len(prior_4q) > 0
        else 0.0
    )

    sales_growing = (recent_sales_yoy or 0) > 5
    margins_expanding = opm_delta_bps > 50
    if sales_growing and margins_expanding:
        regime = "Accelerating Profitable Growth"
    elif sales_growing and not margins_expanding:
        regime = "Top-line Expansion with Margin Pressure"
    elif not sales_growing and margins_expanding:
        regime = "Cost Optimization / Margin Recovery"
    else:
        regime = "Demand & Margin Headwinds"

    flags = []
    if pd.notna(latest["sales_yoy_pct"]):
        if latest["sales_yoy_pct"] >= 15:
            flags.append(("GREEN", f"Strong YoY revenue momentum ({latest['sales_yoy_pct']:.1f}% in {latest['Quarter']})."))
        elif latest["sales_yoy_pct"] < 0:
            flags.append(("RED", f"YoY revenue contraction ({latest['sales_yoy_pct']:.1f}% in {latest['Quarter']})."))

    if opm_delta_bps >= 100:
        flags.append(("GREEN", f"Operating margin expanded by {opm_delta_bps:.0f} bps over the last 4 quarters."))
    elif opm_delta_bps <= -150:
        flags.append(("RED", f"Operating margin compressed by {abs(opm_delta_bps):.0f} bps over the last 4 quarters."))

    if pd.notna(latest["other_income_pct_pbt"]) and latest["other_income_pct_pbt"] > 30:
        flags.append(("AMBER", f"Earnings Quality Alert: Other Income is {latest['other_income_pct_pbt']:.1f}% of PBT in {latest['Quarter']}."))

    if pd.notna(latest["interest_coverage"]):
        if latest["interest_coverage"] < 2.0:
            flags.append(("RED", f"Low Interest Coverage ({latest['interest_coverage']:.2f}x) indicates leverage stress."))
        elif latest["interest_coverage"] >= 5.0:
            flags.append(("GREEN", f"Comfortable Interest Coverage ({latest['interest_coverage']:.1f}x)."))

    if pd.notna(recent_pat_yoy) and pd.notna(recent_sales_yoy):
        if recent_pat_yoy > recent_sales_yoy + 5:
            flags.append(("GREEN", "Positive Operating Leverage: Profit growth outpacing Revenue growth."))
        elif recent_pat_yoy < recent_sales_yoy - 10:
            flags.append(("AMBER", "Negative Operating Leverage: Profits lagging Revenue growth."))

    g_score = np.clip((recent_sales_yoy if pd.notna(recent_sales_yoy) else 0) * 1.5 + 10, 0, 30)
    opm_level = ttm_opm if pd.notna(ttm_opm) else latest.get("opm_pct", 10)
    m_score = np.clip(opm_level * 0.9 + (opm_delta_bps / 100.0) * 2.0, 0, 30)
    oi_dep = prev_4q["other_income_pct_pbt"].mean(skipna=True)
    oi_dep = oi_dep if pd.notna(oi_dep) else 10
    q_score = np.clip(20 - max(0, oi_dep - 15) * 0.4, 0, 20)
    icr = prev_4q["interest_coverage"].mean(skipna=True)
    s_score = 15.0 if pd.isna(icr) else np.clip(icr * 2.5, 0, 20)

    total_score = round(float(g_score + m_score + q_score + s_score), 1)
    if total_score >= 75:
        grade = "A (Strong)"
    elif total_score >= 55:
        grade = "B (Healthy / Moderate)"
    elif total_score >= 40:
        grade = "C (Watchlist)"
    else:
        grade = "D (Distressed)"

    anomalies = d[
        (d["sales_yoy_pct_zscore"].abs() >= 1.8)
        | (d["opm_pct_zscore"].abs() >= 1.8)
        | (d["other_income_pct_pbt_zscore"].abs() >= 1.8)
    ][["Quarter", "sales", "sales_yoy_pct", "opm_pct", "other_income_pct_pbt", "net_profit"]]

    summary = {
        "latest_quarter": latest["Quarter"],
        "quarters_analyzed": len(d),
        "ttm_sales": ttm_sales,
        "ttm_net_profit": ttm_pat,
        "ttm_opm_pct": ttm_opm,
        "ttm_npm_pct": ttm_npm,
        "latest_sales_yoy_pct": latest["sales_yoy_pct"],
        "latest_pat_yoy_pct": latest["net_profit_yoy_pct"],
        "avg_4q_sales_yoy_pct": recent_sales_yoy,
        "avg_4q_pat_yoy_pct": recent_pat_yoy,
        "opm_delta_bps": opm_delta_bps,
        "latest_icr": latest["interest_coverage"],
        "latest_oi_pct_pbt": latest["other_income_pct_pbt"],
        "regime": regime,
        "health_score": total_score,
        "health_grade": grade,
        "subscores": {
            "Growth (30)": round(float(g_score), 1),
            "Profitability (30)": round(float(m_score), 1),
            "Earnings Quality (20)": round(float(q_score), 1),
            "Coverage & Solvency (20)": round(float(s_score), 1),
        },
    }

    return {"df": d, "summary": summary, "flags": flags, "anomalies": anomalies}
"""

FILES["src/forecasting.py"] = r"""import warnings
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
"""

FILES["src/report_generator.py"] = r"""from pathlib import Path
import pandas as pd


def build_markdown_report(meta: dict, diag: dict, forecast_df: pd.DataFrame) -> str:
    s = diag["summary"]
    flags = diag["flags"]
    anomalies = diag["anomalies"]

    lines = [
        f"# Business Performance Diagnosis: {meta['company_name']} ({meta['symbol']})",
        f"- **Statement Type:** {meta['statement_type']}",
        f"- **Data Source:** {meta['source_url']}",
        f"- **Coverage:** {s['quarters_analyzed']} quarters (Latest: **{s['latest_quarter']}**)",
        "",
        "---",
        "## 1. Executive Scorecard",
        f"- **Overall Health Score:** **{s['health_score']} / 100** — Grade: **{s['health_grade']}**",
        f"- **Operating Regime:** **{s['regime']}**",
        "",
        "| Dimension | Score |",
        "|---|---|",
    ]
    for k, v in s["subscores"].items():
        lines.append(f"| {k} | {v} |")

    lines += [
        "",
        "## 2. Key Financial Metrics (₹ Crores unless noted)",
        f"- **TTM Revenue:** ₹{s['ttm_sales']:,.0f} Cr" if pd.notna(s["ttm_sales"]) else "- **TTM Revenue:** N/A",
        f"- **TTM Net Profit:** ₹{s['ttm_net_profit']:,.0f} Cr" if pd.notna(s["ttm_net_profit"]) else "- **TTM Net Profit:** N/A",
        f"- **TTM OPM %:** {s['ttm_opm_pct']:.2f}%" if pd.notna(s["ttm_opm_pct"]) else "- **TTM OPM:** N/A",
        f"- **TTM NPM %:** {s['ttm_npm_pct']:.2f}%" if pd.notna(s["ttm_npm_pct"]) else "- **TTM NPM:** N/A",
        f"- **Latest Quarter YoY Revenue Growth:** {s['latest_sales_yoy_pct']:.1f}%" if pd.notna(s["latest_sales_yoy_pct"]) else "- **Latest YoY Revenue Growth:** N/A",
        f"- **4Q Margin Shift vs Prior Year:** {s['opm_delta_bps']:+.0f} bps",
        "",
        "## 3. Diagnostic Signals & Flags",
    ]

    if flags:
        for level, msg in flags:
            lines.append(f"- **[{level}]** {msg}")
    else:
        lines.append("- No critical anomalies detected.")

    lines += ["", "## 4. Statistical Anomalies (|Z-Score| >= 1.8)"]
    lines.append("- None detected." if anomalies.empty else anomalies.to_markdown(index=False))

    lines += [
        "",
        "## 5. 4-Quarter Forward Outlook",
        forecast_df[["Quarter", "Sales_Forecast", "Sales_Lower_90", "Sales_Upper_90", "Net_Profit_Forecast"]].to_markdown(index=False),
    ]
    return "\n".join(lines)


def save_reports(meta: dict, diag: dict, forecast_df: pd.DataFrame, output_dir: str = "reports") -> tuple[Path, Path]:
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    symbol = meta["symbol"]

    md_file = out_path / f"{symbol}_diagnosis_report.md"
    md_file.write_text(build_markdown_report(meta, diag, forecast_df), encoding="utf-8")

    xlsx_file = out_path / f"{symbol}_diagnosis_workbook.xlsx"
    summary_df = pd.DataFrame([diag["summary"]]).drop(columns=["subscores"])
    with pd.ExcelWriter(xlsx_file, engine="openpyxl") as writer:
        summary_df.to_excel(writer, sheet_name="Executive_Summary", index=False)
        diag["df"].to_excel(writer, sheet_name="Quarterly_Diagnostics", index=False)
        diag["anomalies"].to_excel(writer, sheet_name="Anomalies", index=False)
        forecast_df.to_excel(writer, sheet_name="4Q_Forecast", index=False)

    return md_file, xlsx_file
"""

FILES["run_pipeline.py"] = r"""import argparse
from pathlib import Path
from src.data_ingestion import fetch_screener_quarterly, load_from_csv, generate_demo_dataset
from src.data_cleaning import clean_quarterly_data
from src.diagnostics import compute_diagnostics
from src.forecasting import generate_forecasts
from src.report_generator import save_reports


def main():
    parser = argparse.ArgumentParser(description="End-to-End Business Performance Diagnosis")
    parser.add_argument("--symbol", type=str, help="NSE/BSE Ticker on Screener.in (e.g., TCS, INFY)")
    parser.add_argument("--csv", type=str, help="Path to local quarterly CSV file")
    parser.add_argument("--demo", action="store_true", help="Run using offline illustrative demo data")
    parser.add_argument("--standalone", action="store_true", help="Fetch Standalone instead of Consolidated")
    args = parser.parse_args()

    if args.demo:
        raw_df, meta = generate_demo_dataset()
    elif args.csv:
        raw_df, meta = load_from_csv(args.csv, company_name=Path(args.csv).stem)
    elif args.symbol:
        raw_df, meta = fetch_screener_quarterly(args.symbol, consolidated=not args.standalone)
    else:
        print("No input specified. Running offline demo dataset...")
        raw_df, meta = generate_demo_dataset()

    Path("data/raw").mkdir(parents=True, exist_ok=True)
    raw_df.to_csv(f"data/raw/{meta['symbol']}_raw.csv", index=False)

    clean_df = clean_quarterly_data(raw_df)
    Path("data/processed").mkdir(parents=True, exist_ok=True)
    clean_df.to_csv(f"data/processed/{meta['symbol']}_clean.csv", index=False)

    diag = compute_diagnostics(clean_df)
    forecast_df = generate_forecasts(clean_df, steps=4)
    md_file, xlsx_file = save_reports(meta, diag, forecast_df)

    s = diag["summary"]
    print(f"\n=== Diagnosis Complete: {meta['company_name']} ({meta['symbol']}) ===")
    print(f"Health Score : {s['health_score']} / 100 ({s['health_grade']})")
    print(f"Regime       : {s['regime']}")
    print(f"Markdown     : {md_file}")
    print(f"Excel        : {xlsx_file}\n")


if __name__ == "__main__":
    main()
"""

FILES["app.py"] = r"""import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.data_ingestion import fetch_screener_quarterly, load_from_csv, generate_demo_dataset
from src.data_cleaning import clean_quarterly_data
from src.diagnostics import compute_diagnostics
from src.forecasting import generate_forecasts
from src.report_generator import build_markdown_report

st.set_page_config(page_title="Business Performance Diagnosis", layout="wide")
st.title("Business Performance Diagnosis Engine")
st.caption("Quarterly Financial Analytics, Health Scoring & Forecasting (Screener.in / BSE India)")

st.sidebar.header("1. Data Source")
source_mode = st.sidebar.radio(
    "Choose Input Method",
    ["Fetch Live (Screener.in)", "Upload CSV", "Offline Demo Dataset"],
)

raw_df, meta = None, None

if source_mode == "Fetch Live (Screener.in)":
    symbol = st.sidebar.text_input("NSE / BSE Symbol", value="TCS").strip().upper()
    consolidated = st.sidebar.checkbox("Prefer Consolidated Statements", value=True)
    if st.sidebar.button("Run Diagnosis", type="primary") or "loaded_data" not in st.session_state:
        try:
            with st.spinner(f"Fetching quarterly results for {symbol} from Screener.in..."):
                raw_df, meta = fetch_screener_quarterly(symbol, consolidated=consolidated)
                st.session_state["loaded_data"] = (raw_df, meta)
        except Exception as e:
            st.error(f"Could not fetch live data: {e}")
            st.info("Tip: Verify the symbol on Screener.in or switch to 'Offline Demo Dataset'.")
    if "loaded_data" in st.session_state and raw_df is None:
        raw_df, meta = st.session_state["loaded_data"]

elif source_mode == "Upload CSV":
    uploaded = st.sidebar.file_uploader("Upload Quarterly CSV", type=["csv"])
    comp_name = st.sidebar.text_input("Company Name", value="Custom Company")
    if uploaded is not None:
        raw_df, meta = load_from_csv(uploaded, company_name=comp_name)
else:
    raw_df, meta = generate_demo_dataset()

if raw_df is None:
    st.stop()

clean_df = clean_quarterly_data(raw_df)
diag = compute_diagnostics(clean_df)
forecast_df = generate_forecasts(clean_df, steps=4)
d = diag["df"]
s = diag["summary"]

st.subheader(f"{meta['company_name']} ({meta['symbol']}) — {meta['statement_type']}")
st.markdown(f"**Operating Regime:** `{s['regime']}` | **Latest Quarter:** `{s['latest_quarter']}`")

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Health Score", f"{s['health_score']} / 100", s["health_grade"])
c2.metric("TTM Revenue (Cr)", f"₹{s['ttm_sales']:,.0f}" if s["ttm_sales"] == s["ttm_sales"] else "N/A",
          f"{s['latest_sales_yoy_pct']:.1f}% YoY" if s["latest_sales_yoy_pct"] == s["latest_sales_yoy_pct"] else None)
c3.metric("TTM Net Profit (Cr)", f"₹{s['ttm_net_profit']:,.0f}" if s["ttm_net_profit"] == s["ttm_net_profit"] else "N/A",
          f"{s['latest_pat_yoy_pct']:.1f}% YoY" if s["latest_pat_yoy_pct"] == s["latest_pat_yoy_pct"] else None)
c4.metric("TTM OPM %", f"{s['ttm_opm_pct']:.1f}%" if s["ttm_opm_pct"] == s["ttm_opm_pct"] else "N/A",
          f"{s['opm_delta_bps']:+.0f} bps (4Q)")
c5.metric("Other Inc / PBT", f"{s['latest_oi_pct_pbt']:.1f}%" if s["latest_oi_pct_pbt"] == s["latest_oi_pct_pbt"] else "N/A")

tab1, tab2, tab3, tab4 = st.tabs(["Growth & Margins", "Earnings Quality & Signals", "4Q Forecast", "Data & Report Export"])

with tab1:
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=d["Quarter"], y=d["sales"], name="Revenue (₹ Cr)", marker_color="#3B82F6"), secondary_y=False)
    fig.add_trace(go.Bar(x=d["Quarter"], y=d["net_profit"], name="Net Profit (₹ Cr)", marker_color="#10B981"), secondary_y=False)
    fig.add_trace(go.Scatter(x=d["Quarter"], y=d["opm_pct"], name="OPM %", mode="lines+markers", line=dict(color="#F59E0B", width=3)), secondary_y=True)
    fig.update_layout(title="Quarterly Revenue, Net Profit & Operating Margin %", barmode="group", height=430)
    st.plotly_chart(fig, use_container_width=True)

    fig_yoy = go.Figure()
    fig_yoy.add_trace(go.Scatter(x=d["Quarter"], y=d["sales_yoy_pct"], name="Revenue YoY %", mode="lines+markers"))
    fig_yoy.add_trace(go.Scatter(x=d["Quarter"], y=d["net_profit_yoy_pct"], name="Net Profit YoY %", mode="lines+markers"))
    fig_yoy.add_hline(y=0, line_dash="dash", line_color="gray")
    fig_yoy.update_layout(title="YoY Growth Trajectory", height=360)
    st.plotly_chart(fig_yoy, use_container_width=True)

with tab2:
    col_a, col_b = st.columns([1, 1])
    with col_a:
        st.markdown("### Diagnostic Signals")
        for level, msg in diag["flags"]:
            if level == "GREEN":
                st.success(msg)
            elif level == "RED":
                st.error(msg)
            else:
                st.warning(msg)
        st.markdown("### Scorecard Breakdown")
        st.json(s["subscores"])
    with col_b:
        fig_eq = go.Figure()
        fig_eq.add_trace(go.Bar(x=d["Quarter"], y=d["other_income_pct_pbt"], name="Other Income % of PBT", marker_color="#8B5CF6"))
        fig_eq.add_hline(y=25, line_dash="dot", line_color="red", annotation_text="25% Quality Threshold")
        fig_eq.update_layout(title="Earnings Quality: Other Income Dependency", height=350)
        st.plotly_chart(fig_eq, use_container_width=True)
        st.markdown("### Detected Outliers (|Z| >= 1.8)")
        st.dataframe(diag["anomalies"], use_container_width=True)

with tab3:
    fig_fc = go.Figure()
    fig_fc.add_trace(go.Scatter(x=d["Quarter"], y=d["sales"], name="Historical Revenue", mode="lines+markers"))
    fig_fc.add_trace(go.Scatter(x=forecast_df["Quarter"], y=forecast_df["Sales_Forecast"], name="Revenue Forecast", mode="lines+markers", line=dict(dash="dash", color="#EF4444")))
    fig_fc.add_trace(go.Scatter(
        x=list(forecast_df["Quarter"]) + list(forecast_df["Quarter"][::-1]),
        y=list(forecast_df["Sales_Upper_90"]) + list(forecast_df["Sales_Lower_90"][::-1]),
        fill="toself", fillcolor="rgba(239,68,68,0.15)", line=dict(color="rgba(255,255,255,0)"),
        name="90% Confidence Band"
    ))
    fig_fc.update_layout(title=f"4-Quarter Revenue Projection ({forecast_df['Sales_Method'].iloc[0]})", height=400)
    st.plotly_chart(fig_fc, use_container_width=True)
    st.dataframe(forecast_df, use_container_width=True)

with tab4:
    md_report = build_markdown_report(meta, diag, forecast_df)
    st.download_button("Download Executive Report (Markdown)", data=md_report, file_name=f"{meta['symbol']}_diagnosis_report.md")
    st.download_button("Download Processed Dataset (CSV)", data=d.to_csv(index=False), file_name=f"{meta['symbol']}_diagnostics.csv")
    st.dataframe(d, use_container_width=True)
"""

# Interactive cell script for VS Code (click 'Run Cell' above each # %% block)
FILES["explore_interactive.py"] = r"""# %% [markdown]
# # Interactive Business Performance Diagnosis (VS Code Notebook Mode)
# Click **"Run Cell"** above each `# %%` section inside VS Code.

# %%
from src.data_ingestion import fetch_screener_quarterly, generate_demo_dataset
from src.data_cleaning import clean_quarterly_data
from src.diagnostics import compute_diagnostics
from src.forecasting import generate_forecasts

# Switch between live Screener fetch or offline demo:
USE_LIVE = True
SYMBOL = "TCS"

raw_df, meta = fetch_screener_quarterly(SYMBOL) if USE_LIVE else generate_demo_dataset()
clean_df = clean_quarterly_data(raw_df)
clean_df.tail()

# %%
diag = compute_diagnostics(clean_df)
print("Scorecard:", diag["summary"]["health_score"], diag["summary"]["health_grade"])
print("Regime   :", diag["summary"]["regime"])
for lvl, msg in diag["flags"]:
    print(f"[{lvl}] {msg}")

# %%
forecast_df = generate_forecasts(clean_df, steps=4)
forecast_df
"""

for rel_path, content in FILES.items():
    path = Path(rel_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

for d in ["data/raw", "data/processed", "reports"]:
    Path(d).mkdir(parents=True, exist_ok=True)

print("Project scaffold created successfully! Ready for VS Code.")