from pathlib import Path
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
