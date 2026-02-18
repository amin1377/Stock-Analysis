"""Technical analytics helpers for volatility and range-position checks."""

from __future__ import annotations

from math import sqrt

from stock_analysis.domain.models import PriceBar, VolatilityStats


def _stddev(values: list[float]) -> float:
    """Compute population standard deviation for a list of values."""
    if not values:
        return 0.0
    mean = sum(values) / len(values)
    variance = sum((value - mean) ** 2 for value in values) / len(values)
    return sqrt(variance)


def compute_volatility_stats(ticker: str, bars: list[PriceBar]) -> VolatilityStats | None:
    """Compute volatility metrics from historical price bars.

    Returns None when there is not enough data.
    """

    if len(bars) < 2:
        return None

    closes = [bar.close for bar in bars]
    lows = [bar.low for bar in bars]
    highs = [bar.high for bar in bars]

    returns: list[float] = []
    swing_days = 0
    true_ranges: list[float] = []

    for i in range(1, len(bars)):
        prev_close = bars[i - 1].close
        current = bars[i]

        if prev_close > 0:
            ret = (current.close - prev_close) / prev_close
            returns.append(ret)
            if abs(ret) >= 0.10:
                swing_days += 1

        # True range considers intraday and gap movement.
        tr = max(
            current.high - current.low,
            abs(current.high - prev_close),
            abs(current.low - prev_close),
        )
        true_ranges.append(tr)

    current_price = closes[-1]
    avg_true_range = sum(true_ranges) / len(true_ranges) if true_ranges else 0.0
    atr_pct = (avg_true_range / current_price) * 100.0 if current_price > 0 else 0.0

    return VolatilityStats(
        ticker=ticker,
        daily_return_std=_stddev(returns),
        atr_pct=atr_pct,
        swing_days_over_10pct=swing_days,
        three_month_low=min(lows),
        three_month_high=max(highs),
        current_price=current_price,
    )
