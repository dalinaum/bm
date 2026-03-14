from __future__ import annotations

import pandas as pd

from bm.strategies import backtest_metrics, bollinger_strategy, moving_average_rsi_strategy


def make_frame() -> pd.DataFrame:
    closes = [100, 101, 103, 99, 97, 95, 99, 105, 110, 108, 104, 100, 98, 96, 99, 103, 106]
    rows = len(closes)
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2024-01-01", periods=rows, freq="D", tz="UTC"),
            "open": closes,
            "high": [value + 1 for value in closes],
            "low": [value - 1 for value in closes],
            "close": closes,
            "volume": [1000 + index for index in range(rows)],
        }
    )


def test_moving_average_rsi_strategy_adds_expected_columns() -> None:
    result = moving_average_rsi_strategy(
        make_frame(),
        {
            "fast_window": 3,
            "slow_window": 5,
            "rsi_period": 3,
            "rsi_threshold": 50.0,
        },
    )

    assert {"ma_fast", "ma_slow", "rsi", "buy_signal", "sell_signal", "equity_curve"} <= set(
        result.columns
    )


def test_bollinger_strategy_produces_backtest_metrics() -> None:
    result = bollinger_strategy(
        make_frame(),
        {
            "window": 3,
            "num_std": 1.5,
        },
    )
    metrics = backtest_metrics(result)

    assert metrics.trade_count >= 0
    assert -1.0 <= metrics.max_drawdown <= 0.0
    assert 0.0 <= metrics.win_rate <= 1.0
