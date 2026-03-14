from __future__ import annotations

import json
from datetime import date, datetime, time, timezone
from pathlib import Path
from typing import Any

import httpx
import pandas as pd

from bm.config import BYBIT_BASE_URL, CACHE_DIR, SUPPORTED_INTERVAL, SUPPORTED_SYMBOLS
from bm.models import MarketDataRequest


class BybitClient:
    def __init__(self, cache_dir: Path | None = None, base_url: str = BYBIT_BASE_URL) -> None:
        self.cache_dir = cache_dir or CACHE_DIR
        self.base_url = base_url.rstrip("/")
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def get_ohlcv(self, request: MarketDataRequest) -> pd.DataFrame:
        self._validate_request(request)
        cache_path = self.cache_dir / request.cache_key()

        if cache_path.exists() and not request.force_refresh:
            return self._load_cache(cache_path)

        dataframe = self._fetch_ohlcv(request)
        self._write_cache(cache_path, dataframe)
        return dataframe

    def _validate_request(self, request: MarketDataRequest) -> None:
        if request.symbol not in SUPPORTED_SYMBOLS:
            raise ValueError(f"Unsupported symbol: {request.symbol}")
        if request.interval != SUPPORTED_INTERVAL:
            raise ValueError(f"Unsupported interval: {request.interval}")
        if request.start_date > request.end_date:
            raise ValueError("start_date must be before or equal to end_date")

    def _fetch_ohlcv(self, request: MarketDataRequest) -> pd.DataFrame:
        params = {
            "category": "linear",
            "symbol": request.symbol,
            "interval": request.interval,
            "start": self._to_millis(request.start_date),
            "end": self._to_millis(request.end_date),
            "limit": 1000,
        }
        url = f"{self.base_url}/v5/market/kline"
        response = httpx.get(url, params=params, timeout=20.0)
        response.raise_for_status()
        payload = response.json()
        if payload.get("retCode") != 0:
            raise ValueError(f"Bybit API error: {payload}")

        rows = payload.get("result", {}).get("list", [])
        if not rows:
            raise ValueError("No OHLCV rows returned for request")

        dataframe = pd.DataFrame(
            rows,
            columns=["timestamp", "open", "high", "low", "close", "volume", "turnover"],
        )
        numeric_columns = ["open", "high", "low", "close", "volume", "turnover"]
        for column in numeric_columns:
            dataframe[column] = pd.to_numeric(dataframe[column], errors="coerce")

        dataframe["timestamp"] = pd.to_datetime(
            dataframe["timestamp"].astype("int64"), unit="ms", utc=True
        )
        dataframe = dataframe.sort_values("timestamp").reset_index(drop=True)
        return dataframe[["timestamp", "open", "high", "low", "close", "volume"]]

    def _load_cache(self, path: Path) -> pd.DataFrame:
        dataframe = pd.read_json(path)
        dataframe["timestamp"] = pd.to_datetime(dataframe["timestamp"], utc=True)
        return dataframe

    def _write_cache(self, path: Path, dataframe: pd.DataFrame) -> None:
        serializable = dataframe.copy()
        serializable["timestamp"] = serializable["timestamp"].dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        path.write_text(serializable.to_json(orient="records"), encoding="utf-8")

    def _to_millis(self, value: date) -> int:
        dt = datetime.combine(value, time.min, tzinfo=timezone.utc)
        return int(dt.timestamp() * 1000)


def load_cached_json(path: Path) -> list[dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8"))
