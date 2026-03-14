# Project Guide

## Domain Defaults

- Use Bybit public OHLCV API as the market data source.
- Support only `BTCUSDT` and `ETHUSDT` in the first version.
- Support only daily candles with interval `D`.
- Cache downloaded candles locally and refresh only when the user explicitly requests it.
- Save exported benchmark runs as JSON.

## UI Rules

- Use a Streamlit web app as the primary interface.
- Show price chart, strategy overlays, and performance charts on the same page.
- Provide an expand view option for all major charts.
- Use Korean chart colors: rising candles are red and falling candles are blue.
- Keep user inputs simple: symbol, date range, refresh toggle, benchmark iterations, and strategy parameters.

## Benchmark Scope

- Benchmark strategy calculation and simple long-only backtest execution.
- Include at least two strategies:
- Moving-average crossover with RSI filter
- Bollinger band strategy
- Report average, minimum, and maximum runtime from repeated measurements.
- Include cumulative return, max drawdown, trade count, and win rate in the result summary.
