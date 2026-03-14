from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date
from statistics import mean
from typing import Any


@dataclass(frozen=True)
class MarketDataRequest:
    symbol: str
    interval: str
    start_date: date
    end_date: date
    force_refresh: bool = False

    def cache_key(self) -> str:
        start = self.start_date.isoformat()
        end = self.end_date.isoformat()
        return f"{self.symbol}_{self.interval}_{start}_{end}.json"


@dataclass(frozen=True)
class StrategyConfig:
    strategy_id: str
    params: dict[str, Any]


@dataclass(frozen=True)
class BacktestMetrics:
    cumulative_return: float
    max_drawdown: float
    trade_count: int
    win_rate: float

    def to_dict(self) -> dict[str, float]:
        return asdict(self)


@dataclass(frozen=True)
class StrategyResult:
    strategy_id: str
    params: dict[str, Any]
    indicators: list[str]
    metrics: BacktestMetrics


@dataclass(frozen=True)
class BenchmarkResult:
    strategy_id: str
    symbol: str
    date_range: str
    iterations: int
    warmups: int
    durations_ms: list[float] = field(default_factory=list)
    metrics: dict[str, float] = field(default_factory=dict)

    @property
    def average_ms(self) -> float:
        return mean(self.durations_ms) if self.durations_ms else 0.0

    @property
    def min_ms(self) -> float:
        return min(self.durations_ms) if self.durations_ms else 0.0

    @property
    def max_ms(self) -> float:
        return max(self.durations_ms) if self.durations_ms else 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "strategy_id": self.strategy_id,
            "symbol": self.symbol,
            "date_range": self.date_range,
            "iterations": self.iterations,
            "warmups": self.warmups,
            "durations_ms": self.durations_ms,
            "summary_ms": {
                "average": self.average_ms,
                "min": self.min_ms,
                "max": self.max_ms,
            },
            "metrics": self.metrics,
        }
