"""Momentum and abnormal public attention (AA), exactly as described in strategy.md."""

import numpy as np
import pandas as pd


def monthly_returns(daily_prices: pd.DataFrame) -> pd.DataFrame:
    """Monthly returns from the last available price of each month."""
    month_end_prices = daily_prices.resample("ME").last()
    return month_end_prices.pct_change(fill_method=None)


def momentum(returns: pd.DataFrame, lookback: int = 12, skip: int = 1, max_missing: int = 1) -> pd.DataFrame:
    """Cumulative return from month t-lookback up to and including month t-skip.

    With the defaults this is months t-12 to t-1. A stock with more than
    max_missing missing months in the window gets no momentum.
    """
    window = lookback - skip + 1
    log_returns = np.log1p(returns).shift(skip)
    total = log_returns.rolling(window, min_periods=window - max_missing).sum()
    return np.expm1(total)


def monthly_views(daily_views: pd.DataFrame, drop_last_days: int = 2, min_days: int = 15) -> pd.DataFrame:
    """Average daily views per month, leaving out the last calendar days of each month.

    Dropping the last days makes sure the data is available on the last trading day
    of the month, when the portfolio is rebalanced.
    """
    days_in_month = daily_views.index.days_in_month
    keep = daily_views.index.day <= days_in_month - drop_last_days
    usable = daily_views[keep]
    average = usable.resample("ME").mean()
    counts = usable.resample("ME").count()
    return average.where(counts >= min_days)


def abnormal_attention(views: pd.DataFrame, window: int = 12) -> pd.DataFrame:
    """Z score of log(1 + views) in month t against the previous `window` months."""
    log_views = np.log1p(views)
    history = log_views.shift(1).rolling(window, min_periods=window)
    mean = history.mean()
    std = history.std()
    aa = (log_views - mean) / std
    return aa.where(std > 0)
