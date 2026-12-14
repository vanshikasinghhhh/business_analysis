import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# 1. Render Title & UI immediately before heavy imports or network calls
st.set_page_config(page_title="Business Performance Diagnosis", layout="wide")
st.title("Business Performance Diagnosis Engine")
st.caption("Quarterly Financial Analytics, Health Scoring & Forecasting (Screener.in / BSE India)")

from src.data_ingestion import fetch_screener_quarterly, load_from_csv, generate_demo_dataset
from src.data_cleaning import clean_quarterly_data
from src.diagnostics import compute_diagnostics
from src.report_generator import build_markdown_report

# --- Sidebar Controls ---
st.sidebar.header("1. Data Source")
source_mode = st.sidebar.radio(
    "Choose Input Method",
    ["Offline Demo Dataset", "Fetch Live (Screener.in)", "Upload CSV"],
)

raw_df, meta = None, None

if source_mode == "Offline Demo Dataset":
    raw_df, meta = generate_demo_dataset()

elif source_mode == "Fetch Live (Screener.in)":
    symbol = st.sidebar.text_input("NSE / BSE Symbol", value="TCS").strip().upper()
    consolidated = st.sidebar.checkbox("Prefer Consolidated Statements", value=True)
    if st.sidebar.button("Fetch & Run Diagnosis", type="primary"):
        try:
            with st.spinner(f"Fetching quarterly results for {symbol} from Screener.in..."):
                raw_df, meta = fetch_screener_quarterly(symbol, consolidated=consolidated)
                st.session_state["loaded_data"] = (raw_df, meta)
        except Exception as e:
            st.error(f"Could not fetch live data: {e}")
            st.info("Tip: Switch to 'Offline Demo Dataset' or 'Upload CSV' if Screener.in is blocked.")
    if "loaded_data" in st.session_state and raw_df is None:
        raw_df, meta = st.session_state["loaded_data"]
    if raw_df is None:
        st.info("Enter an NSE/BSE symbol on the left (e.g., `TCS`, `INFY`, `RELIANCE`) and click **Fetch & Run Diagnosis**.")
        st.stop()

elif source_mode == "Upload CSV":
    uploaded = st.sidebar.file_uploader("Upload Quarterly CSV", type=["csv"])
    comp_name = st.sidebar.text_input("Company Name", value="Custom Company")
    if uploaded is not None:
        raw_df, meta = load_from_csv(uploaded, company_name=comp_name)
    else:
        st.info("Upload a Screener/BSE quarterly CSV file from the left sidebar.")
        st.stop()

# --- Run Cleaning & Diagnostics ---
clean_df = clean_quarterly_data(raw_df)
if clean_df.empty:
    st.error("Could not parse quarterly columns from the dataset.")
    st.dataframe(raw_df)
    st.stop()

diag = compute_diagnostics(clean_df)
d = diag["df"]
s = diag["summary"]

# --- Header Metrics ---
st.subheader(f"{meta['company_name']} ({meta['symbol']}) — {meta['statement_type']}")
st.markdown(f"**Operating Regime:** `{s['regime']}` | **Latest Quarter:** `{s['latest_quarter']}`")

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Health Score", f"{s['health_score']} / 100", s["health_grade"])
c2.metric(
    "TTM Revenue (Cr)",
    f"₹{s['ttm_sales']:,.0f}" if s["ttm_sales"] == s["ttm_sales"] else "N/A",
    f"{s['latest_sales_yoy_pct']:.1f}% YoY" if s["latest_sales_yoy_pct"] == s["latest_sales_yoy_pct"] else None,
)
c3.metric(
    "TTM Net Profit (Cr)",
    f"₹{s['ttm_net_profit']:,.0f}" if s["ttm_net_profit"] == s["ttm_net_profit"] else "N/A",
    f"{s['latest_pat_yoy_pct']:.1f}% YoY" if s["latest_pat_yoy_pct"] == s["latest_pat_yoy_pct"] else None,
)
c4.metric(
    "TTM OPM %",
    f"{s['ttm_opm_pct']:.1f}%" if s["ttm_opm_pct"] == s["ttm_opm_pct"] else "N/A",
    f"{s['opm_delta_bps']:+.0f} bps (4Q)",
)
c5.metric(
    "Other Inc / PBT",
    f"{s['latest_oi_pct_pbt']:.1f}%" if s["latest_oi_pct_pbt"] == s["latest_oi_pct_pbt"] else "N/A",
)

# --- Tabs ---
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

# Lazy-load forecasting so startup never hangs
from src.forecasting import generate_forecasts
forecast_df = generate_forecasts(clean_df, steps=4)

with tab3:
    fig_fc = go.Figure()
    fig_fc.add_trace(go.Scatter(x=d["Quarter"], y=d["sales"], name="Historical Revenue", mode="lines+markers"))
    fig_fc.add_trace(go.Scatter(x=forecast_df["Quarter"], y=forecast_df["Sales_Forecast"], name="Revenue Forecast", mode="lines+markers", line=dict(dash="dash", color="#EF4444")))
    fig_fc.add_trace(go.Scatter(
        x=list(forecast_df["Quarter"]) + list(forecast_df["Quarter"][::-1]),
        y=list(forecast_df["Sales_Upper_90"]) + list(forecast_df["Sales_Lower_90"][::-1]),
        fill="toself", fillcolor="rgba(239,68,68,0.15)", line=dict(color="rgba(255,255,255,0)"),
        name="90% Confidence Band",
    ))
    fig_fc.update_layout(title=f"4-Quarter Revenue Projection ({forecast_df['Sales_Method'].iloc[0]})", height=400)
    st.plotly_chart(fig_fc, use_container_width=True)
    st.dataframe(forecast_df, use_container_width=True)

with tab4:
    md_report = build_markdown_report(meta, diag, forecast_df)
    st.download_button("Download Executive Report (Markdown)", data=md_report, file_name=f"{meta['symbol']}_diagnosis_report.md")
    st.download_button("Download Processed Dataset (CSV)", data=d.to_csv(index=False), file_name=f"{meta['symbol']}_diagnostics.csv")
    st.dataframe(d, use_container_width=True)