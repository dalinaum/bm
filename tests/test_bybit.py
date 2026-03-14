from __future__ import annotations

from datetime import date

import pandas as pd

from bm.bybit import BybitClient
from bm.models import MarketDataRequest


def test_cache_round_trip(tmp_path) -> None:
    client = BybitClient(cache_dir=tmp_path)
    request = MarketDataRequest(
        symbol="BTCUSDT",
        interval="D",
        start_date=date(2024, 1, 1),
        end_date=date(2024, 1, 3),
    )
    frame = pd.DataFrame(
        {
            "timestamp": pd.date_range("2024-01-01", periods=3, freq="D", tz="UTC"),
            "open": [1.0, 2.0, 3.0],
            "high": [2.0, 3.0, 4.0],
            "low": [0.5, 1.5, 2.5],
            "close": [1.5, 2.5, 3.5],
            "volume": [10.0, 11.0, 12.0],
        }
    )

    cache_path = tmp_path / request.cache_key()
    client._write_cache(cache_path, frame)
    restored = client._load_cache(cache_path)

    assert restored.to_dict(orient="records") == frame.to_dict(orient="records")


def test_request_validation_rejects_unknown_symbol(tmp_path) -> None:
    client = BybitClient(cache_dir=tmp_path)
    request = MarketDataRequest(
        symbol="XRPUSDT",
        interval="D",
        start_date=date(2024, 1, 1),
        end_date=date(2024, 1, 3),
    )

    try:
        client._validate_request(request)
    except ValueError as exc:
        assert "Unsupported symbol" in str(exc)
    else:
        raise AssertionError("Expected ValueError")
