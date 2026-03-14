from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import pandas as pd

from bm.models import BacktestMetrics


StrategyFn = Callable[[pd.DataFrame, dict[str, float | int]], pd.DataFrame]


@dataclass(frozen=True)
class StrategyDefinition:
    strategy_id: str
    label: str
    description: str
    defaults: dict[str, float | int]
    run: StrategyFn


def moving_average_rsi_strategy(
    dataframe: pd.DataFrame, params: dict[str, float | int]
) -> pd.DataFrame:
    fast_window = int(params["fast_window"])
    slow_window = int(params["slow_window"])
    rsi_period = int(params["rsi_period"])
    rsi_threshold = float(params["rsi_threshold"])

    result = dataframe.copy()
    result["ma_fast"] = result["close"].rolling(window=fast_window).mean()
    result["ma_slow"] = result["close"].rolling(window=slow_window).mean()

    delta = result["close"].diff()
    gain = delta.clip(lower=0).rolling(window=rsi_period).mean()
    loss = (-delta.clip(upper=0)).rolling(window=rsi_period).mean()
    loss = loss.replace(0, 1e-9)
    rs = gain / loss
    result["rsi"] = (100 - (100 / (1 + rs))).fillna(50.0)

    cross_up = (result["ma_fast"] > result["ma_slow"]) & (
        result["ma_fast"].shift(1) <= result["ma_slow"].shift(1)
    )
    cross_down = (result["ma_fast"] < result["ma_slow"]) & (
        result["ma_fast"].shift(1) >= result["ma_slow"].shift(1)
    )
    result["buy_signal"] = cross_up & (result["rsi"] < rsi_threshold)
    result["sell_signal"] = cross_down | (result["rsi"] > 70)
    return finalize_positions(result)


def bollinger_strategy(dataframe: pd.DataFrame, params: dict[str, float | int]) -> pd.DataFrame:
    window = int(params["window"])
    num_std = float(params["num_std"])

    result = dataframe.copy()
    result["bb_mid"] = result["close"].rolling(window=window).mean()
    deviation = result["close"].rolling(window=window).std()
    result["bb_upper"] = result["bb_mid"] + deviation * num_std
    result["bb_lower"] = result["bb_mid"] - deviation * num_std
    result["buy_signal"] = result["close"] < result["bb_lower"]
    result["sell_signal"] = result["close"] > result["bb_upper"]
    return finalize_positions(result)


def finalize_positions(result: pd.DataFrame) -> pd.DataFrame:
    position = 0
    positions: list[int] = []

    for buy_signal, sell_signal in zip(result["buy_signal"], result["sell_signal"], strict=True):
        if buy_signal and position == 0:
            position = 1
        elif sell_signal and position == 1:
            position = 0
        positions.append(position)

    result["position"] = positions
    result["daily_return"] = result["close"].pct_change().fillna(0.0)
    result["strategy_return"] = result["daily_return"] * result["position"].shift(1).fillna(0)
    result["equity_curve"] = (1 + result["strategy_return"]).cumprod()
    return result


def backtest_metrics(result: pd.DataFrame) -> BacktestMetrics:
    equity = result["equity_curve"].fillna(1.0)
    running_max = equity.cummax()
    drawdown = (equity / running_max) - 1.0

    signal_change = result["position"].diff().fillna(result["position"])
    entries = result[signal_change == 1].index.tolist()
    exits = result[signal_change == -1].index.tolist()
    if len(exits) < len(entries):
        exits.append(result.index[-1])

    trade_returns: list[float] = []
    for entry, exit_ in zip(entries, exits, strict=False):
        entry_price = result.loc[entry, "close"]
        exit_price = result.loc[exit_, "close"]
        trade_returns.append((exit_price / entry_price) - 1.0)

    winning_trades = sum(trade > 0 for trade in trade_returns)
    win_rate = winning_trades / len(trade_returns) if trade_returns else 0.0

    return BacktestMetrics(
        cumulative_return=float(equity.iloc[-1] - 1.0),
        max_drawdown=float(drawdown.min()),
        trade_count=len(trade_returns),
        win_rate=float(win_rate),
    )


STRATEGIES: dict[str, StrategyDefinition] = {
    "ma_rsi": StrategyDefinition(
        strategy_id="ma_rsi",
        label="MA Crossover + RSI",
        description="Fast/slow moving average crossover gated by RSI.",
        defaults={
            "fast_window": 10,
            "slow_window": 30,
            "rsi_period": 14,
            "rsi_threshold": 45,
        },
        run=moving_average_rsi_strategy,
    ),
    "bollinger": StrategyDefinition(
        strategy_id="bollinger",
        label="Bollinger Bands",
        description="Mean reversion entries at the lower band and exits at the upper band.",
        defaults={
            "window": 20,
            "num_std": 2.0,
        },
        run=bollinger_strategy,
    ),
}
