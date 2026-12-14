# Business Performance Diagnosis

An end-to-end financial analytics, diagnostics, and forecasting pipeline for evaluating publicly listed companies using quarterly financial data (sourced from **Screener.in** / **BSE India**).

This project automates the full workflow—from data ingestion and cleaning to root-cause performance diagnostics, forward forecasting, automated report generation, and interactive visual exploration via **Streamlit**.

---

## Project Structure

```text
business diagnosis/
├── data/
│   ├── raw/                     # Raw quarterly financial datasets (CSV / scraped exports)
│   └── processed/               # Cleaned, standardized time-series datasets
├── reports/                     # Generated diagnostic reports & summaries
├── src/
│   ├── __init__.py
│   ├── data_ingestion.py        # Fetch / load quarterly financial data (Screener.in / local CSV)
│   ├── data_cleaning.py         # Normalize line items, parse dates, compute ratios & TTM metrics
│   ├── diagnostics.py           # Performance diagnosis, variance analysis, red-flag & health checks
│   ├── forecasting.py           # Time-series forecasting for revenue, margins, and profitability
│   └── report_generator.py      # Automated executive diagnostic report generation
├── app.py                       # Interactive Streamlit dashboard
├── explore_interactive.py       # Interactive exploratory analysis script
├── run_pipeline.py              # End-to-end automated pipeline runner
├── setup_project.py             # Project directory & environment initialization script
├── requirements.txt             # Python dependencies
├── .gitignore
└── README.md


Key Modules & Workflow

Data Ingestion (src/data_ingestion.py)
Loads quarterly financial statements from local files (data/raw/) or fetches public quarterly tables (Screener.in / BSE India format).
Data Cleaning & Feature Engineering (src/data_cleaning.py)
Standardizes financial line items (Sales, Expenses, Operating Profit, OPM %, Other Income, Interest, Depreciation, PBT, Tax %, Net Profit, EPS).
Parses quarterly timestamps, handles missing/formatted values, and derives YoY, QoQ, and Trailing Twelve Months (TTM) metrics alongside operating & coverage ratios.
Business Performance Diagnostics (src/diagnostics.py)
Evaluates operational vs. non-operational performance drivers.
Identifies key financial red flags (e.g., margin compression, rising finance costs, over-reliance on non-operating income) and computes overall business health indicators.
Financial Forecasting (src/forecasting.py)
Projects near-term revenue, operating margin, and profitability trajectories based on historical quarterly trends.
Automated Reporting (src/report_generator.py)
Compiles diagnostic findings, key metrics, and forecasts into structured reports saved under reports/.
Interactive Exploration & Dashboard (explore_interactive.py, app.py)
explore_interactive.py: Scripted interactive exploration of trends and ratios.
app.py: Full Streamlit web application for exploring quarterly financials, diagnostic alerts, and forecasts visually.


