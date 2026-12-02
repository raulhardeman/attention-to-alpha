"""Downloads daily adjusted closing prices from Yahoo Finance.

Yahoo Finance often has no data for stocks that were delisted. Every ticker that
fails is written to a log, which feeds the coverage report. CRSP data will replace
this module once WRDS access is arranged.
"""

import time

import pandas as pd
import yfinance as yf

from src.config import DATA_PROCESSED, DATA_RAW

PRICES_FILE = DATA_RAW / "prices_daily.csv"
FAILED_FILE = DATA_RAW / "prices_failed.csv"


def download_prices(tickers: list[str], start: str = "2013-01-01", batch_size: int = 100) -> pd.DataFrame:
    tickers = sorted(set(tickers))
    frames, failed = [], []
    for i in range(0, len(tickers), batch_size):
        batch = tickers[i:i + batch_size]
        for attempt in range(3):
            try:
                data = yf.download(batch, start=start, auto_adjust=True,
                                   progress=False, threads=True)["Close"]
                break
            except Exception as error:  # network hiccups, rate limits
                print(f"Batch {i // batch_size + 1} failed ({error}), retrying")
                time.sleep(5 * (attempt + 1))
        else:
            failed.extend(batch)
            continue
        if isinstance(data, pd.Series):
            data = data.to_frame(batch[0])
        empty = [t for t in batch if t not in data.columns or data[t].dropna().empty]
        failed.extend(empty)
        frames.append(data.drop(columns=[t for t in empty if t in data.columns]))
        print(f"Batch {i // batch_size + 1}: {len(batch) - len(empty)} of {len(batch)} tickers with data")

    prices = pd.concat(frames, axis=1).sort_index()
    prices.index.name = "date"
    prices.to_csv(PRICES_FILE)
    pd.Series(sorted(failed), name="ticker").to_csv(FAILED_FILE, index=False)
    print(f"Saved prices for {prices.shape[1]} tickers, {len(failed)} without data")
    return prices


def download_universe_prices() -> pd.DataFrame:
    members = pd.read_csv(DATA_PROCESSED / "members_monthly.csv")
    return download_prices(members["ticker"].unique().tolist())


def load_prices() -> pd.DataFrame:
    return pd.read_csv(PRICES_FILE, index_col="date", parse_dates=True)
