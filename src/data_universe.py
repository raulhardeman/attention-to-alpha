"""Turns the historical S&P 500 member list into one row per member per month end."""

import re

import pandas as pd

from src.config import DATA_PROCESSED, MEMBERS_FILE

# Tickers that were reused by a different company get a suffix such as ABC-199708
# in the member list. That suffix is kept as the identifier, but removed when the
# ticker is used to download prices.
REUSED_SUFFIX = re.compile(r"-\d{6}$")


def price_ticker(member_id: str) -> str:
    """Converts a member identifier to the ticker Yahoo Finance expects."""
    ticker = REUSED_SUFFIX.sub("", member_id.strip())
    return ticker.replace(".", "-")  # BRK.B becomes BRK-B


def load_member_changes(path=MEMBERS_FILE) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            f"{path} is missing. See data/raw/README.md for where to download it."
        )
    raw = pd.read_csv(path)
    raw["date"] = pd.to_datetime(raw["date"])
    return raw.sort_values("date")


def monthly_members(changes: pd.DataFrame, start: str, end: str) -> pd.DataFrame:
    """For every month end, takes the most recent member list on or before that date."""
    month_ends = pd.date_range(start, end, freq="ME")
    lists = changes.set_index("date")["tickers"]
    rows = []
    for month_end in month_ends:
        known = lists.loc[:month_end]
        if known.empty:
            continue
        for member_id in known.iloc[-1].split(","):
            member_id = member_id.strip()
            if member_id:
                rows.append((month_end, member_id, price_ticker(member_id)))
    return pd.DataFrame(rows, columns=["month_end", "member_id", "ticker"])


def build_universe(start: str = "2014-01-31", end: str | None = None) -> pd.DataFrame:
    end = end or pd.Timestamp.today().strftime("%Y-%m-%d")
    members = monthly_members(load_member_changes(), start, end)
    out = DATA_PROCESSED / "members_monthly.csv"
    members.to_csv(out, index=False)
    print(f"Saved {len(members)} member months for {members['ticker'].nunique()} tickers to {out.name}")
    return members
