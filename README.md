# Attention to Alpha

Can you make money by avoiding the stocks everybody is suddenly talking about? This project turns that question into a real investment strategy, tests it on ten years of data and checks whether it still holds up after trading costs.

## The question

In my bachelor thesis I studied how attention on Reddit's r/WallStreetBets relates to stock mispricing. Stocks that get a sudden wave of attention from retail investors are often pushed above their fair value and fall back later. This project asks whether that insight is strong enough to invest on.

## The strategy

Every month the strategy buys the 20 S&P 500 stocks that performed best over the past year. That part is a classic called momentum. Winners tend to keep winning for a while, a pattern first documented by Jegadeesh and Titman (1993).

The twist is that it skips winners whose Wikipedia page suddenly got far more visitors than usual. A spike in page views is a sign of public attention, and earlier research suggests that stocks which rise on a wave of attention tend to give back part of their gains, while stocks that rise quietly keep going (Da, Engelberg and Gao, 2011; Da, Gurun and Warachka, 2014).

On top of that, the strategy holds less in stocks and more in cash when a volatility model expects a turbulent month. Momentum is known for sharp crashes in nervous markets, and scaling down ahead of those periods has helped in the past (Barroso and Santa-Clara, 2015; Daniel and Moskowitz, 2016).

The strategy only buys stocks, trades once a month and sticks to large companies. That keeps it simple enough to run at an ordinary broker, which is the point. I want to know if this is something I could actually invest in myself.

## How I test it

Each of the three parts is tested on its own, so I can see which part adds value and which does not.

| Portfolio | What it shows |
| --- | --- |
| The S&P 500 itself, value weighted and equal weighted | What you get by doing nothing special |
| Plain momentum, the top 20 winners | What the classic strategy delivers |
| Momentum without the hyped winners | Whether the attention filter helps |
| Plain momentum with the cash overlay | Whether the overlay helps |
| Momentum without hyped winners, with the overlay | The full strategy |

The data is split into three periods. I build the strategy on July 2016 to 2020, pick the volatility model on 2021 and 2022, and then run it exactly once on 2023 to 2026 without changing anything afterwards. That last period shows how the strategy would have done on data it had never seen. Every result is measured after realistic trading costs.

The full set of rules, from how the signals are calculated to what happens when a stock leaves the index, is written out in [strategy.md](strategy.md).

## What makes this harder than it looks

Wikipedia page views measure public attention in general, not only attention from investors. A company can trend because of a scandal or a product launch. The project therefore talks about public attention, and checks the results against Google Trends as a second measure.

Free price data misses many stocks that later disappeared through bankruptcy or a takeover. A backtest without them looks better than reality. The pipeline produces a coverage report that shows per year how many index members are missing, so this bias is visible instead of hidden. Companies that only changed their ticker, such as Anthem becoming Elevance Health, are not lost. A translation table in `data/mapping/ticker_aliases.csv` links the old ticker to the new one.

Ten years of monthly data is not much. A small effect is hard to separate from luck, so the results are corrected for the number of versions I tried. Every version goes into `logs/variants.csv`, including the ones that did not work.

## Results

Coming soon. This section will show the performance of each portfolio, the main charts and what I concluded.

## Data

| Data | Source |
| --- | --- |
| Daily stock prices | Yahoo Finance through the yfinance package |
| S&P 500 members over time | A public list of index members per date |
| Daily Wikipedia page views, from July 2015 | Wikimedia Pageviews API |
| Fama French factors and the risk free rate | Kenneth French Data Library |

## Run it yourself

You need Python 3.11 or newer.

```bash
git clone https://github.com/<your-username>/attention-to-alpha.git
cd attention-to-alpha
python -m venv .venv
source .venv/bin/activate        # on Windows use .venv\Scripts\activate
pip install -r requirements.txt
```

Download the list of S&P 500 members as described in [data/raw/README.md](data/raw/README.md). Then run the steps in this order.

```bash
python -m src.pipeline factors       # Fama French factors and the risk free rate
python -m src.pipeline universe      # index members per month
python -m src.pipeline prices        # daily prices for every stock that was ever a member
python -m src.pipeline mapping       # suggests a Wikipedia article per stock, checked by hand
python -m src.pipeline attention     # daily page views for every checked article
python -m src.pipeline panel         # one table with returns, momentum and attention per stock per month
python -m src.pipeline coverage      # how many stocks and articles are missing per year
```

The tests run with `pytest`.

## Project structure

```
attention-to-alpha/
├── README.md
├── strategy.md               all rules of the strategy
├── config.yaml               every setting in one place
├── requirements.txt
├── data/
│   ├── raw/                  downloaded data
│   ├── mapping/              which Wikipedia article belongs to which stock
│   └── processed/            the monthly table the strategy runs on
├── src/
│   ├── data_factors.py
│   ├── data_universe.py
│   ├── data_prices.py
│   ├── data_attention.py
│   ├── signals.py            momentum and abnormal attention
│   ├── coverage.py
│   └── pipeline.py           runs all steps
├── tests/
└── logs/variants.csv         every version of the strategy I tried
```
