from abc import ABC, abstractmethod
from typing import Optional, List
from collections import deque
from events import SignalEvent, SignalType
from events import MarketEvent


def mean(data: List[float]) -> float:
    """Calculate arithmetic mean."""
    if not data:
        return 0.0
    return sum(data) / len(data)


class Strategy(ABC):
    """Abstract base class for all trading strategies."""

    def __init__(self, symbol: str):
        self.symbol = symbol
        self.history: List[MarketEvent] = []

    @abstractmethod
    def generate_signals(self, event: MarketEvent) -> Optional[SignalEvent]:
        pass

    def update_history(self, event: MarketEvent) -> None:
        self.history.append(event)

    def get_closes(self, lookback: int = None) -> List[float]:
        if lookback is None:
            return [bar.close for bar in self.history]
        return [bar.close for bar in self.history[-lookback:]]

    def get_high_low(self, lookback: int = None):
        if lookback is None:
            highs = [bar.high for bar in self.history]
            lows = [bar.low for bar in self.history]
        else:
            highs = [bar.high for bar in self.history[-lookback:]]
            lows = [bar.low for bar in self.history[-lookback:]]
        return highs, lows


class MovingAverageCrossover(Strategy):
    """Moving Average Crossover strategy."""

    def __init__(self, symbol: str, short_window: int = 20, long_window: int = 50):
        super().__init__(symbol)
        self.short_window = short_window
        self.long_window = long_window

        if short_window >= long_window:
            raise ValueError("Short window must be less than long window")
        if short_window < 1:
            raise ValueError("Windows must be positive integers")

    def generate_signals(self, event: MarketEvent) -> Optional[SignalEvent]:
        self.update_history(event)

        if len(self.history) < self.long_window:
            return None

        # Calculate moving averages
        short_ma = mean(self.get_closes(self.short_window))
        long_ma = mean(self.get_closes(self.long_window))

        # Previous MAs
        prev_bullish = None
        if len(self.history) >= self.long_window + 1:
            prev_short = mean(
                self.get_closes(self.short_window)[:-1][-self.short_window :]
            )
            prev_long = mean(
                self.get_closes(self.long_window)[:-1][-self.long_window :]
            )
            prev_bullish = prev_short > prev_long

        current_bullish = short_ma > long_ma

        if prev_bullish is not None:
            if current_bullish and not prev_bullish:
                return SignalEvent(
                    symbol=self.symbol,
                    timestamp=event.timestamp,
                    signal_type=SignalType.LONG,
                    strength=min((short_ma - long_ma) / long_ma, 1.0),
                )
            elif not current_bullish and prev_bullish:
                return SignalEvent(
                    symbol=self.symbol,
                    timestamp=event.timestamp,
                    signal_type=SignalType.EXIT,
                    strength=min((long_ma - short_ma) / long_ma, 1.0),
                )

        return None


class RSIStrategy(Strategy):
    """RSI strategy."""

    def __init__(
        self,
        symbol: str,
        rsi_period: int = 14,
        oversold: int = 30,
        overbought: int = 70,
    ):
        super().__init__(symbol)
        self.rsi_period = rsi_period
        self.oversold = oversold
        self.overbought = overbought

        if rsi_period < 1:
            raise ValueError("RSI period must be positive")
        if not 0 <= oversold < overbought <= 100:
            raise ValueError("Invalid oversold/overbought levels")

    def calculate_rsi(self, prices: List[float]) -> float:
        if len(prices) < self.rsi_period + 1:
            return 50.0

        deltas = [prices[i + 1] - prices[i] for i in range(len(prices) - 1)]
        seed = deltas[: self.rsi_period]

        gains = [max(d, 0) for d in seed]
        losses = [-min(d, 0) for d in seed]

        avg_gain = mean(gains) if gains else 0.0
        avg_loss = mean(losses) if losses else 0.0

        if avg_loss == 0:
            return 100.0

        rs = avg_gain / avg_loss

        for i in range(self.rsi_period, len(deltas)):
            delta = deltas[i]
            avg_gain = (
                avg_gain * (self.rsi_period - 1) + max(delta, 0)
            ) / self.rsi_period
            avg_loss = (
                avg_loss * (self.rsi_period - 1) + max(-delta, 0)
            ) / self.rsi_period

            if avg_loss == 0:
                return 100.0
            rs = avg_gain / avg_loss

        return 100 - (100 / (1 + rs))

    def generate_signals(self, event: MarketEvent) -> Optional[SignalEvent]:
        self.update_history(event)

        if len(self.history) < self.rsi_period + 1:
            return None

        closes = self.get_closes()
        current_rsi = self.calculate_rsi(closes)

        if len(self.history) < self.rsi_period + 2:
            prev_rsi = 50.0
        else:
            prev_closes = closes[:-1]
            prev_rsi = self.calculate_rsi(prev_closes)

        if current_rsi < self.oversold and prev_rsi >= self.oversold:
            strength = (self.oversold - current_rsi) / self.oversold
            return SignalEvent(
                symbol=self.symbol,
                timestamp=event.timestamp,
                signal_type=SignalType.LONG,
                strength=min(strength, 1.0),
            )
        elif current_rsi > self.overbought and prev_rsi <= self.overbought:
            strength = (current_rsi - self.overbought) / (100 - self.overbought)
            return SignalEvent(
                symbol=self.symbol,
                timestamp=event.timestamp,
                signal_type=SignalType.EXIT,
                strength=min(strength, 1.0),
            )

        return None
