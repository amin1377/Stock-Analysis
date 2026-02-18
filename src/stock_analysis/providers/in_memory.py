"""In-memory provider implementations.

These are useful for local experimentation, tests, and as a template for
building real API-backed adapters.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date

from stock_analysis.domain.models import NewsItem, PriceBar, TickerProfile
from stock_analysis.providers.base import MarketDataProvider, NewsProvider


class InMemoryMarketDataProvider(MarketDataProvider):
    """Simple provider backed by Python dictionaries.

    Replace this class with a yfinance/Finnhub/Polygon adapter without changing
    any screener logic.
    """

    def __init__(self, profiles: list[TickerProfile], prices_by_ticker: dict[str, list[PriceBar]]) -> None:
        self._profiles = profiles
        self._prices_by_ticker = prices_by_ticker

    def list_tickers(self) -> list[TickerProfile]:
        return self._profiles

    def get_price_history(self, ticker: str, start: date, end: date) -> list[PriceBar]:
        bars = self._prices_by_ticker.get(ticker, [])
        return [bar for bar in bars if start <= bar.day <= end]


class InMemoryNewsProvider(NewsProvider):
    """News provider backed by Python dictionaries."""

    def __init__(self, news_items: list[NewsItem]) -> None:
        grouped: dict[str, list[NewsItem]] = defaultdict(list)
        for item in news_items:
            grouped[item.ticker].append(item)
        self._news_by_ticker = dict(grouped)

    def get_news(self, ticker: str, start: date, end: date) -> list[NewsItem]:
        items = self._news_by_ticker.get(ticker, [])
        return [item for item in items if start <= item.published_on <= end]
