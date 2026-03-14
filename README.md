# bm

Streamlit benchmark app for daily BTC/ETH strategies using Bybit public OHLCV data.

## Run

```bash
env UV_CACHE_DIR=.uv-cache uv sync
env UV_CACHE_DIR=.uv-cache uv run streamlit run src/bm/app.py
```

## Features

- Bybit public daily candles for `BTCUSDT` and `ETHUSDT`
- Local JSON cache with optional refresh
- Moving-average + RSI strategy
- Bollinger band strategy
- Korean-style candlestick colors: up red, down blue
- Price chart, signal markers, equity curve, and benchmark charts
- Expand view for price, equity, and runtime charts
- JSON export for benchmark runs

## Test

```bash
env UV_CACHE_DIR=.uv-cache uv run pytest
```
