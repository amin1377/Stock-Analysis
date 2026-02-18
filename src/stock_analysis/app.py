"""Application orchestration entry-points."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from stock_analysis.config import StrategyConfig
from stock_analysis.domain.models import Candidate
from stock_analysis.engine.screener import MicroCapMeanReversionScreener
from stock_analysis.engine.trade_manager import TradeManager
from stock_analysis.providers.base import MarketDataProvider, NewsProvider, SentimentProvider


@dataclass(slots=True)
class StrategyApp:
    """High-level facade that wires screener and trade manager."""

    screener: MicroCapMeanReversionScreener
    trade_manager: TradeManager

    @classmethod
    def build(
        cls,
        market_data: MarketDataProvider,
        news_provider: NewsProvider,
        sentiment_provider: SentimentProvider,
        config: StrategyConfig,
    ) -> "StrategyApp":
        screener = MicroCapMeanReversionScreener(
            market_data=market_data,
            news_provider=news_provider,
            sentiment_provider=sentiment_provider,
            config=config,
        )
        return cls(screener=screener, trade_manager=TradeManager(config.trade))

    def run_daily_screen(self, as_of: date) -> list[Candidate]:
        """Return candidates for the current day."""
        return self.screener.screen(as_of)
