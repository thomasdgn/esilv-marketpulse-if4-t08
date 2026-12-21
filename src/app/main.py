"""MarketPulse dashboard: NVIDIA and Microsoft compared with the S&P 500."""

import logging
from dataclasses import dataclass, field
from functools import lru_cache

import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, dcc, html

from src.analytics.performance import (
    BENCHMARK,
    InsufficientDataError,
    compare_with_benchmark,
)
from src.data.yahoo import load_daily_prices

log = logging.getLogger(__name__)

LABELS = {"NVDA": "NVIDIA", "MSFT": "Microsoft", BENCHMARK: "S&P 500"}
DATA_LABEL = "Daily closing prices, dividends excluded."
YAHOO_UNAVAILABLE_MESSAGE = (
    "Yahoo Finance is unavailable right now, so no data can be shown. "
    "Please try again later."
)
INSUFFICIENT_DATA_MESSAGE = (
    "The selected range has fewer than two shared trading dates. "
    "Please choose a wider range."
)


@dataclass
class DashboardView:
    """Everything the page displays for one date range."""

    figure: go.Figure
    kpis: list[dict] = field(default_factory=list)
    period: str = ""
    message: str = ""


@lru_cache(maxsize=1)
def get_prices() -> pd.DataFrame:
    """Download the prices on first use only, never when the module is imported."""
    return load_daily_prices()


def filter_by_dates(
    prices: pd.DataFrame, start_date: str | None, end_date: str | None
) -> pd.DataFrame:
    """Keep the rows inside the selected range (an empty bound means no limit)."""
    start = pd.Timestamp(start_date) if start_date else None
    end = pd.Timestamp(end_date) if end_date else None
    return prices.sort_index().loc[start:end]


def empty_view(message: str) -> DashboardView:
    """A view with no chart data, only an explanatory message."""
    figure = go.Figure()
    figure.update_layout(title="No data to display")
    return DashboardView(figure=figure, message=message)


def build_view(
    prices: pd.DataFrame, start_date: str | None = None, end_date: str | None = None
) -> DashboardView:
    """Filter the prices first, then run the analytics on that range only."""
    selected = filter_by_dates(prices, start_date, end_date)
    try:
        comparison = compare_with_benchmark(selected)
    except InsufficientDataError:
        return empty_view(INSUFFICIENT_DATA_MESSAGE)

    figure = go.Figure()
    for symbol in comparison.base_100.columns:
        figure.add_trace(
            go.Scatter(
                x=comparison.base_100.index,
                y=comparison.base_100[symbol],
                mode="lines",
                name=LABELS.get(symbol, symbol),
            )
        )
    figure.update_layout(
        title="Performance rebased to 100 on the first shared date",
        xaxis_title="Date",
        yaxis_title="Base 100",
        hovermode="x unified",
    )

    last_cumulative = comparison.cumulative_performance.iloc[-1]
    last_gap = comparison.gap_vs_benchmark.iloc[-1]
    kpis = [
        {
            "symbol": symbol,
            "label": LABELS.get(symbol, symbol),
            "cumulative_return": float(last_cumulative[symbol]),
            "gap_pp": float(last_gap[symbol]) if symbol in last_gap.index else None,
        }
        for symbol in comparison.cumulative_performance.columns
    ]

    dates = comparison.prices.index
    period = (
        f"Period used: {dates[0]:%Y-%m-%d} to {dates[-1]:%Y-%m-%d} "
        f"({len(dates)} shared trading days)."
    )
    return DashboardView(figure=figure, kpis=kpis, period=period)


def load_view(start_date: str | None, end_date: str | None) -> DashboardView:
    """Load the prices, or return a clear message if Yahoo Finance fails."""
    try:
        prices = get_prices()
    except (RuntimeError, OSError) as exc:
        log.warning("Could not load prices from Yahoo Finance: %s", exc)
        return empty_view(YAHOO_UNAVAILABLE_MESSAGE)
    return build_view(prices, start_date, end_date)


def format_kpi(kpi: dict) -> html.Div:
    """One KPI card: cumulative return in %, gap in percentage points."""
    lines = [
        html.H3(kpi["label"]),
        html.P(f"Cumulative price return: {kpi['cumulative_return']:+.1%}"),
    ]
    if kpi["gap_pp"] is None:
        lines.append(html.P("Benchmark"))
    else:
        lines.append(html.P(f"Gap vs S&P 500: {kpi['gap_pp']:+.1f} pp"))
    return html.Div(lines, className="kpi")


app = Dash(__name__)
server = app.server

app.layout = html.Main(
    [
        html.H1("MarketPulse"),
        html.P("NVIDIA and Microsoft compared with the S&P 500"),
        html.P(DATA_LABEL),
        html.Label("Date range", htmlFor="date-range"),
        dcc.DatePickerRange(
            id="date-range", display_format="YYYY-MM-DD", clearable=True
        ),
        html.P(id="message"),
        html.P(id="period"),
        dcc.Graph(id="chart"),
        html.Div(id="kpis"),
    ]
)


@app.callback(
    Output("chart", "figure"),
    Output("kpis", "children"),
    Output("period", "children"),
    Output("message", "children"),
    Input("date-range", "start_date"),
    Input("date-range", "end_date"),
)
def update_dashboard(start_date: str | None, end_date: str | None):
    """Recompute the whole page each time the date range changes."""
    view = load_view(start_date, end_date)
    kpis = [format_kpi(kpi) for kpi in view.kpis]
    return view.figure, kpis, view.period, view.message


if __name__ == "__main__":
    app.run()
