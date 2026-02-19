"""Configuration objects for the strategy.

Keeping config in dataclasses makes strategy thresholds explicit and easy to
modify without touching business logic.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class UniverseConfig:
    """Rules for constructing the micro-cap universe."""

    max_market_cap: float = 300_000_000
    allowed_exchanges: set[str] = field(default_factory=lambda: {"NYSE", "NASDAQ", "AMEX"})


@dataclass(slots=True)
class VolatilityConfig:
    """Volatility and range-position thresholds."""

    min_return_std: float = 0.04
    min_atr_pct: float = 5.0
    min_swing_days_over_10pct: int = 5
    max_distance_from_low_pct: float = 10.0
    lookback_days: int = 63


@dataclass(slots=True)
class SentimentConfig:
    """News sentiment filter thresholds."""

    min_average_score: float = -0.15
    lookback_days: int = 90


@dataclass(slots=True)
class TradeConfig:
    """Position management rules."""

    target_gain_pct: float = 15.0
    stop_loss_pct: float = 10.0
    max_holding_days: int = 30


@dataclass(slots=True)
class DataConfig:
    """External data source settings for live mode."""

    max_tickers_to_scan: int = 120
    sec_user_agent: str = "stock-analysis-bot/1.0"


@dataclass(slots=True)
class StrategyConfig:
    """Top-level strategy configuration."""

    universe: UniverseConfig = field(default_factory=UniverseConfig)
    volatility: VolatilityConfig = field(default_factory=VolatilityConfig)
    sentiment: SentimentConfig = field(default_factory=SentimentConfig)
    trade: TradeConfig = field(default_factory=TradeConfig)
    data: DataConfig = field(default_factory=DataConfig)
