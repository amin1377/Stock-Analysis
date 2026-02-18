"""Provider interfaces.

These abstract protocols are the key extension seam for replacing market data,
news sources, and sentiment tooling (including an LLM-based sentiment adapter).
"""

from __future__ import annotations

from datetime import date
from typing import Protocol

from stock_analysis.domain.models import NewsItem, PriceBar, SentimentReport, TickerProfile


class MarketDataProvider(Protocol):
    """Abstraction for price history and ticker profile data."""

    def list_tickers(self) -> list[TickerProfile]:
        """Return ticker profiles used to define the universe."""

    def get_price_history(self, ticker: str, start: date, end: date) -> list[PriceBar]:
        """Return daily OHLCV bars for the interval [start, end]."""


class NewsProvider(Protocol):
    """Abstraction for ticker-specific financial news retrieval."""

    def get_news(self, ticker: str, start: date, end: date) -> list[NewsItem]:
        """Return relevant news items for a ticker and date window."""


class SentimentProvider(Protocol):
    """Abstraction for sentiment scoring.

    Any implementation can be plugged in:
    - rule based keyword scorer
    - finance transformer model
    - hosted LLM API
    """

    def analyze(self, ticker: str, news: list[NewsItem]) -> SentimentReport:
        """Aggregate sentiment for a ticker's news set."""
