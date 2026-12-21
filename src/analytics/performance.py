"""Compare two stocks with a benchmark index using daily closing prices."""

from dataclasses import dataclass

import pandas as pd

BENCHMARK = "^GSPC"


class InsufficientDataError(ValueError):
    """Raised when there are not enough shared dates to compare the series."""


@dataclass(frozen=True)
class BenchmarkComparison:
    """All analytics, calculated on the same shared dates."""

    prices: pd.DataFrame
    returns: pd.DataFrame
    cumulative_performance: pd.DataFrame
    base_100: pd.DataFrame
    gap_vs_benchmark: pd.DataFrame


def align_shared_dates(prices: pd.DataFrame) -> pd.DataFrame:
    """Keep only the dates where every series has a closing price."""
    aligned = prices.sort_index().dropna(how="any")
    if len(aligned) < 2:
        raise InsufficientDataError(
            "At least two dates with a closing price for every series are needed, "
            f"but {len(aligned)} were found."
        )
    return aligned


def calculate_returns(aligned: pd.DataFrame) -> pd.DataFrame:
    """Return between consecutive shared dates, as a decimal (0.05 = +5%)."""
    return (aligned / aligned.shift(1) - 1).iloc[1:]


def calculate_cumulative_performance(aligned: pd.DataFrame) -> pd.DataFrame:
    """Performance since the first shared date, as a decimal (0.05 = +5%)."""
    return aligned / aligned.iloc[0] - 1


def calculate_base_100(aligned: pd.DataFrame) -> pd.DataFrame:
    """Rescale each series so that it starts at 100 on the first shared date."""
    return 100 * aligned / aligned.iloc[0]


def calculate_gap_vs_benchmark(
    cumulative: pd.DataFrame, benchmark: str = BENCHMARK
) -> pd.DataFrame:
    """Each stock's cumulative performance minus the benchmark's, in points."""
    stocks = cumulative.drop(columns=benchmark)
    return stocks.sub(cumulative[benchmark], axis=0) * 100


def compare_with_benchmark(
    prices: pd.DataFrame, benchmark: str = BENCHMARK
) -> BenchmarkComparison:
    """Run every calculation on the dates shared by all series."""
    if benchmark not in prices.columns:
        raise ValueError(f"The benchmark column {benchmark} is missing.")

    aligned = align_shared_dates(prices)
    cumulative = calculate_cumulative_performance(aligned)

    return BenchmarkComparison(
        prices=aligned,
        returns=calculate_returns(aligned),
        cumulative_performance=cumulative,
        base_100=calculate_base_100(aligned),
        gap_vs_benchmark=calculate_gap_vs_benchmark(cumulative, benchmark),
    )
