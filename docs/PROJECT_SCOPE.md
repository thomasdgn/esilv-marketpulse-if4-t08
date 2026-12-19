# MarketPulse Project Scope

## Project question

How did NVIDIA and Microsoft perform compared with the S&P 500 over the
same year? We chose two large U.S. technology companies and a broad market
benchmark to see when each stock moved ahead of or fell behind the market.

## Data

We plan to use Yahoo Finance for all three series.

| Series | Yahoo Finance symbol | Market |
| --- | --- | --- |
| NVIDIA | `NVDA` | Nasdaq |
| Microsoft | `MSFT` | Nasdaq |
| S&P 500 | `^GSPC` | U.S. equity index |

We use Yahoo Finance’s Close field for a price-return comparison that excludes dividends. Missing prices are left blank. The performance calculations use only dates with a closing price for all three series.

## Dashboard

The Dash dashboard will show three lines starting at 100 on the first
shared date. Users will be able to select a date range and see each
stock's return and how far it was ahead of or behind the benchmark.