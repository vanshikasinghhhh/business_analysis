# %% [markdown]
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
