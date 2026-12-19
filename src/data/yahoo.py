import pandas as pd
import yfinance as yf

SYMBOLS = ["NVDA", "MSFT", "^GSPC"]


def load_daily_prices() -> pd.DataFrame:
    """Load one year of daily closing prices from Yahoo Finance."""
    data = yf.download(
        tickers=SYMBOLS,
        period="1y",
        interval="1d",
        auto_adjust=False,
        group_by="column",
        multi_level_index=True,
        progress=False,
    )

    if data is None or data.empty or "Close" not in data.columns:
        raise RuntimeError("Yahoo Finance returned no closing prices.")

    prices = data["Close"].reindex(columns=SYMBOLS).sort_index()

    missing_symbols = [symbol for symbol in SYMBOLS if prices[symbol].isna().all()]
    if missing_symbols:
        symbols = ", ".join(missing_symbols)
        raise RuntimeError(f"Yahoo Finance returned no closing prices for: {symbols}")

    return prices
