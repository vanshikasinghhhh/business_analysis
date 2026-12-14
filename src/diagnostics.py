import numpy as np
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
