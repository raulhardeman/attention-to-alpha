# Strategy rules

This file describes exactly how the strategy works, so anyone can see what was tested and rebuild it. The README explains the idea, this file gives the details.

## What I want to find out

**Does the attention filter help?** Among past winners, I expect stocks with a spike in Wikipedia page views to do worse the next month than winners that rose quietly. I test this with a Fama MacBeth regression, where the interaction between momentum and attention should have a negative coefficient. I also compare the portfolio with the filter to plain momentum.

**Does the cash overlay help?** I expect the overlay to give a better return per unit of risk, measured by the Sharpe ratio. A smaller worst loss along the way (the maximum drawdown) counts as a bonus. If the overlay lowers the drawdown without clearly hurting the Sharpe ratio, I keep it as crash protection.

**Does the full strategy beat the market?** After costs, the full strategy should have a higher Sharpe ratio than the S&P 500, both the normal value weighted index and the equal weighted version.

Because I test several things at once, the results are corrected for multiple testing with the Holm method.

## Data periods

| Period | Months | Used for |
| --- | --- | --- |
| July 2016 to December 2020 | 54 | Building and debugging the strategy |
| January 2021 to December 2022 | 24 | Choosing the volatility model, nothing else |
| January 2023 to November 2026 | 47 | One final run on unseen data, no changes afterwards |

The page view data starts in July 2015, and the signal needs twelve months of history, which is why the first period starts in July 2016.

## Which stocks can be bought

On the last trading day of each month, a stock can be bought if it is in the S&P 500 on that day, trades above 5 dollars, has at least 12 months of price history and has a checked Wikipedia article with at least 12 months of page views.

## The two signals

**Momentum** is the total return from twelve months ago up to last month. The current month is left out, because very recent winners tend to dip briefly. A stock missing more than one month in that window is skipped.

**Abnormal attention** compares this month's page views with the year before. I take the average number of daily views in the current month, leaving out the last two days so the data is surely available on the trading day. I take the log of one plus that number and measure how many standard deviations it lies above its average over the previous twelve months. A score of 2 means attention is unusually high. Only human visitors are counted, not bots.

## Monthly rebalancing

On the last trading day of each month

1. Calculate momentum and abnormal attention for every stock that can be bought.
2. Mark a stock as hyped when its attention score is in the top fifth.
3. The candidates are the stocks in the top fifth on momentum that are not hyped, from highest to lowest momentum. On a tie, the larger company goes first.
4. A stock I already own stays as long as it is not hyped and is still in the top 30 percent on momentum.
5. Fill up with the best candidates I do not own yet, until there are 20 stocks.
6. If there are fewer than 20 suitable stocks, I hold fewer and keep the rest in cash.
7. Every stock gets the same weight. Trades smaller than half a percent of the portfolio are skipped to save costs.
8. Decide how much goes into stocks with the cash overlay below.
9. Trade at the closing price of the first trading day of the new month.

A stock that leaves the index is kept until the next rebalance. Cash from a takeover waits in cash until then. The strategy never borrows money and never bets on falling prices.

## The cash overlay

Every month a volatility model forecasts how much the portfolio will move in the coming month. The share in stocks is 15 percent divided by that forecast, with a maximum of 100 percent. When the forecast is 30 percent, half goes into stocks and half into cash. The cash part earns the one month T bill rate.

The model is trained on the portfolio's own daily returns, using only data available at that moment. I compare four models, from simple to advanced. These are a 60 day rolling standard deviation, an exponentially weighted average (EWMA), GARCH(1,1) and GJR GARCH(1,1). A more advanced model only wins if it forecasts clearly better than the simple one.

## Costs

Each trade pays the broker's commission per order, the currency conversion fee for buying in dollars, and half the difference between the buy and sell price of the stock. Because the commission is a fixed amount per order, costs depend on how much money is invested, so I show results for a portfolio of 5,000 and of 25,000 euros.

## Measuring performance

For each portfolio I report the yearly return, volatility, Sharpe ratio, maximum drawdown, monthly turnover and the alpha against the Fama French five factors plus momentum. Alpha is the return that known factors cannot explain, and it is estimated with Newey West standard errors.
