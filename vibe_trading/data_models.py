from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Iterable, List


@dataclass(frozen=True)
class MutualFundTrade:
    """Represents a mutual fund net buy/sell record for a stock."""

    symbol: str
    net_value: float
    market: str
    trade_date: date

    @staticmethod
    def from_row(row: dict) -> "MutualFundTrade":
        """Create a record from a dictionary row.

        The helper is intentionally defensive so that it can ingest data parsed from
        CSV or JSON responses without being overly strict about the key names.
        """

        symbol = row.get("symbol") or row.get("Code") or row.get("證券代號")
        if not symbol:
            raise ValueError("Mutual fund trade row must include a symbol")

        net_value = row.get("net_value") or row.get("DiffShare") or row.get("買賣超股數")
        if net_value is None:
            raise ValueError("Mutual fund trade row must include a net buy/sell value")

        market = (row.get("market") or row.get("Exchange") or row.get("市場")) or "UNKNOWN"
        trade_date_value = row.get("trade_date") or row.get("Date") or row.get("日期")
        if isinstance(trade_date_value, date):
            trade_dt = trade_date_value
        else:
            # Try to parse YYYYMMDD or YYYY/MM/DD strings.
            text = str(trade_date_value)
            text = text.replace("/", "").strip()
            if len(text) == 8 and text.isdigit():
                trade_dt = date(int(text[:4]), int(text[4:6]), int(text[6:]))
            else:
                raise ValueError("Unsupported date format for mutual fund trade row")

        return MutualFundTrade(symbol=symbol, net_value=float(net_value), market=str(market), trade_date=trade_dt)


@dataclass(frozen=True)
class Candle:
    """Represents a single OHLC candle."""

    timestamp: str
    open: float
    high: float
    low: float
    close: float

    @staticmethod
    def from_row(row: dict) -> "Candle":
        """Create a candle from a dictionary row or parsed CSV line."""

        return Candle(
            timestamp=str(row["timestamp"]),
            open=float(row["open"]),
            high=float(row["high"]),
            low=float(row["low"]),
            close=float(row["close"]),
        )


def ensure_candles(candles: Iterable[Candle]) -> List[Candle]:
    """Return the candles as a list while validating basic invariants."""

    result = list(candles)
    if not result:
        raise ValueError("At least one candle is required to perform analysis")
    return result
