"""CLI demo for the micro-cap screening strategy.

This module intentionally uses in-memory sample data so the project can run
out of the box without API keys. Swap providers in `build_demo_app` to wire
real services.
"""

from __future__ import annotations

import argparse
from datetime import date, timedelta

from stock_analysis.app import StrategyApp
from stock_analysis.config import StrategyConfig
from stock_analysis.domain.models import NewsItem, PriceBar, TickerProfile
from stock_analysis.providers.in_memory import InMemoryMarketDataProvider, InMemoryNewsProvider
from stock_analysis.providers.sentiment import KeywordSentimentProvider


def _make_synthetic_bars(start: date, closes: list[float]) -> list[PriceBar]:
    """Generate OHLCV bars from a list of close prices for local demo use."""
    bars: list[PriceBar] = []
    for idx, close in enumerate(closes):
        day = start + timedelta(days=idx)
        bars.append(
            PriceBar(
                day=day,
                open=close * 0.98,
                high=close * 1.04,
                low=close * 0.95,
                close=close,
                volume=500_000 + idx * 1_000,
            )
        )
    return bars


def build_demo_app() -> StrategyApp:
    """Build a fully wired app with example data and default rules."""
    as_of = date.today()
    start = as_of - timedelta(days=90)

    profiles = [
        TickerProfile(ticker="ABCD", market_cap=120_000_000, exchange="NASDAQ"),
        TickerProfile(ticker="WXYZ", market_cap=250_000_000, exchange="NYSE"),
        TickerProfile(ticker="MEGA", market_cap=2_000_000_000, exchange="NYSE"),
    ]

    prices = {
        "ABCD": _make_synthetic_bars(
            start,
            [
                5.0,
                4.7,
                5.3,
                4.8,
                5.2,
                4.6,
                5.1,
                4.5,
                4.9,
                4.4,
            ]
            * 7,
        ),
        "WXYZ": _make_synthetic_bars(start, [3.2, 3.0, 2.8, 2.6, 2.4, 2.3, 2.2, 2.1, 2.0, 1.95] * 7),
        "MEGA": _make_synthetic_bars(start, [20.0] * 70),
    }

    news = [
        NewsItem(ticker="ABCD", published_on=as_of - timedelta(days=10), headline="ABCD secures partnership for growth"),
        NewsItem(ticker="ABCD", published_on=as_of - timedelta(days=3), headline="ABCD reports contract expansion"),
        NewsItem(ticker="WXYZ", published_on=as_of - timedelta(days=2), headline="WXYZ faces bankruptcy concern"),
    ]

    market_provider = InMemoryMarketDataProvider(profiles=profiles, prices_by_ticker=prices)
    news_provider = InMemoryNewsProvider(news_items=news)
    sentiment_provider = KeywordSentimentProvider()
    config = StrategyConfig()

    return StrategyApp.build(
        market_data=market_provider,
        news_provider=news_provider,
        sentiment_provider=sentiment_provider,
        config=config,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Micro-cap mean reversion screener with news sentiment filter")
    parser.add_argument("--as-of", help="Date in YYYY-MM-DD format. Defaults to today.")
    args = parser.parse_args()

    as_of = date.fromisoformat(args.as_of) if args.as_of else date.today()
    app = build_demo_app()
    candidates = app.run_daily_screen(as_of=as_of)

    if not candidates:
        print("No candidates found.")
        return

    print("Candidates:")
    for candidate in candidates:
        print(
            f"- {candidate.ticker}: price={candidate.current_price:.2f}, "
            f"low={candidate.three_month_low:.2f}, std={candidate.volatility_std:.4f}, "
            f"atr%={candidate.atr_pct:.2f}, sentiment={candidate.sentiment_score:.2f}"
        )


if __name__ == "__main__":
    main()
