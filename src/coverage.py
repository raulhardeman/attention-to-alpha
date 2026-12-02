"""Shows how complete the data is, per year.

This is the first check on survivorship bias. If many index members of a year have
no price data, the backtest for that year leans on the stocks that survived, and
the results will look better than reality.
"""

import pandas as pd

from src.config import DATA_PROCESSED, MAPPING_FILE, PAGEVIEWS_DIR
from src.data_prices import load_prices


def coverage_report() -> pd.DataFrame:
    members = pd.read_csv(DATA_PROCESSED / "members_monthly.csv", parse_dates=["month_end"])
    prices = load_prices()
    mapping = pd.read_csv(MAPPING_FILE, dtype=str).fillna("") if MAPPING_FILE.exists() else pd.DataFrame(columns=["ticker", "checked"])
    checked = set(mapping.loc[mapping["checked"].str.lower() == "yes", "ticker"])
    with_views = {f.stem for f in PAGEVIEWS_DIR.glob("*.csv")}
    with_prices = set(prices.columns)

    # A member without a usable ticker still counts as a member, just without prices.
    members["ticker"] = members["ticker"].fillna("gone:" + members["member_id"])
    members["year"] = members["month_end"].dt.year
    rows = []
    for year, group in members.groupby("year"):
        tickers = set(group["ticker"])
        rows.append({
            "year": year,
            "members": len(tickers),
            "with_prices": len(tickers & with_prices),
            "with_checked_article": len(tickers & checked),
            "with_page_views": len(tickers & with_views),
        })
    report = pd.DataFrame(rows)
    report["price_coverage_pct"] = (100 * report["with_prices"] / report["members"]).round(1)
    report["attention_coverage_pct"] = (100 * report["with_page_views"] / report["members"]).round(1)

    missing = members[~members["ticker"].isin(with_prices)]
    missing = missing.groupby("member_id")["month_end"].agg(first_month="min", last_month="max").reset_index()

    report.to_csv(DATA_PROCESSED / "coverage_by_year.csv", index=False)
    missing.to_csv(DATA_PROCESSED / "members_without_prices.csv", index=False)
    print(report.to_string(index=False))
    print(f"\n{len(missing)} members have no price data, listed in members_without_prices.csv")
    return report
