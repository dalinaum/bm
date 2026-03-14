from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

APP_TITLE = "Crypto Strategy Benchmark"
SUPPORTED_SYMBOLS = ("BTCUSDT", "ETHUSDT")
SUPPORTED_INTERVAL = "D"
DEFAULT_START = "2022-01-01"
DEFAULT_END = "2025-12-31"
CACHE_DIR = Path("data/cache")
BYBIT_BASE_URL = "https://api.bybit.com"


@dataclass(frozen=True)
class ChartColors:
    up_candle: str = "#d32f2f"
    down_candle: str = "#1565c0"
    ma_fast: str = "#ff9800"
    ma_slow: str = "#6d4c41"
    bollinger_mid: str = "#455a64"
    bollinger_band: str = "#26a69a"
    buy_marker: str = "#2e7d32"
    sell_marker: str = "#5e35b1"
    equity: str = "#00897b"


CHART_COLORS = ChartColors()
