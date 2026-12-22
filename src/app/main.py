"""MarketPulse dashboard: NVIDIA and Microsoft compared with the S&P 500."""

import logging
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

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

SERIES_COLORS = {
    "NVDA": "#087f5b",
    "MSFT": "#1d4ed8",
    BENCHMARK: "#475569",
}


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
                line={
                    "color": SERIES_COLORS.get(symbol, "#475569"),
                    "width": 2.5,
                    "dash": "dash" if symbol == BENCHMARK else "solid",
                },
                hovertemplate="%{y:.1f}",
            )
        )
    figure.update_layout(
        template="plotly_white",
        yaxis_title="Base 100",
        hovermode="x unified",
        legend={"orientation": "h", "x": 0, "y": 1.02, "yanchor": "bottom"},
        margin={"l": 58, "r": 18, "t": 52, "b": 42},
        font={"color": "#172033"},
    )
    figure.update_yaxes(gridcolor="#e8edf4", automargin=True)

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


def format_kpi(kpi: dict) -> html.Article:
    """Display one series and its performance over the selected period."""
    gap = kpi["gap_pp"]
    detail = "Benchmark" if gap is None else f"{gap:+.1f} pp vs S&P 500"

    return html.Article(
        [
            html.H2(kpi["label"], className="kpi-name"),
            html.P(f"{kpi['cumulative_return']:+.1%}", className="kpi-value"),
            html.P("Cumulative price return", className="muted"),
            html.P(detail, className="kpi-detail"),
        ],
        className="kpi",
        style={"borderTopColor": SERIES_COLORS.get(kpi["symbol"], "#475569")},
    )


app = Dash(
    __name__,
    title="MarketPulse",
    assets_folder=str(Path(__file__).with_name("assets")),
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}],
)
server = app.server

app.layout = html.Main(
    [
        html.Header(
            [
                html.H1("MarketPulse"),
                html.P("NVIDIA and Microsoft compared with the S&P 500"),
            ],
            className="page-header",
        ),
        html.Div(
            [
                html.Fieldset(
                    [
                        html.Legend("Date range"),
                        dcc.DatePickerRange(
                            id="date-range",
                            display_format="YYYY-MM-DD",
                            clearable=True,
                        ),
                    ],
                    className="date-filter",
                ),
                html.P(id="period", className="muted"),
            ],
            className="toolbar",
        ),
        html.P(id="message", className="notice", role="status"),
        html.Div(id="kpis", className="kpi-grid"),
        html.Section(
            [
                html.H2("Performance"),
                html.P(DATA_LABEL, className="muted"),
                dcc.Graph(id="chart", responsive=True, config={"displaylogo": False}),
            ],
            className="chart-panel",
        ),
    ],
    className="dashboard",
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
