"""Utilities for working with Taiwan mutual fund trading data."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from typing import Dict, Iterable, List, Sequence, Tuple

from .data_models import MutualFundTrade


def aggregate_by_symbol(trades: Iterable[MutualFundTrade]) -> Dict[str, float]:
    """Aggregate net buy/sell values by stock symbol."""

    totals: Dict[str, float] = defaultdict(float)
    for trade in trades:
        totals[trade.symbol] += trade.net_value
    return dict(totals)


def rank_top_symbols(
    trades: Iterable[MutualFundTrade],
    *,
    top_n: int = 8,
    side: str = "buy",
) -> List[Tuple[str, float]]:
    """Return the top *top_n* symbols ranked by net buy or sell value.

    Args:
        trades: Iterable of :class:`MutualFundTrade` instances.
        top_n: Number of symbols to return.
        side: "buy" for net buy ranking, "sell" for net sell ranking.
    """

    side_key = side.lower()
    if side_key not in {"buy", "sell"}:
        raise ValueError("side must be either 'buy' or 'sell'")

    aggregated = aggregate_by_symbol(trades)
    reverse = side_key == "buy"
    sorted_items = sorted(aggregated.items(), key=lambda item: item[1], reverse=reverse)
    if side_key == "sell":
        # For sell ranking we want the largest negative values, so resort ascending and
        # take the first ``top_n`` entries after sorting by value.
        sorted_items = sorted_items[:]
        sorted_items.sort(key=lambda item: item[1])
    return sorted_items[:top_n]


def filter_trades_for_weekday(
    trades: Sequence[MutualFundTrade],
    weekday: int,
) -> List[MutualFundTrade]:
    """Return trades that match the requested weekday.

    Args:
        trades: List of :class:`MutualFundTrade` instances.
        weekday: Monday is 0 and Sunday is 6 following ``datetime.date.weekday``.
    """

    if not 0 <= weekday <= 6:
        raise ValueError("weekday must be within 0..6")
    return [trade for trade in trades if trade.trade_date.weekday() == weekday]


def group_trades_by_date(trades: Iterable[MutualFundTrade]) -> Dict[date, List[MutualFundTrade]]:
    grouped: Dict[date, List[MutualFundTrade]] = defaultdict(list)
    for trade in trades:
        grouped[trade.trade_date].append(trade)
    return dict(grouped)
