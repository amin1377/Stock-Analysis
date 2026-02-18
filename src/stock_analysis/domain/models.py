"""Domain models used across the screening and trading workflow.

The project keeps models in one place so every module speaks the same
"language" and provider implementations stay easy to replace.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date


@dataclass(slots=True)
class PriceBar:
    """A single daily OHLCV bar.

    Attributes:
        day: Trading day represented by this bar.
        open: Opening price.
        high: High price.
        low: Low price.
        close: Closing price.
        volume: Total traded shares.
    """

    day: date
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(slots=True)
class NewsItem:
    """News article metadata and text for sentiment analysis."""

    ticker: str
    published_on: date
    headline: str
    summary: str = ""
    source: str = ""


@dataclass(slots=True)
class TickerProfile:
    """Company-level metadata used to define the stock universe."""

    ticker: str
    market_cap: float
    exchange: str = ""


@dataclass(slots=True)
class VolatilityStats:
    """Volatility and range-position metrics for one ticker."""

    ticker: str
    daily_return_std: float
    atr_pct: float
    swing_days_over_10pct: int
    three_month_low: float
    three_month_high: float
    current_price: float

    @property
    def distance_from_low_pct(self) -> float:
        """How far current price is above the 3-month low, in percent."""
        if self.three_month_low <= 0:
            return 0.0
        return ((self.current_price - self.three_month_low) / self.three_month_low) * 100.0


@dataclass(slots=True)
class SentimentReport:
    """Aggregated sentiment output for recent ticker news."""

    ticker: str
    average_score: float
    has_hard_negative_flag: bool
    matched_keywords: list[str] = field(default_factory=list)
    article_count: int = 0


@dataclass(slots=True)
class Candidate:
    """Final buy candidate after all screener rules pass."""

    ticker: str
    current_price: float
    three_month_low: float
    volatility_std: float
    atr_pct: float
    swing_days_over_10pct: int
    sentiment_score: float
    sentiment_notes: str


@dataclass(slots=True)
class Position:
    """Open simulated position used by the strategy execution layer."""

    ticker: str
    entry_price: float
    entry_day: date
    target_price: float
    stop_price: float
    max_holding_days: int
