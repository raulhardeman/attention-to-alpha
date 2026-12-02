"""Links each stock to its Wikipedia article and downloads daily page views.

Linking is done in two steps. The pipeline first suggests an article for every
ticker by searching Wikipedia for the company name. You then check each suggestion
by hand and set the column `checked` to yes. Only checked rows are used, because a
wrong article (a person or a common word with the same name) would add pure noise.

When a company renamed its article, put every title in the `article` column,
separated by a vertical bar, for example `Facebook|Meta Platforms`. The views of
all titles are added up.
"""

import re
import time
from difflib import SequenceMatcher
from urllib.parse import quote

import pandas as pd
import requests
import yfinance as yf

from src.config import MAPPING_FILE, PAGEVIEWS_DIR, load_config

PAGEVIEWS_URL = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
                 "{project}/all-access/{agent}/{article}/daily/{start}/{end}")
SEARCH_URL = "https://en.wikipedia.org/w/api.php"
MAPPING_COLUMNS = ["ticker", "company_name", "article", "match", "valid_from", "valid_to", "checked", "note"]

LEGAL_WORDS = re.compile(
    r"\b(inc|incorporated|corp|corporation|co|company|ltd|limited|plc|holdings?|group|"
    r"the|class [a-z]|n\.?v|s\.?a|lp|llc|international)\b\.?")


def _clean(name: str) -> str:
    name = re.sub(r"\(.*?\)", " ", name.lower())
    name = LEGAL_WORDS.sub(" ", name.replace("&", " and "))
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", name).split())


def match_label(company_name: str, article: str) -> str:
    """Says whether a suggested article clearly matches the company name.

    "good" means the cleaned names are almost the same or one contains the other.
    Everything else is marked "check" and deserves a look by hand.
    """
    if not company_name or not article:
        return "check"
    # A title such as "Target (shooting)" or "Ball (disambiguation)" is rarely the company.
    qualifier = re.search(r"\((.*?)\)", article.lower())
    if qualifier and not re.search(r"company|corporation|firm|business|brand|retailer|bank", qualifier.group(1)):
        return "check"
    a, b = _clean(company_name), _clean(article)
    if not a or not b:
        return "check"
    shorter = min(a, b, key=len)
    if a == b or (len(shorter) >= 6 and (a in b or b in a)):
        return "good"
    if SequenceMatcher(None, a, b).ratio() >= 0.85:
        return "good"
    return "check"


def _session(user_agent: str) -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": user_agent})
    return session


def _get_json(session: requests.Session, url: str, params: dict | None = None, tries: int = 5):
    """GET with polite retries for rate limits and server errors."""
    for attempt in range(tries):
        response = session.get(url, params=params, timeout=30)
        if response.status_code == 404:
            return None
        if response.status_code in (429, 500, 502, 503, 504):
            time.sleep(2 ** attempt)
            continue
        response.raise_for_status()
        return response.json()
    raise RuntimeError(f"Giving up on {url} after {tries} tries")


def suggest_mapping(tickers: list[str]) -> pd.DataFrame:
    """Adds a suggested article for every ticker that is not yet in the mapping file."""
    cfg = load_config()["wikimedia"]
    session = _session(cfg["user_agent"])

    if MAPPING_FILE.exists():
        mapping = pd.read_csv(MAPPING_FILE, dtype=str).fillna("")
    else:
        mapping = pd.DataFrame(columns=MAPPING_COLUMNS)

    def save(rows):
        table = pd.concat([mapping, pd.DataFrame(rows, columns=MAPPING_COLUMNS)], ignore_index=True)
        table.sort_values("ticker").to_csv(MAPPING_FILE, index=False)
        return table

    todo = sorted(set(tickers) - set(mapping["ticker"]))
    print(f"Looking up {len(todo)} tickers, this takes a while")
    new_rows = []
    for i, ticker in enumerate(todo, start=1):
        try:
            name = yf.Ticker(ticker).info.get("longName", "")
        except Exception:
            name = ""
        article = ""
        if name:
            result = _get_json(session, SEARCH_URL, {
                "action": "opensearch", "search": name, "limit": 1,
                "namespace": 0, "format": "json"})
            if result and result[1]:
                article = result[1][0]
        new_rows.append({"ticker": ticker, "company_name": name, "article": article,
                         "match": match_label(name, article),
                         "valid_from": "", "valid_to": "", "checked": "no",
                         "note": "" if name else "no company name found, fill in by hand"})
        if i % 50 == 0:
            save(new_rows)  # progress is kept if the run is interrupted
            print(f"{i} of {len(todo)} done")
        time.sleep(0.3)

    mapping = save(new_rows)
    good = sum(r["match"] == "good" for r in new_rows)
    print(f"Added {len(new_rows)} suggestions, {good} look like a clear match. "
          f"Check them in {MAPPING_FILE.name}")
    return mapping


def fetch_pageviews(session: requests.Session, article: str, start: str, end: str,
                    project: str, agent: str) -> pd.Series:
    """Daily views for one article. Days without an entry in the API count as zero."""
    url = PAGEVIEWS_URL.format(project=project, agent=agent,
                               article=quote(article.replace(" ", "_"), safe=""),
                               start=start.replace("-", "") + "00",
                               end=end.replace("-", "") + "00")
    data = _get_json(session, url)
    if not data or not data.get("items"):
        return pd.Series(dtype=float)
    views = pd.Series({pd.to_datetime(item["timestamp"][:8]): item["views"] for item in data["items"]})
    full_range = pd.date_range(views.index.min(), views.index.max(), freq="D")
    return views.reindex(full_range, fill_value=0).astype(float)


def download_attention(end: str | None = None) -> None:
    """Downloads page views for every checked article and stores one file per ticker."""
    cfg = load_config()
    wiki = cfg["wikimedia"]
    start = cfg["sample"]["attention_start"]
    end = end or (pd.Timestamp.today() - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    session = _session(wiki["user_agent"])

    mapping = pd.read_csv(MAPPING_FILE, dtype=str).fillna("")
    checked = mapping[mapping["checked"].str.lower() == "yes"]
    print(f"{len(checked)} of {len(mapping)} tickers have a checked article")

    for row in checked.itertuples():
        out = PAGEVIEWS_DIR / f"{row.ticker}.csv"
        if out.exists():
            continue  # already downloaded, delete the file to refresh it
        series = [fetch_pageviews(session, title.strip(), start, end, wiki["project"], wiki["agent"])
                  for title in row.article.split("|") if title.strip()]
        series = [s for s in series if not s.empty]
        if not series:
            print(f"No page views found for {row.ticker} ({row.article})")
            continue
        total = pd.concat(series, axis=1).sum(axis=1, min_count=1)
        frame = total.rename("views").to_frame()
        frame.index.name = "date"
        frame["downloaded_on"] = pd.Timestamp.today().strftime("%Y-%m-%d")
        frame.to_csv(out)
        time.sleep(0.1)


def load_pageviews() -> pd.DataFrame:
    """All downloaded page views as one table, one column per ticker."""
    columns = {}
    for file in sorted(PAGEVIEWS_DIR.glob("*.csv")):
        columns[file.stem] = pd.read_csv(file, index_col="date", parse_dates=True)["views"]
    return pd.DataFrame(columns).sort_index()
