from __future__ import annotations

from datetime import date, timedelta

from vibe_trading.data_models import Candle, MutualFundTrade
from vibe_trading.mutual_fund import rank_top_symbols
from vibe_trading.pipeline import StaticCandlesProvider, VibeTradingEngine
from vibe_trading.signals import compute_baseline, detect_three_sisters, generate_signal, parabolic_sar


def build_candles(start_price: float, count: int, step: float = 0.5) -> list[Candle]:
    candles = []
    price = start_price
    for idx in range(count):
        open_price = price
        close_price = price + step
        candles.append(
            Candle(
                timestamp=f"2024-03-01 09:{idx:02d}",
                open=open_price,
                high=max(open_price, close_price) + 0.2,
                low=min(open_price, close_price) - 0.2,
                close=close_price,
            )
        )
        price = close_price
    return candles


def test_compute_baseline_uses_latest_values():
    closes = [float(i) for i in range(1, 11)]
    baseline = compute_baseline(closes, window=3)
    assert baseline.value == sum(closes[-3:]) / 3
    assert baseline.window == 3


def test_detect_three_sisters_bullish():
    candles = build_candles(100.0, 5)
    assert detect_three_sisters(candles) == "bullish"


def test_detect_three_sisters_bearish():
    candles = list(reversed(build_candles(100.0, 5)))
    bearish_candles = []
    for candle in candles:
        bearish_candles.append(
            Candle(
                timestamp=candle.timestamp,
                open=candle.close + 0.3,
                high=candle.high + 0.3,
                low=candle.low - 0.3,
                close=candle.close,
            )
        )
    assert detect_three_sisters(bearish_candles) == "bearish"


def test_parabolic_sar_output_length_matches():
    candles = build_candles(50.0, 10)
    sar = parabolic_sar(candles)
    assert len(sar) == len(candles)


def test_generate_signal_long():
    candles = build_candles(50.0, 305)
    assert generate_signal(candles, baseline_window=300) == "long"


def test_generate_signal_short():
    candles = build_candles(50.0, 305, step=-0.5)
    short_candles = []
    for candle in candles:
        short_candles.append(
            Candle(
                timestamp=candle.timestamp,
                open=candle.close + 0.3,
                high=candle.high + 0.3,
                low=candle.low - 0.3,
                close=candle.close,
            )
        )
    assert generate_signal(short_candles, baseline_window=300) == "short"


def test_rank_top_symbols_respects_side():
    today = date.today()
    trades = [
        MutualFundTrade(symbol="1101", net_value=1000.0, market="TWSE", trade_date=today),
        MutualFundTrade(symbol="2330", net_value=-2000.0, market="TWSE", trade_date=today),
        MutualFundTrade(symbol="2603", net_value=500.0, market="TWSE", trade_date=today),
    ]
    assert rank_top_symbols(trades, side="buy")[0][0] == "1101"
    assert rank_top_symbols(trades, side="sell")[0][0] == "2330"


def test_pipeline_generates_daily_analysis():
    start = date(2024, 3, 4)  # Monday
    trades = []
    for offset, symbol in enumerate(["1101", "2330", "2603", "0050"]):
        trades.append(
            MutualFundTrade(
                symbol=symbol,
                net_value=1000.0 - offset * 100,
                market="TWSE",
                trade_date=start + timedelta(days=offset),
            )
        )

    provider = StaticCandlesProvider({
        "1101": build_candles(50.0, 305),
        "2330": build_candles(150.0, 305, step=-0.4),
    })
    engine = VibeTradingEngine(provider)
    results = engine.analyse(trades, baseline_window=300)

    assert results[0].top_buys[0] == "1101"
    # ``2330`` lacks bullish confirmation so its signal should be short.
    assert results[1].signals.get("2330") in {"short", "none"}
