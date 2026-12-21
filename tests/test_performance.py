import pandas as pd
import pytest

from src.analytics.performance import (
    InsufficientDataError,
    align_shared_dates,
    compare_with_benchmark,
)

SHARED_DATES = pd.to_datetime(["2025-01-02", "2025-01-06", "2025-01-07"])


def make_prices():
    """Unsorted prices where 2025-01-03 has no S&P 500 close."""
    dates = pd.to_datetime(["2025-01-06", "2025-01-02", "2025-01-03", "2025-01-07"])
    return pd.DataFrame(
        {
            "NVDA": [120.0, 100.0, 999.0, 90.0],
            "MSFT": [220.0, 200.0, 999.0, 242.0],
            "^GSPC": [55.0, 50.0, None, 55.0],
        },
        index=dates,
    )


def expected(columns, rows, dates=SHARED_DATES):
    return pd.DataFrame(rows, columns=columns, index=dates)


def test_only_dates_with_all_three_prices_are_kept():
    aligned = align_shared_dates(make_prices())

    assert list(aligned.index) == list(SHARED_DATES)


def test_returns_between_consecutive_shared_dates():
    result = compare_with_benchmark(make_prices())

    pd.testing.assert_frame_equal(
        result.returns,
        expected(
            ["NVDA", "MSFT", "^GSPC"],
            [[0.20, 0.10, 0.10], [-0.25, 0.10, 0.00]],
            dates=SHARED_DATES[1:],
        ),
    )


def test_cumulative_performance_since_first_shared_date():
    result = compare_with_benchmark(make_prices())

    pd.testing.assert_frame_equal(
        result.cumulative_performance,
        expected(
            ["NVDA", "MSFT", "^GSPC"],
            [[0.0, 0.0, 0.0], [0.20, 0.10, 0.10], [-0.10, 0.21, 0.10]],
        ),
    )


def test_base_100_series_start_at_100():
    result = compare_with_benchmark(make_prices())

    pd.testing.assert_frame_equal(
        result.base_100,
        expected(
            ["NVDA", "MSFT", "^GSPC"],
            [[100.0, 100.0, 100.0], [120.0, 110.0, 110.0], [90.0, 121.0, 110.0]],
        ),
    )


def test_gap_versus_benchmark_in_percentage_points():
    result = compare_with_benchmark(make_prices())

    pd.testing.assert_frame_equal(
        result.gap_vs_benchmark,
        expected(["NVDA", "MSFT"], [[0.0, 0.0], [10.0, 0.0], [-20.0, 11.0]]),
    )


def test_one_shared_date_raises_a_clear_error():
    prices = make_prices()
    prices.loc[pd.Timestamp("2025-01-06"), "MSFT"] = None
    prices.loc[pd.Timestamp("2025-01-07"), "NVDA"] = None

    with pytest.raises(InsufficientDataError, match="but 1 were found"):
        compare_with_benchmark(prices)


def test_no_shared_dates_raises_a_clear_error():
    prices = make_prices()
    prices["^GSPC"] = None

    with pytest.raises(InsufficientDataError, match="but 0 were found"):
        compare_with_benchmark(prices)


def test_missing_benchmark_column_raises_a_clear_error():
    prices = make_prices().drop(columns="^GSPC")

    with pytest.raises(ValueError, match="benchmark column"):
        compare_with_benchmark(prices)
