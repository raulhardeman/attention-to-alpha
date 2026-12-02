"""Turns the historical S&P 500 member list into one row per member per month end."""

import re

import pandas as pd

from src.config import DATA_MAPPING, DATA_PROCESSED, MEMBERS_FILE

ALIASES_FILE = DATA_MAPPING / "ticker_aliases.csv"

# Tickers that were reused by a different company get a suffix such as ABC-199708
# in the member list. That suffix is kept as the identifier, but removed when the
# ticker is used to download prices.
REUSED_SUFFIX = re.compile(r"-\d{6}$")


def load_aliases(path=ALIASES_FILE) -> dict[str, str]:
    """Old tickers of companies that still exist under a new ticker.

    Yahoo Finance stores the full price history under the new ticker, so an old
    ticker such as ANTM (Anthem) is looked up as ELV (Elevance Health). An empty new
    ticker means the company is gone and its old ticker now belongs to another
    security, so no prices should be downloaded for it.
    """
    if not path.exists():
        return {}
    table = pd.read_csv(path, dtype=str).fillna("")
    return dict(zip(table["old_ticker"].str.strip(), table["new_ticker"].str.strip()))


def price_ticker(member_id: str, aliases: dict[str, str] | None = None) -> str:
    """Converts a member identifier to the ticker Yahoo Finance expects."""
    ticker = REUSED_SUFFIX.sub("", member_id.strip())
    ticker = (aliases or {}).get(ticker, ticker)
    return ticker.replace(".", "-")  # an empty result means: no usable ticker  # BRK.B becomes BRK-B


def load_member_changes(path=MEMBERS_FILE) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            f"{path} is missing. See data/raw/README.md for where to download it."
        )
    raw = pd.read_csv(path)
    raw["date"] = pd.to_datetime(raw["date"])
    return raw.sort_values("date")


def monthly_members(changes: pd.DataFrame, start: str, end: str,
                    aliases: dict[str, str] | None = None) -> pd.DataFrame:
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
                rows.append((month_end, member_id, price_ticker(member_id, aliases)))
    return pd.DataFrame(rows, columns=["month_end", "member_id", "ticker"])


def build_universe(start: str = "2014-01-31", end: str | None = None) -> pd.DataFrame:
    end = end or pd.Timestamp.today().strftime("%Y-%m-%d")
    members = monthly_members(load_member_changes(), start, end, load_aliases())
    out = DATA_PROCESSED / "members_monthly.csv"
    members.to_csv(out, index=False)
    print(f"Saved {len(members)} member months for {members['ticker'].nunique()} tickers to {out.name}")
    return members
