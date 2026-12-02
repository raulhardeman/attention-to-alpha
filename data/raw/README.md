# Raw data

Everything in this folder is downloaded by the pipeline, except one file you add yourself.

## S&P 500 members over time

The pipeline needs a list of which stocks were in the S&P 500 on each date. A free, regularly updated version is kept in the public GitHub repository fja05680/sp500. Download the CSV file whose name starts with "S&P 500 Historical Components & Changes" and save it here as

```
data/raw/sp500_members.csv
```

The file has two columns, `date` and `tickers`, where tickers is a comma separated list of all members on that date. Once CRSP access through WRDS is arranged, this file will be replaced by the CRSP member list.

Nothing in this folder is committed to GitHub, so anyone who clones the project downloads the data themselves.
