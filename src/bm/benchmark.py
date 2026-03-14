from __future__ import annotations

import time

import pandas as pd

from bm.models import BenchmarkResult, StrategyConfig
from bm.strategies import STRATEGIES, backtest_metrics


def run_benchmark(
    dataframe: pd.DataFrame,
    symbol: str,
    strategy_config: StrategyConfig,
    iterations: int,
    warmups: int,
) -> tuple[BenchmarkResult, pd.DataFrame]:
    strategy = STRATEGIES[strategy_config.strategy_id]

    last_result = strategy.run(dataframe, strategy_config.params)
    metrics = backtest_metrics(last_result)

    for _ in range(warmups):
        strategy.run(dataframe, strategy_config.params)

    durations_ms: list[float] = []
    for _ in range(iterations):
        start = time.perf_counter()
        result = strategy.run(dataframe, strategy_config.params)
        backtest_metrics(result)
        end = time.perf_counter()
        durations_ms.append((end - start) * 1000)
        last_result = result

    benchmark = BenchmarkResult(
        strategy_id=strategy.strategy_id,
        symbol=symbol,
        date_range=f"{dataframe['timestamp'].min().date()} to {dataframe['timestamp'].max().date()}",
        iterations=iterations,
        warmups=warmups,
        durations_ms=durations_ms,
        metrics=metrics.to_dict(),
    )
    return benchmark, last_result
