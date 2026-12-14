import argparse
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
