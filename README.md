# MarketPulse

ESILV Final Project · IF4 · Team T08

MarketPulse will compare two financial instruments with a benchmark index
over the same period. An interactive dashboard built with Python and Dash
will display the results.


## Run locally on Ubuntu

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
./scripts/run.sh
```

Open [MarketPulse](http://127.0.0.1:8050). Use the date selector to compare
NVIDIA, Microsoft, and the S&P 500 over the same period.

MarketPulse loads daily closing prices from Yahoo Finance. Returns exclude
dividends. The chart starts at 100 on the first trading date where all three
series have a closing price in the selected range. A running server reuses
its downloaded prices. Restart the server to refresh them.

## Run the checks

With the virtual environment active:

```bash
python -m pip install -r requirements-dev.txt
python -m ruff check .
python -m ruff format --check .
python -m pytest -q
```

The tests use sample data and run without contacting Yahoo Finance.
GitHub Actions runs the same checks on Ubuntu with Python 3.12.

## Project and contributions

See the [project scope](docs/PROJECT_SCOPE.md) for the comparison and its
assumptions.

- Thomas Dégardin — [Yahoo Finance data loader](https://github.com/thomasdgn/esilv-marketpulse-if4-t08/pull/12)
- Noémie — [Performance analytics](https://github.com/thomasdgn/esilv-marketpulse-if4-t08/pull/14)
- Anne-Lise — [Interactive dashboard](https://github.com/thomasdgn/esilv-marketpulse-if4-t08/pull/19)