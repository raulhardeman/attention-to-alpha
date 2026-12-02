import pandas as pd
import pytest

from src.data_factors import parse_french_csv
from src.data_universe import monthly_members, price_ticker

FRENCH_MONTHLY = """This file was created by CMPT_ME_BEME_RETS using the 202410 CRSP database.
The 1-month TBill rate data until 202405 are from Ibbotson Associates.

,Mkt-RF,SMB,HML,RMW,CMA,RF
202401,   0.70,  -5.09,  -2.38,   0.68,  -0.97,   0.47
202402,   5.06,  -0.78,  -3.49,  -1.97,  -2.17,   0.42

 Annual Factors: January-December
,Mkt-RF,SMB,HML,RMW,CMA,RF
2023,  21.69,  -3.08,  -14.27,  2.53, -12.71,   5.01
"""


def test_french_parser_reads_first_block_in_decimals():
    frame = parse_french_csv(FRENCH_MONTHLY, "monthly")
    assert list(frame.columns) == ["MKT", "SMB", "HML", "RMW", "CMA", "RF"]
    assert len(frame) == 2
    assert frame.index[0] == pd.Timestamp("2024-01-31")
    assert frame.loc["2024-02-29", "MKT"] == pytest.approx(0.0506)


def test_price_ticker_handles_share_classes_and_reused_tickers():
    assert price_ticker("BRK.B") == "BRK-B"
    assert price_ticker("ABC-199708") == "ABC"
    assert price_ticker(" AAPL ") == "AAPL"


def test_monthly_members_uses_latest_list_on_or_before_month_end():
    changes = pd.DataFrame({
        "date": pd.to_datetime(["2020-01-10", "2020-02-20"]),
        "tickers": ["AAA,BBB", "AAA,CCC"],
    })
    members = monthly_members(changes, "2020-01-31", "2020-03-31")
    by_month = members.groupby("month_end")["ticker"].apply(set)
    assert by_month[pd.Timestamp("2020-01-31")] == {"AAA", "BBB"}
    assert by_month[pd.Timestamp("2020-02-29")] == {"AAA", "CCC"}
    assert by_month[pd.Timestamp("2020-03-31")] == {"AAA", "CCC"}


def test_price_ticker_translates_renamed_companies():
    aliases = {"ANTM": "ELV", "BLL": "BALL"}
    assert price_ticker("ANTM", aliases) == "ELV"
    assert price_ticker("BLL-201801", aliases) == "BALL"
    assert price_ticker("AAPL", aliases) == "AAPL"


def test_monthly_members_applies_aliases_but_keeps_member_id():
    changes = pd.DataFrame({"date": pd.to_datetime(["2020-01-10"]), "tickers": ["ANTM,AAA"]})
    members = monthly_members(changes, "2020-01-31", "2020-01-31", {"ANTM": "ELV"})
    row = members[members["member_id"] == "ANTM"].iloc[0]
    assert row["ticker"] == "ELV"


def test_match_label_accepts_clear_matches_and_flags_doubtful_ones():
    from src.data_attention import match_label
    assert match_label("Apple Inc.", "Apple Inc.") == "good"
    assert match_label("The Coca-Cola Company", "The Coca-Cola Company") == "good"
    assert match_label("Alphabet Inc.", "Alphabet Inc.") == "good"
    assert match_label("Johnson & Johnson", "Johnson & Johnson") == "good"
    assert match_label("Ball Corporation", "Ball (disambiguation)") == "check"
    assert match_label("Target Corporation", "") == "check"
    from src.data_attention import match_label as m
    assert m("Target Corporation", "Target (shooting)") == "check"
    assert m("Amazon.com, Inc.", "Amazon (company)") == "good"
