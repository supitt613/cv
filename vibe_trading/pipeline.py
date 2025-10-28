"""High level orchestration for the Vibe trading workflow."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Dict, Iterable, List, Sequence

from .data_models import Candle, MutualFundTrade
from .mutual_fund import group_trades_by_date, rank_top_symbols
from .signals import BaselineResult, compute_baseline, generate_signal


@dataclass
class DailyAnalysis:
    trade_date: date
    top_buys: List[str]
    top_sells: List[str]
    signals: Dict[str, str]
    baseline: BaselineResult


class VibeTradingEngine:
    """Coordinates the steps required to generate trading decisions."""

    def __init__(self, candles_provider: "CandlesProvider") -> None:
        self._candles_provider = candles_provider

    def analyse(
        self,
        trades: Iterable[MutualFundTrade],
        *,
        baseline_window: int = 300,
    ) -> List[DailyAnalysis]:
        grouped = group_trades_by_date(trades)
        analyses: List[DailyAnalysis] = []

        for trade_date, date_trades in sorted(grouped.items()):
            top_buys = [symbol for symbol, _ in rank_top_symbols(date_trades, side="buy")]
            top_sells = [symbol for symbol, _ in rank_top_symbols(date_trades, side="sell")]
            signals: Dict[str, str] = {}
            baseline = BaselineResult(value=0.0, window=0)

            for symbol in set(top_buys + top_sells):
                candles = self._candles_provider.get_candles(symbol, trade_date)
                if not candles:
                    continue
                signal = generate_signal(candles, baseline_window=baseline_window)
                signals[symbol] = signal
                if not baseline.window:
                    baseline = compute_baseline([c.close for c in candles], window=baseline_window)

            analyses.append(
                DailyAnalysis(
                    trade_date=trade_date,
                    top_buys=top_buys,
                    top_sells=top_sells,
                    signals=signals,
                    baseline=baseline,
                )
            )

        return analyses


class CandlesProvider:
    """Abstract source of intraday candles."""

    def get_candles(self, symbol: str, trade_date: date) -> Sequence[Candle]:
        raise NotImplementedError


class StaticCandlesProvider(CandlesProvider):
    """Simple provider backed by an in-memory dictionary."""

    def __init__(self, mapping: Dict[str, Sequence[Candle]]) -> None:
        self._mapping = mapping

    def get_candles(self, symbol: str, trade_date: date) -> Sequence[Candle]:  # noqa: D401
        """Return the candles for ``symbol`` ignoring ``trade_date``."""

        return self._mapping.get(symbol, [])
