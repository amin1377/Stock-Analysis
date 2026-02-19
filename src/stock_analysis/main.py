"""CLI entry point.

Default mode is `live` and uses free external sources:
- SEC ticker universe file
- Yahoo Finance public prices/news endpoints
- Keyword-based sentiment model

Use `--mode demo` for deterministic synthetic sample data.
"""

from __future__ import annotations

import argparse
from datetime import date, timedelta

from stock_analysis.app import StrategyApp
from stock_analysis.config import StrategyConfig
from stock_analysis.domain.models import NewsItem, PriceBar, TickerProfile
from stock_analysis.providers.external import YahooFinanceMarketDataProvider, YahooFinanceNewsProvider
from stock_analysis.providers.in_memory import InMemoryMarketDataProvider, InMemoryNewsProvider
from stock_analysis.providers.sentiment import KeywordSentimentProvider


def _make_synthetic_bars(start: date, closes: list[float]) -> list[PriceBar]:
    """Generate OHLCV bars from synthetic close prices for demo mode."""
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
    """Build the deterministic demo application wiring."""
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
            [5.0, 4.7, 5.3, 4.8, 5.2, 4.6, 5.1, 4.5, 4.9, 4.4] * 7,
        ),
        "WXYZ": _make_synthetic_bars(start, [3.2, 3.0, 2.8, 2.6, 2.4, 2.3, 2.2, 2.1, 2.0, 1.95] * 7),
        "MEGA": _make_synthetic_bars(start, [20.0] * 70),
    }

    news = [
        NewsItem(ticker="ABCD", published_on=as_of - timedelta(days=10), headline="ABCD secures partnership for growth"),
        NewsItem(ticker="ABCD", published_on=as_of - timedelta(days=3), headline="ABCD reports contract expansion"),
        NewsItem(ticker="WXYZ", published_on=as_of - timedelta(days=2), headline="WXYZ faces bankruptcy concern"),
    ]

    return StrategyApp.build(
        market_data=InMemoryMarketDataProvider(profiles=profiles, prices_by_ticker=prices),
        news_provider=InMemoryNewsProvider(news_items=news),
        sentiment_provider=KeywordSentimentProvider(),
        config=StrategyConfig(),
    )


def build_live_app(max_tickers: int, sec_user_agent: str) -> StrategyApp:
    """Build live application wiring using free external endpoints."""
    config = StrategyConfig()
    config.data.max_tickers_to_scan = max_tickers
    config.data.sec_user_agent = sec_user_agent

    return StrategyApp.build(
        market_data=YahooFinanceMarketDataProvider(
            max_tickers_to_scan=config.data.max_tickers_to_scan,
            sec_user_agent=config.data.sec_user_agent,
        ),
        news_provider=YahooFinanceNewsProvider(user_agent=config.data.sec_user_agent),
        sentiment_provider=KeywordSentimentProvider(),
        config=config,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Micro-cap mean reversion screener with news sentiment filter")
    parser.add_argument("--as-of", help="Date in YYYY-MM-DD format. Defaults to today.")
    parser.add_argument("--mode", choices=["live", "demo"], default="live", help="Data mode to run.")
    parser.add_argument("--max-tickers", type=int, default=80, help="Max SEC symbols to scan in live mode.")
    parser.add_argument(
        "--sec-user-agent",
        default="stock-analysis-bot/1.0",
        help="User-Agent for SEC/Yahoo endpoints (prefer a real contact string).",
    )
    args = parser.parse_args()

    as_of = date.fromisoformat(args.as_of) if args.as_of else date.today()
    app = build_demo_app() if args.mode == "demo" else build_live_app(args.max_tickers, args.sec_user_agent)

    try:
        candidates = app.run_daily_screen(as_of=as_of)
    except Exception as exc:  # keep CLI robust in constrained environments
        if args.mode == "live":
            print(f"Live mode failed ({exc}). Falling back to demo mode.")
            app = build_demo_app()
            candidates = app.run_daily_screen(as_of=as_of)
            args.mode = "demo-fallback"
        else:
            raise

    if not candidates:
        print("No candidates found.")
        return

    print(f"Candidates ({args.mode} mode):")
    for candidate in candidates:
        print(
            f"- {candidate.ticker}: price={candidate.current_price:.2f}, "
            f"low={candidate.three_month_low:.2f}, std={candidate.volatility_std:.4f}, "
            f"atr%={candidate.atr_pct:.2f}, sentiment={candidate.sentiment_score:.2f}"
        )


if __name__ == "__main__":
    main()
