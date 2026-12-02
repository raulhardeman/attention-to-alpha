"""Downloads the Fama French five factors, the momentum factor and the risk free rate.

The Kenneth French Data Library publishes zipped CSV files in percent. This module
turns them into tidy tables in decimals, one for monthly and one for daily data.
"""

import io
import zipfile

import pandas as pd
import requests

from src.config import DATA_RAW

BASE_URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"

FILES = {
    "monthly": ["F-F_Research_Data_5_Factors_2x3_CSV.zip", "F-F_Momentum_Factor_CSV.zip"],
    "daily": ["F-F_Research_Data_5_Factors_2x3_daily_CSV.zip", "F-F_Momentum_Factor_daily_CSV.zip"],
}


def parse_french_csv(text: str, freq: str) -> pd.DataFrame:
    """Reads the first data block of a French CSV file.

    Monthly dates look like 202401 and daily dates like 20240102. The monthly files
    also contain a block of annual data further down, which is skipped because its
    dates have only four digits.
    """
    date_length = 6 if freq == "monthly" else 8
    header = None
    rows = []
    for line in text.splitlines():
        parts = [p.strip() for p in line.split(",")]
        first = parts[0]
        if first.isdigit() and len(first) == date_length:
            rows.append(parts)
        elif rows:
            break  # the first data block has ended
        elif len(parts) > 1 and first == "" and any(parts[1:]):
            header = parts[1:]

    if header is None or not rows:
        raise ValueError("No data block found in the French CSV file")

    frame = pd.DataFrame(rows, columns=["date"] + header)
    date_format = "%Y%m" if freq == "monthly" else "%Y%m%d"
    frame["date"] = pd.to_datetime(frame["date"], format=date_format)
    if freq == "monthly":
        frame["date"] = frame["date"] + pd.offsets.MonthEnd(0)
    frame = frame.set_index("date").apply(pd.to_numeric, errors="coerce") / 100
    frame.columns = [c.replace("Mkt-RF", "MKT").replace("Mom", "MOM").strip() for c in frame.columns]
    return frame


def download_zip_text(filename: str) -> str:
    response = requests.get(BASE_URL + filename, timeout=60)
    response.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(response.content)) as z:
        inner = z.namelist()[0]
        return z.read(inner).decode("latin-1")


def download_factors() -> None:
    for freq, filenames in FILES.items():
        parts = [parse_french_csv(download_zip_text(name), freq) for name in filenames]
        factors = parts[0].join(parts[1], how="inner")
        out = DATA_RAW / f"factors_{freq}.csv"
        factors.to_csv(out)
        print(f"Saved {len(factors)} {freq} rows to {out.name}, "
              f"{factors.index.min():%Y-%m-%d} to {factors.index.max():%Y-%m-%d}")
