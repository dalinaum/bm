from __future__ import annotations

import pandas as pd

from bm.benchmark import run_benchmark
from bm.models import StrategyConfig


def make_frame() -> pd.DataFrame:
    rows = 60
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2024-01-01", periods=rows, freq="D", tz="UTC"),
            "open": [100 + index for index in range(rows)],
            "high": [101 + index for index in range(rows)],
            "low": [99 + index for index in range(rows)],
            "close": [100 + ((index % 7) - 3) * 2 + index for index in range(rows)],
            "volume": [1000 + index * 10 for index in range(rows)],
        }
    )


def test_run_benchmark_collects_requested_iterations() -> None:
    benchmark, result = run_benchmark(
        make_frame(),
        symbol="BTCUSDT",
        strategy_config=StrategyConfig(
            strategy_id="bollinger",
            params={"window": 20, "num_std": 2.0},
        ),
        iterations=5,
        warmups=1,
    )

    assert benchmark.iterations == 5
    assert benchmark.warmups == 1
    assert len(benchmark.durations_ms) == 5
    assert benchmark.average_ms >= 0
    assert "equity_curve" in result.columns


def test_benchmark_result_serializes_summary() -> None:
    benchmark, _ = run_benchmark(
        make_frame(),
        symbol="ETHUSDT",
        strategy_config=StrategyConfig(
            strategy_id="ma_rsi",
            params={
                "fast_window": 10,
                "slow_window": 30,
                "rsi_period": 14,
                "rsi_threshold": 45.0,
            },
        ),
        iterations=3,
        warmups=0,
    )

    payload = benchmark.to_dict()

    assert payload["symbol"] == "ETHUSDT"
    assert payload["summary_ms"]["max"] >= payload["summary_ms"]["min"]
    assert set(payload["metrics"]) == {
        "cumulative_return",
        "max_drawdown",
        "trade_count",
        "win_rate",
    }
