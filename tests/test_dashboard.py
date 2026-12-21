"""Offline tests for the MarketPulse dashboard. Yahoo Finance is never called."""

import importlib

import pandas as pd
import pytest

from src.app import main


def make_prices():
    """Four trading days; 2025-01-03 has no S&P 500 close."""
    dates = pd.to_datetime(["2025-01-02", "2025-01-03", "2025-01-06", "2025-01-07"])
    return pd.DataFrame(
        {
            "NVDA": [100.0, 999.0, 110.0, 120.0],
            "MSFT": [200.0, 999.0, 220.0, 210.0],
            "^GSPC": [50.0, None, 52.0, 55.0],
        },
        index=dates,
    )


@pytest.fixture(autouse=True)
def clear_price_cache():
    """Each test starts without cached prices."""
    main.get_prices.cache_clear()
    yield
    main.get_prices.cache_clear()


def test_importing_the_app_does_not_call_yahoo(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("Yahoo Finance must not be called at import time")

    monkeypatch.setattr("src.data.yahoo.yf.download", fail)
    importlib.reload(main)


def test_full_range_shows_three_labeled_lines_starting_at_100():
    view = main.build_view(make_prices())

    assert [trace.name for trace in view.figure.data] == [
        "NVIDIA",
        "Microsoft",
        "S&P 500",
    ]
    assert all(trace.y[0] == pytest.approx(100.0) for trace in view.figure.data)
    assert view.message == ""


def test_kpis_show_cumulative_returns_and_gaps_in_points():
    view = main.build_view(make_prices())
    kpis = {kpi["symbol"]: kpi for kpi in view.kpis}

    assert kpis["NVDA"]["cumulative_return"] == pytest.approx(0.20)
    assert kpis["MSFT"]["cumulative_return"] == pytest.approx(0.05)
    assert kpis["^GSPC"]["cumulative_return"] == pytest.approx(0.10)
    assert kpis["NVDA"]["gap_pp"] == pytest.approx(10.0)
    assert kpis["MSFT"]["gap_pp"] == pytest.approx(-5.0)
    assert kpis["^GSPC"]["gap_pp"] is None
    assert view.period == (
        "Period used: 2025-01-02 to 2025-01-07 (3 shared trading days)."
    )


def test_date_range_rebases_the_chart_to_100_on_its_first_shared_date():
    # 2025-01-03 has no S&P 500 close, so the first shared date is 2025-01-06.
    view = main.build_view(make_prices(), "2025-01-03", "2025-01-07")
    kpis = {kpi["symbol"]: kpi for kpi in view.kpis}

    assert all(trace.y[0] == pytest.approx(100.0) for trace in view.figure.data)
    assert kpis["NVDA"]["cumulative_return"] == pytest.approx(120 / 110 - 1)
    assert view.period == (
        "Period used: 2025-01-06 to 2025-01-07 (2 shared trading days)."
    )


def test_range_with_one_shared_date_shows_a_clear_message():
    view = main.build_view(make_prices(), "2025-01-02", "2025-01-03")

    assert view.message == main.INSUFFICIENT_DATA_MESSAGE
    assert view.kpis == []
    assert len(view.figure.data) == 0


def test_yahoo_unavailable_shows_a_clear_message(monkeypatch):
    def unavailable():
        raise RuntimeError("Yahoo Finance returned no closing prices.")

    monkeypatch.setattr(main, "load_daily_prices", unavailable)
    _figure, kpis, period, message = main.update_dashboard(None, None)

    assert message == main.YAHOO_UNAVAILABLE_MESSAGE
    assert kpis == []
    assert period == ""


def test_callback_uses_the_selected_range(monkeypatch):
    monkeypatch.setattr(main, "load_daily_prices", make_prices)
    _figure, kpis, period, message = main.update_dashboard("2025-01-06", "2025-01-07")
    assert message == ""
    assert len(kpis) == 3
    assert period.startswith("Period used: 2025-01-06 to 2025-01-07")
