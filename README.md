# Stock-Analysis

A modular implementation of a **volatile micro-cap stock screener with news sentiment filtering**.

## What now works out-of-the-box

By default, the CLI now runs in **live mode** with free external data:

- **Universe source:** SEC company tickers dataset (free, no key)
- **Price data:** Yahoo Finance via Yahoo Finance public endpoints
- **News data:** Yahoo Finance news via Yahoo Finance public endpoints
- **Sentiment model:** local keyword-based sentiment (no key)

A deterministic **demo mode** is also available for quick local verification.

---

## Architecture (modular and swappable)

```text
src/stock_analysis/
  app.py                      # App wiring/orchestration
  config.py                   # Config dataclasses
  main.py                     # CLI

  domain/models.py            # Shared data models

  providers/
    base.py                   # Provider protocols/interfaces
    in_memory.py              # Demo providers
    external.py               # SEC + Yahoo Finance providers
    sentiment.py              # Keyword and VADER providers

  engine/
    analytics.py              # Volatility calculations
    screener.py               # Screening pipeline
    trade_manager.py          # +15% target / stop / max-hold rules
```

To replace underlying tools, implement the interfaces in `providers/base.py` and inject your class into `StrategyApp.build(...)`.

---

## Install

```bash
python -m pip install -e .
```

---

## Usage

### Live mode (default)

```bash
PYTHONPATH=src python -m stock_analysis.main --max-tickers 80 --sec-user-agent "your-email@example.com"
```

Notes:
- SEC requests require a user-agent identifier. Prefer a real email/contact string.
- Keep `--max-tickers` modest initially (e.g., 50–150) to avoid long runs.
- If your environment blocks outbound HTTPS/proxy traffic, live mode may return no results.

### Demo mode

```bash
PYTHONPATH=src python -m stock_analysis.main --mode demo
```

---

## Strategy flow

1. Build U.S. micro-cap universe (`market_cap <= threshold`).
2. Compute volatility/range metrics over ~3 months.
3. Keep names near recent lows.
4. Pull recent news and compute sentiment.
5. Exclude hard-negative news cases (bankruptcy/fraud/etc.).
6. Output candidates.
7. Manage positions with +15% take-profit, stop-loss, max-hold controls.

---

## Disclaimer

Educational software only, not investment advice.
