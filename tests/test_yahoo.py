from unittest.mock import Mock

import pandas as pd
import pytest

from src.data import yahoo


def test_load_daily_prices_returns_sorted_close_prices(monkeypatch):
    dates = pd.to_datetime(["2025-01-03", "2025-01-02"])
    closes = pd.DataFrame(
        {
            "MSFT": [425.0, None],
            "^GSPC": [5900.0, 5850.0],
            "NVDA": [145.0, 140.0],
        },
        index=dates,
    )
    response = pd.concat({"Close": closes, "Adj Close": closes - 1}, axis=1)
    download = Mock(return_value=response)
    monkeypatch.setattr(yahoo.yf, "download", download)

    prices = yahoo.load_daily_prices()

    assert list(prices.columns) == ["NVDA", "MSFT", "^GSPC"]
    assert prices.index.is_monotonic_increasing
    assert prices.loc["2025-01-02", "NVDA"] == 140.0
    assert pd.isna(prices.loc["2025-01-02", "MSFT"])

    options = download.call_args.kwargs
    assert options["tickers"] == ["NVDA", "MSFT", "^GSPC"]
    assert options["period"] == "1y"
    assert options["interval"] == "1d"
    assert options["auto_adjust"] is False


def test_load_daily_prices_reports_a_missing_symbol(monkeypatch):
    closes = pd.DataFrame({"NVDA": [140.0], "MSFT": [420.0]})
    response = pd.concat({"Close": closes}, axis=1)
    monkeypatch.setattr(yahoo.yf, "download", Mock(return_value=response))

    with pytest.raises(RuntimeError, match=r"\^GSPC"):
        yahoo.load_daily_prices()


def test_load_daily_prices_reports_an_empty_download(monkeypatch):
    monkeypatch.setattr(yahoo.yf, "download", Mock(return_value=pd.DataFrame()))

    with pytest.raises(RuntimeError, match="returned no closing prices"):
        yahoo.load_daily_prices()
