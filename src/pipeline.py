"""Runs the data steps one at a time, for example `python -m src.pipeline prices`."""

import argparse

import pandas as pd

from src.config import DATA_PROCESSED, ensure_dirs, load_config


def build_panel() -> pd.DataFrame:
    """One row per stock per month with everything the strategy needs."""
    from src.data_attention import load_pageviews
    from src.data_prices import load_prices
    from src.signals import abnormal_attention, momentum, monthly_returns, monthly_views

    cfg = load_config()
    sig = cfg["signals"]
    prices = load_prices()

    returns = monthly_returns(prices)
    mom = momentum(returns, sig["momentum_lookback"], sig["momentum_skip"], sig["momentum_max_missing"])
    month_end_price = prices.resample("ME").last()
    history = returns.notna().cumsum()

    views = monthly_views(load_pageviews(), sig["attention_drop_last_days"])
    aa = abnormal_attention(views, sig["attention_window"])

    def long(frame: pd.DataFrame, name: str) -> pd.Series:
        return frame.stack().rename(name)

    panel = pd.concat([
        long(month_end_price, "price"),
        long(returns, "ret"),
        long(returns.shift(-1), "ret_next"),   # for research only, never used as a signal
        long(history, "months_of_history"),
        long(mom, "momentum"),
        long(views, "views"),
        long(aa, "aa"),
    ], axis=1)
    panel.index.names = ["month_end", "ticker"]
    panel = panel.reset_index()

    members = pd.read_csv(DATA_PROCESSED / "members_monthly.csv", parse_dates=["month_end"])
    panel = members.merge(panel, on=["month_end", "ticker"], how="left")

    uni = cfg["universe"]
    panel["eligible"] = (
        (panel["price"] > uni["min_price"])
        & (panel["months_of_history"] >= uni["min_history_months"])
        & panel["momentum"].notna()
        & panel["aa"].notna()
    )
    out = DATA_PROCESSED / "panel_monthly.csv"
    panel.to_csv(out, index=False)
    print(f"Saved {len(panel)} rows to {out.name}, {panel['eligible'].sum()} eligible stock months")
    return panel


def main() -> None:
    parser = argparse.ArgumentParser(description="Attention to Alpha data pipeline")
    parser.add_argument("step", choices=["factors", "universe", "prices", "mapping",
                                         "attention", "panel", "coverage"])
    step = parser.parse_args().step
    ensure_dirs()

    if step == "factors":
        from src.data_factors import download_factors
        download_factors()
    elif step == "universe":
        from src.data_universe import build_universe
        build_universe()
    elif step == "prices":
        from src.data_prices import download_universe_prices
        download_universe_prices()
    elif step == "mapping":
        from src.data_attention import suggest_mapping
        from src.data_prices import load_prices
        # Only stocks with price data can ever be traded, so only those need an article.
        suggest_mapping(load_prices().columns.tolist())
    elif step == "attention":
        from src.data_attention import download_attention
        download_attention()
    elif step == "panel":
        build_panel()
    elif step == "coverage":
        from src.coverage import coverage_report
        coverage_report()


if __name__ == "__main__":
    main()
