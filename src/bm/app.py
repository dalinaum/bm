from __future__ import annotations

import json
from datetime import date

import pandas as pd
import streamlit as st

from bm.benchmark import run_benchmark
from bm.bybit import BybitClient
from bm.config import APP_TITLE, DEFAULT_END, DEFAULT_START, SUPPORTED_INTERVAL, SUPPORTED_SYMBOLS
from bm.charts import build_equity_chart, build_price_chart, build_runtime_chart
from bm.models import MarketDataRequest, StrategyConfig
from bm.strategies import STRATEGIES


def is_expanded(chart_id: str) -> bool:
    return st.session_state.get("expanded_chart_id") == chart_id


def set_expanded_chart(chart_id: str) -> None:
    st.session_state["expanded_chart_id"] = chart_id


def clear_expanded_chart() -> None:
    st.session_state["expanded_chart_id"] = None


def store_results(
    *,
    symbol: str,
    start_date: date,
    end_date: date,
    benchmark_summaries: list[dict[str, float | str]],
    exports: list[dict[str, object]],
    rendered_results: list[tuple[str, pd.DataFrame]],
) -> None:
    st.session_state["benchmark_results"] = {
        "symbol": symbol,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "summaries": benchmark_summaries,
        "exports": exports,
        "rendered_results": rendered_results,
    }


def load_results() -> dict[str, object] | None:
    return st.session_state.get("benchmark_results")


def render_expand_controls(chart_id: str, label: str) -> None:
    control_left, control_right = st.columns([1, 4])
    if is_expanded(chart_id):
        control_left.button(
            f"{label} 닫기",
            key=f"collapse:{chart_id}",
            on_click=clear_expanded_chart,
            use_container_width=True,
        )
    else:
        control_left.button(
            f"{label} 확대",
            key=f"expand:{chart_id}",
            on_click=set_expanded_chart,
            args=(chart_id,),
            use_container_width=True,
        )


def render_chart(figure, chart_id: str, label: str, default_height: int, expanded_height: int) -> None:
    render_expand_controls(chart_id, label)
    figure.update_layout(height=expanded_height if is_expanded(chart_id) else default_height)
    st.plotly_chart(figure, use_container_width=True)


