"""Signal generation utilities for the Vibe trading workflow."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Literal, Sequence

from .data_models import Candle, ensure_candles


@dataclass
class BaselineResult:
    value: float
    window: int


def compute_baseline(closes: Sequence[float], window: int = 300) -> BaselineResult:
    """Compute the baseline using the most recent ``window`` closing prices."""

    if not closes:
        raise ValueError("At least one closing price is required to compute the baseline")

    if window <= 0:
        raise ValueError("window must be a positive integer")

    relevant = closes[-window:]
    baseline_value = sum(relevant) / len(relevant)
    return BaselineResult(value=baseline_value, window=len(relevant))


def detect_three_sisters(candles: Sequence[Candle]) -> Literal["bullish", "bearish", "none"]:
    """Detect the "Three Sisters" pattern.

    The implementation models the pattern as three consecutive candles with
    steadily rising closes (bullish) or falling closes (bearish). Additionally,
    each candle must close above its open for the bullish case and below its open
    for the bearish case. If neither condition is met the result is ``"none"``.
    """

    items = ensure_candles(candles)
    if len(items) < 3:
        return "none"

    last_three = items[-3:]
    closes = [c.close for c in last_three]
    opens = [c.open for c in last_three]

    if closes[0] < closes[1] < closes[2] and all(c.close > o for c, o in zip(last_three, opens)):
        return "bullish"
    if closes[0] > closes[1] > closes[2] and all(c.close < o for c, o in zip(last_three, opens)):
        return "bearish"
    return "none"


def parabolic_sar(
    candles: Iterable[Candle],
    *,
    step: float = 0.02,
    max_step: float = 0.2,
) -> List[float]:
    """Compute a Parabolic SAR series for the provided candles.

    The implementation is a straightforward translation of the classic SAR
    algorithm and is intentionally dependency free so that it can run in
    lightweight automation environments.
    """

    items = ensure_candles(candles)
    if len(items) < 2:
        return [items[0].close]

    sar_values: List[float] = []
    trend_up = items[1].close >= items[0].close
    extreme = max(items[0].high, items[1].high) if trend_up else min(items[0].low, items[1].low)
    sar = items[0].low if trend_up else items[0].high
    acceleration = step

    for idx, candle in enumerate(items):
        if idx < 2:
            sar_values.append(sar)
            continue

        prev_sar = sar
        sar = prev_sar + acceleration * (extreme - prev_sar)

        if trend_up:
            sar = min(sar, items[idx - 1].low, items[idx - 2].low)
        else:
            sar = max(sar, items[idx - 1].high, items[idx - 2].high)

        reverse = False
        if trend_up:
            if candle.low < sar:
                reverse = True
        else:
            if candle.high > sar:
                reverse = True

        if reverse:
            trend_up = not trend_up
            sar = extreme
            extreme = candle.high if trend_up else candle.low
            acceleration = step
            sar_values.append(sar)
            continue

        if trend_up:
            if candle.high > extreme:
                extreme = candle.high
                acceleration = min(acceleration + step, max_step)
        else:
            if candle.low < extreme:
                extreme = candle.low
                acceleration = min(acceleration + step, max_step)

        sar_values.append(sar)

    return sar_values


def generate_signal(
    candles: Sequence[Candle],
    *,
    baseline_window: int = 300,
) -> Literal["long", "short", "none"]:
    """Generate a trading signal based on the baseline, pattern and SAR."""

    items = ensure_candles(candles)
    closes = [c.close for c in items]
    baseline = compute_baseline(closes, window=baseline_window)
    pattern = detect_three_sisters(items)
    sar_values = parabolic_sar(items)
    last_candle = items[-1]
    last_sar = sar_values[-1]

    if pattern == "bullish" and last_candle.close > baseline.value and last_sar < last_candle.close:
        return "long"
    if pattern == "bearish" and last_candle.close < baseline.value and last_sar > last_candle.close:
        return "short"
    return "none"
