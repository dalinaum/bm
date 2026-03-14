from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from bm.config import CHART_COLORS


def build_price_chart(result: pd.DataFrame, strategy_id: str) -> go.Figure:
    figure = go.Figure()
    figure.add_trace(
        go.Candlestick(
            x=result["timestamp"],
            open=result["open"],
            high=result["high"],
            low=result["low"],
            close=result["close"],
            increasing_line_color=CHART_COLORS.up_candle,
            decreasing_line_color=CHART_COLORS.down_candle,
            increasing_fillcolor=CHART_COLORS.up_candle,
            decreasing_fillcolor=CHART_COLORS.down_candle,
            name="Price",
        )
    )

    if strategy_id == "ma_rsi":
        figure.add_trace(
            go.Scatter(
                x=result["timestamp"],
                y=result["ma_fast"],
                mode="lines",
                line={"color": CHART_COLORS.ma_fast},
                name="MA Fast",
            )
        )
        figure.add_trace(
            go.Scatter(
                x=result["timestamp"],
                y=result["ma_slow"],
                mode="lines",
                line={"color": CHART_COLORS.ma_slow},
                name="MA Slow",
            )
        )
    elif strategy_id == "bollinger":
        figure.add_trace(
            go.Scatter(
                x=result["timestamp"],
                y=result["bb_mid"],
                mode="lines",
                line={"color": CHART_COLORS.bollinger_mid},
                name="BB Mid",
            )
        )
        figure.add_trace(
            go.Scatter(
                x=result["timestamp"],
                y=result["bb_upper"],
                mode="lines",
                line={"color": CHART_COLORS.bollinger_band, "dash": "dot"},
                name="BB Upper",
            )
        )
        figure.add_trace(
            go.Scatter(
                x=result["timestamp"],
                y=result["bb_lower"],
                mode="lines",
                line={"color": CHART_COLORS.bollinger_band, "dash": "dot"},
                name="BB Lower",
            )
        )

    buys = result[result["buy_signal"]]
    sells = result[result["sell_signal"]]
    figure.add_trace(
        go.Scatter(
            x=buys["timestamp"],
            y=buys["close"],
            mode="markers",
            marker={"color": CHART_COLORS.buy_marker, "size": 9, "symbol": "triangle-up"},
            name="Buy",
        )
    )
    figure.add_trace(
        go.Scatter(
            x=sells["timestamp"],
            y=sells["close"],
            mode="markers",
            marker={"color": CHART_COLORS.sell_marker, "size": 9, "symbol": "triangle-down"},
            name="Sell",
        )
    )
    figure.update_layout(
        title="Price and Signals",
        xaxis_title="Date",
        yaxis_title="Price",
        xaxis_rangeslider_visible=False,
        legend_orientation="h",
        margin={"l": 20, "r": 20, "t": 50, "b": 20},
    )
    return figure


def build_equity_chart(result: pd.DataFrame) -> go.Figure:
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=result["timestamp"],
            y=result["equity_curve"],
            mode="lines",
            line={"color": CHART_COLORS.equity, "width": 2},
            name="Equity Curve",
        )
    )
    figure.update_layout(
        title="Backtest Equity Curve",
        xaxis_title="Date",
        yaxis_title="Equity",
        margin={"l": 20, "r": 20, "t": 50, "b": 20},
    )
    return figure


def build_runtime_chart(benchmarks: list[dict[str, float | str]]) -> go.Figure:
    palette = [
        CHART_COLORS.up_candle,
        CHART_COLORS.down_candle,
        CHART_COLORS.buy_marker,
        CHART_COLORS.sell_marker,
    ]
    figure = go.Figure()
    figure.add_trace(
        go.Bar(
            x=[item["strategy"] for item in benchmarks],
            y=[item["average_ms"] for item in benchmarks],
            marker_color=[palette[index % len(palette)] for index, _ in enumerate(benchmarks)],
            text=[f"{item['average_ms']:.2f} ms" for item in benchmarks],
            textposition="outside",
        )
    )
    figure.update_layout(
        title="Average Benchmark Runtime",
        xaxis_title="Strategy",
        yaxis_title="Runtime (ms)",
        margin={"l": 20, "r": 20, "t": 50, "b": 20},
    )
    return figure