def main() -> None:
    st.set_page_config(page_title=APP_TITLE, layout="wide")
    st.title(APP_TITLE)
    st.caption("Bybit daily candles, Korean-style chart colors, and strategy runtime benchmarks.")
    st.session_state.setdefault("expanded_chart_id", None)
    st.session_state.setdefault("benchmark_results", None)

    client = BybitClient()
    with st.sidebar:
        st.header("Inputs")
        symbol = st.selectbox("Symbol", SUPPORTED_SYMBOLS, index=0)
        start_date = st.date_input("Start date", value=date.fromisoformat(DEFAULT_START))
        end_date = st.date_input("End date", value=date.fromisoformat(DEFAULT_END))
        force_refresh = st.checkbox("Refresh cached market data", value=False)
        iterations = st.slider("Benchmark iterations", min_value=3, max_value=50, value=10)
        warmups = st.slider("Warmup runs", min_value=0, max_value=10, value=2)

        st.subheader("Strategies")
        selected_strategies = st.multiselect(
            "Select strategies",
            options=list(STRATEGIES.keys()),
            default=list(STRATEGIES.keys()),
            format_func=lambda key: STRATEGIES[key].label,
        )

        configs = {
            "ma_rsi": {
                "fast_window": st.number_input("MA fast window", min_value=2, max_value=60, value=10),
                "slow_window": st.number_input("MA slow window", min_value=5, max_value=120, value=30),
                "rsi_period": st.number_input("RSI period", min_value=2, max_value=60, value=14),
                "rsi_threshold": st.number_input("RSI buy threshold", min_value=10.0, max_value=60.0, value=45.0),
            },
            "bollinger": {
                "window": st.number_input("Bollinger window", min_value=5, max_value=60, value=20),
                "num_std": st.number_input("Std dev multiplier", min_value=1.0, max_value=4.0, value=2.0),
            },
        }

        run_clicked = st.button("Run benchmark", type="primary", use_container_width=True)

    saved_results = load_results()

    if not run_clicked and saved_results is None:
        st.info("Choose a symbol, tweak strategy settings, and run the benchmark.")
        return

    if run_clicked and not selected_strategies:
        st.warning("Select at least one strategy.")
        return

    if run_clicked:
        request = MarketDataRequest(
            symbol=symbol,
            interval=SUPPORTED_INTERVAL,
            start_date=start_date,
            end_date=end_date,
            force_refresh=force_refresh,
        )

        with st.spinner("Loading market data and running benchmarks..."):
            dataframe = client.get_ohlcv(request)
            benchmark_summaries: list[dict[str, float | str]] = []
            exports: list[dict[str, object]] = []
            rendered_results: list[tuple[str, pd.DataFrame]] = []

            for strategy_id in selected_strategies:
                benchmark_result, result_frame = run_benchmark(
                    dataframe,
                    symbol=symbol,
                    strategy_config=StrategyConfig(strategy_id=strategy_id, params=configs[strategy_id]),
                    iterations=iterations,
                    warmups=warmups,
                )
                benchmark_summaries.append(
                    {
                        "strategy": STRATEGIES[strategy_id].label,
                        "average_ms": benchmark_result.average_ms,
                        "min_ms": benchmark_result.min_ms,
                        "max_ms": benchmark_result.max_ms,
                    }
                )
                exports.append(benchmark_result.to_dict())
                rendered_results.append((strategy_id, result_frame))

        store_results(
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
            benchmark_summaries=benchmark_summaries,
            exports=exports,
            rendered_results=rendered_results,
        )
        saved_results = load_results()

    if saved_results is None:
        st.info("Choose a symbol, tweak strategy settings, and run the benchmark.")
        return

    symbol = str(saved_results["symbol"])
    start_date = date.fromisoformat(str(saved_results["start_date"]))
    end_date = date.fromisoformat(str(saved_results["end_date"]))
    benchmark_summaries = list(saved_results["summaries"])
    exports = list(saved_results["exports"])
    rendered_results = list(saved_results["rendered_results"])

    summary_df = pd.DataFrame(benchmark_summaries)
    st.subheader("Benchmark Summary")
    st.dataframe(summary_df, use_container_width=True)
    render_chart(
        build_runtime_chart(benchmark_summaries),
        chart_id="runtime",
        label="성능 차트",
        default_height=420,
        expanded_height=720,
    )

    export_name = f"{symbol.lower()}_{start_date.isoformat()}_{end_date.isoformat()}_benchmark.json"
    st.download_button(
        "Download benchmark JSON",
        data=json.dumps(exports, indent=2),
        file_name=export_name,
        mime="application/json",
    )

    for strategy_id, result in rendered_results:
        strategy = STRATEGIES[strategy_id]
        st.subheader(strategy.label)
        metrics = next(item["metrics"] for item in exports if item["strategy_id"] == strategy_id)
        metric_columns = st.columns(4)
        metric_columns[0].metric("Cumulative Return", f"{metrics['cumulative_return']:.2%}")
        metric_columns[1].metric("Max Drawdown", f"{metrics['max_drawdown']:.2%}")
        metric_columns[2].metric("Trades", f"{int(metrics['trade_count'])}")
        metric_columns[3].metric("Win Rate", f"{metrics['win_rate']:.2%}")

        price_chart_id = f"{strategy_id}:price"
        equity_chart_id = f"{strategy_id}:equity"
        expanded_chart_id = st.session_state.get("expanded_chart_id")

        if expanded_chart_id == price_chart_id:
            render_chart(
                build_price_chart(result, strategy_id),
                chart_id=price_chart_id,
                label=f"{strategy.label} 가격 차트",
                default_height=520,
                expanded_height=920,
            )
        elif expanded_chart_id == equity_chart_id:
            render_chart(
                build_equity_chart(result),
                chart_id=equity_chart_id,
                label=f"{strategy.label} 수익 곡선",
                default_height=420,
                expanded_height=760,
            )
        else:
            chart_left, chart_right = st.columns(2)
            with chart_left:
                render_chart(
                    build_price_chart(result, strategy_id),
                    chart_id=price_chart_id,
                    label=f"{strategy.label} 가격 차트",
                    default_height=520,
                    expanded_height=920,
                )
            with chart_right:
                render_chart(
                    build_equity_chart(result),
                    chart_id=equity_chart_id,
                    label=f"{strategy.label} 수익 곡선",
                    default_height=420,
                    expanded_height=760,
                )


if __name__ == "__main__":
    main()
