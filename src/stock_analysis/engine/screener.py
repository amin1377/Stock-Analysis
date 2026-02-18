"""Core screener logic combining universe, volatility, and sentiment filters."""

from __future__ import annotations

from datetime import date, timedelta

from stock_analysis.config import StrategyConfig
from stock_analysis.domain.models import Candidate, TickerProfile
from stock_analysis.engine.analytics import compute_volatility_stats
from stock_analysis.providers.base import MarketDataProvider, NewsProvider, SentimentProvider


class MicroCapMeanReversionScreener:
    """Runs the full candidate selection pipeline.

    This class is intentionally independent of any specific data source.
    Inject different providers to swap APIs or models.
    """

    def __init__(
        self,
        market_data: MarketDataProvider,
        news_provider: NewsProvider,
        sentiment_provider: SentimentProvider,
        config: StrategyConfig,
    ) -> None:
        self.market_data = market_data
        self.news_provider = news_provider
        self.sentiment_provider = sentiment_provider
        self.config = config

    def screen(self, as_of: date) -> list[Candidate]:
        """Run the full screening process for one date."""
        candidates: list[Candidate] = []
        for profile in self._micro_cap_universe(self.market_data.list_tickers()):
            candidate = self._evaluate_ticker(profile.ticker, as_of)
            if candidate:
                candidates.append(candidate)
        return sorted(candidates, key=lambda c: c.volatility_std, reverse=True)

    def _micro_cap_universe(self, profiles: list[TickerProfile]) -> list[TickerProfile]:
        """Filter tickers to U.S. micro-caps based on configured thresholds."""
        universe = []
        for profile in profiles:
            if profile.market_cap > self.config.universe.max_market_cap:
                continue
            if profile.exchange and profile.exchange not in self.config.universe.allowed_exchanges:
                continue
            universe.append(profile)
        return universe

    def _evaluate_ticker(self, ticker: str, as_of: date) -> Candidate | None:
        lookback_start = as_of - timedelta(days=self.config.volatility.lookback_days * 2)
        bars = self.market_data.get_price_history(ticker, lookback_start, as_of)
        # Keep only the latest N bars to normalize metric windows.
        bars = bars[-self.config.volatility.lookback_days :]
        stats = compute_volatility_stats(ticker, bars)
        if stats is None:
            return None

        if stats.daily_return_std < self.config.volatility.min_return_std:
            return None
        if stats.atr_pct < self.config.volatility.min_atr_pct:
            return None
        if stats.swing_days_over_10pct < self.config.volatility.min_swing_days_over_10pct:
            return None
        if stats.distance_from_low_pct > self.config.volatility.max_distance_from_low_pct:
            return None

        news_start = as_of - timedelta(days=self.config.sentiment.lookback_days)
        news = self.news_provider.get_news(ticker, news_start, as_of)
        sentiment = self.sentiment_provider.analyze(ticker, news)

        if sentiment.has_hard_negative_flag:
            return None
        if sentiment.average_score < self.config.sentiment.min_average_score:
            return None

        notes = "No hard-negative keywords detected"
        if sentiment.matched_keywords:
            notes = f"Matched keywords: {', '.join(sentiment.matched_keywords)}"

        return Candidate(
            ticker=ticker,
            current_price=stats.current_price,
            three_month_low=stats.three_month_low,
            volatility_std=stats.daily_return_std,
            atr_pct=stats.atr_pct,
            swing_days_over_10pct=stats.swing_days_over_10pct,
            sentiment_score=sentiment.average_score,
            sentiment_notes=notes,
        )
