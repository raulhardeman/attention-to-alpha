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

    # Batch downloads sometimes fail for a stock that does exist. All failures get
    # one more try together, after a short pause, before they count as missing.
    if failed:
        print(f"Trying {len(failed)} failed tickers once more after a short pause")
        time.sleep(15)
        try:
            retry = yf.download(failed, start=start, auto_adjust=True,
                                progress=False, threads=False)["Close"]
            if isinstance(retry, pd.Series):
                retry = retry.to_frame(failed[0])
            recovered = [t for t in failed if t in retry.columns and not retry[t].dropna().empty]
            if recovered:
                frames.append(retry[recovered])
                print(f"Second try worked for {', '.join(recovered)}")
            failed = [t for t in failed if t not in recovered]
        except Exception as error:
            print(f"Second try failed ({error}), keeping the first result")

    prices = pd.concat(frames, axis=1).sort_index()
    prices = prices.loc[:, ~prices.columns.duplicated()]
    prices.index.name = "date"
    prices.to_csv(PRICES_FILE)
    pd.Series(sorted(failed), name="ticker").to_csv(FAILED_FILE, index=False)
    print(f"Saved prices for {prices.shape[1]} tickers, {len(failed)} without data")
    return prices


def download_universe_prices() -> pd.DataFrame:
    members = pd.read_csv(DATA_PROCESSED / "members_monthly.csv")
    tickers = members["ticker"].dropna().unique().tolist()
    return download_prices([t for t in tickers if t])


def load_prices() -> pd.DataFrame:
    return pd.read_csv(PRICES_FILE, index_col="date", parse_dates=True)
