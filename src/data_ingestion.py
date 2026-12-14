import re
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
