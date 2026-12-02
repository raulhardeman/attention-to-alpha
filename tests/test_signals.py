import numpy as np
import pandas as pd
import pytest

from src.signals import abnormal_attention, momentum, monthly_returns, monthly_views


def test_monthly_returns_use_last_price_of_month():
    dates = pd.to_datetime(["2020-01-15", "2020-01-31", "2020-02-10", "2020-02-28"])
    prices = pd.DataFrame({"A": [90.0, 100.0, 105.0, 110.0]}, index=dates)
    returns = monthly_returns(prices)
    assert returns.loc["2020-02-29", "A"] == pytest.approx(0.10)


def test_momentum_covers_t_minus_12_to_t_minus_1_and_skips_month_t():
    index = pd.date_range("2020-01-31", periods=14, freq="ME")
    returns = pd.DataFrame({"A": 0.01}, index=index)
    returns.iloc[-1] = 0.50          # month t must not count
    mom = momentum(returns)
    assert mom.iloc[-1, 0] == pytest.approx(1.01 ** 12 - 1)


def test_momentum_allows_one_missing_month_but_not_two():
    index = pd.date_range("2020-01-31", periods=13, freq="ME")
    one_gap = pd.DataFrame({"A": 0.01}, index=index)
    one_gap.iloc[3] = np.nan
    two_gaps = one_gap.copy()
    two_gaps.iloc[4] = np.nan
    assert not np.isnan(momentum(one_gap).iloc[-1, 0])
    assert np.isnan(momentum(two_gaps).iloc[-1, 0])


def test_monthly_views_leave_out_last_two_days():
    days = pd.date_range("2021-01-01", "2021-01-31", freq="D")
    views = pd.DataFrame({"A": 10.0}, index=days)
    views.loc["2021-01-30":"2021-01-31", "A"] = 10_000.0   # a spike on the last two days
    assert monthly_views(views).iloc[0, 0] == pytest.approx(10.0)


def test_abnormal_attention_is_a_z_score_against_the_previous_12_months():
    index = pd.date_range("2020-01-31", periods=13, freq="ME")
    base = np.array([100, 110, 90, 105, 95, 100, 120, 80, 100, 110, 90, 100, 300], dtype=float)
    views = pd.DataFrame({"A": base}, index=index)
    logs = np.log1p(base)
    expected = (logs[-1] - logs[:12].mean()) / logs[:12].std(ddof=1)
    assert abnormal_attention(views).iloc[-1, 0] == pytest.approx(expected)


def test_abnormal_attention_is_missing_when_views_never_change():
    index = pd.date_range("2020-01-31", periods=13, freq="ME")
    views = pd.DataFrame({"A": 50.0}, index=index)
    assert np.isnan(abnormal_attention(views).iloc[-1, 0])
