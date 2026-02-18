# Stock-Analysis

A modular reference implementation of a **volatile micro-cap stock screener with news sentiment filtering**.

The code is organized so you can easily replace the underlying tools:
- swap market data providers (Yahoo, Polygon, Finnhub, etc.)
- swap news providers (NewsAPI, RSS, paid feeds)
- swap sentiment engines (keyword rules, finetuned model, or LLM)

---

## Strategy implemented

This project formalizes the strategy you described:

1. Build a U.S. micro-cap universe (market cap below configurable threshold).
2. Measure 3-month volatility and keep only highly volatile names.
3. Keep only names trading near their recent 3-month lows.
4. Fetch recent news and score sentiment.
5. Exclude names with strong negative sentiment or hard red-flag keywords (bankruptcy/fraud/etc.).
6. Output candidates for mean-reversion entries.
7. Track open positions with:
   - +15% take-profit target
   - stop-loss (configurable)
   - max holding period (configurable)

---

## Architecture overview

```text
src/stock_analysis/
  app.py                      # High-level app facade/orchestration
  config.py                   # Strategy dataclass configuration
  main.py                     # CLI demo entry point

  domain/models.py            # Shared domain entities (PriceBar, Candidate, etc.)

  providers/
    base.py                   # Provider interfaces (MarketData, News, Sentiment)
    in_memory.py              # In-memory adapters for demo/testing
    sentiment.py              # Keyword sentiment adapter (replaceable)

  engine/
    analytics.py              # Volatility metric calculations
    screener.py               # Core screening pipeline
    trade_manager.py          # Entry/exit state management
```

The key design pattern is **dependency injection via provider interfaces** (`Protocol` classes in `providers/base.py`).
The screener does not know or care where data comes from.

---

## Quick start

### 1) Run the demo

```bash
PYTHONPATH=src python -m stock_analysis.main
```

The demo uses in-memory synthetic data and prints candidates.

### 2) Optional date override

```bash
PYTHONPATH=src python -m stock_analysis.main --as-of 2026-01-15
```

---

## How to swap tools

### Replace market data source

Implement `MarketDataProvider`:
- `list_tickers()`
- `get_price_history(ticker, start, end)`

Then pass it into `StrategyApp.build(...)`.

### Replace news source

Implement `NewsProvider`:
- `get_news(ticker, start, end)`

Then inject it instead of `InMemoryNewsProvider`.

### Replace sentiment model/LLM

Implement `SentimentProvider`:
- `analyze(ticker, news)`

You can connect:
- finance-specific NLP model
- hosted LLM API that returns structured sentiment
- hybrid rules + model approach

No screener logic changes are required as long as the interface is respected.

---

## Notes for production use

- Add robust logging and retries around API adapters.
- Add persistent storage for positions and historical runs.
- Add transaction costs, slippage, liquidity constraints, and borrow constraints in backtests.
- Tune thresholds using walk-forward validation before live trading.
- Consider adding a minimum average daily dollar-volume filter to avoid ultra-illiquid names.

---

## Disclaimer

This repository is educational and does not provide investment advice.
