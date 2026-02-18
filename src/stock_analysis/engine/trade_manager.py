"""Trade state management for the +15% take-profit strategy."""

from __future__ import annotations

from datetime import date

from stock_analysis.config import TradeConfig
from stock_analysis.domain.models import Candidate, Position


class TradeManager:
    """Tracks open positions and evaluates exit rules.

    This module keeps execution logic separate from screening logic so you can
    reuse the screener for alerts-only workflows.
    """

    def __init__(self, trade_config: TradeConfig) -> None:
        self.trade_config = trade_config
        self._positions: dict[str, Position] = {}

    @property
    def positions(self) -> dict[str, Position]:
        return dict(self._positions)

    def open_position(self, candidate: Candidate, day: date) -> Position:
        """Create a position if one is not already open for the ticker."""
        if candidate.ticker in self._positions:
            return self._positions[candidate.ticker]

        target_price = candidate.current_price * (1 + self.trade_config.target_gain_pct / 100.0)
        stop_price = candidate.current_price * (1 - self.trade_config.stop_loss_pct / 100.0)
        position = Position(
            ticker=candidate.ticker,
            entry_price=candidate.current_price,
            entry_day=day,
            target_price=target_price,
            stop_price=stop_price,
            max_holding_days=self.trade_config.max_holding_days,
        )
        self._positions[candidate.ticker] = position
        return position

    def evaluate_exit(self, ticker: str, current_price: float, day: date) -> tuple[bool, str]:
        """Return (should_exit, reason) for the specified ticker."""
        position = self._positions.get(ticker)
        if position is None:
            return False, "no_open_position"

        if current_price >= position.target_price:
            self._positions.pop(ticker, None)
            return True, "target_hit"

        if current_price <= position.stop_price:
            self._positions.pop(ticker, None)
            return True, "stop_hit"

        holding_days = (day - position.entry_day).days
        if holding_days >= position.max_holding_days:
            self._positions.pop(ticker, None)
            return True, "max_holding_period"

        return False, "hold"
