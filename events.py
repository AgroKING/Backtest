"""
Event system for the backtesting engine.

Defines four event types:
- MarketEvent: New market data (OHLCV bar)
- SignalEvent: Trading signal from strategy
- OrderEvent: Order to be executed
- FillEvent: Result of order execution
"""

from enum import Enum
from datetime import datetime



class EventType(Enum):
    """Types of events in the system."""

    MARKET = "MARKET"
    SIGNAL = "SIGNAL"
    ORDER = "ORDER"
    FILL = "FILL"


class SignalType(Enum):
    """Types of trading signals."""

    LONG = "LONG"
    SHORT = "SHORT"
    EXIT = "EXIT"
    FLAT = "FLAT"


class OrderType(Enum):
    """Types of orders."""

    MARKET = "MARKET"
    LIMIT = "LIMIT"


class Event:
    """Base event class."""

    def __init__(self, event_type: EventType):
        self.type = event_type
        self.timestamp = datetime.now()

    def __str__(self) -> str:
        return f"{self.__class__.__name__}({self.type.value})"


class MarketEvent(Event):
    """
    Handles market data updates (OHLCV bars).

    Attributes:
        symbol: Trading symbol (e.g., 'AAPL')
        timestamp: Bar timestamp
        open: Opening price
        high: Highest price
        low: Lowest price
        close: Closing price
        volume: Trading volume
    """

    def __init__(
        self,
        symbol: str,
        timestamp: datetime,
        open_price: float,
        high: float,
        low: float,
        close: float,
        volume: int,
    ):
        super().__init__(EventType.MARKET)
        self.symbol = symbol
        self.timestamp = timestamp
        self.open = open_price
        self.high = high
        self.low = low
        self.close = close
        self.volume = volume

    def __str__(self) -> str:
        return (
            f"MarketEvent({self.symbol} @ {self.timestamp}: "
            f"O={self.open:.2f}, H={self.high:.2f}, "
            f"L={self.low:.2f}, C={self.close:.2f}, V={self.volume})"
        )


class SignalEvent(Event):
    """
    Handles trading signals from strategies.

    Attributes:
        symbol: Trading symbol
        timestamp: Signal timestamp
        signal_type: LONG, SHORT, EXIT, or FLAT
        strength: Signal strength (0.0 to 1.0, optional)
    """

    def __init__(
        self,
        symbol: str,
        timestamp: datetime,
        signal_type: SignalType,
        strength: float = 1.0,
    ):
        super().__init__(EventType.SIGNAL)
        self.symbol = symbol
        self.timestamp = timestamp
        self.signal_type = signal_type
        self.strength = strength

    def __str__(self) -> str:
        return (
            f"SignalEvent({self.symbol} @ {self.timestamp}: "
            f"{self.signal_type.value} strength={self.strength})"
        )


class OrderEvent(Event):
    """
    Handles order requests to be sent to execution system.

    Attributes:
        symbol: Trading symbol
        timestamp: Order timestamp
        order_type: MARKET or LIMIT
        quantity: Number of shares (positive for BUY, negative for SELL)
        price: Limit price (for LIMIT orders), ignored for MARKET
    """

    def __init__(
        self,
        symbol: str,
        timestamp: datetime,
        order_type: OrderType,
        quantity: int,
        price: float = None,
    ):
        super().__init__(EventType.ORDER)
        self.symbol = symbol
        self.timestamp = timestamp
        self.order_type = order_type
        self.quantity = quantity  # Positive = BUY, Negative = SELL
        self.price = price  # Limit price, None for market orders

    def __str__(self) -> str:
        direction = "BUY" if self.quantity > 0 else "SELL"
        price_str = f" @ {self.price}" if self.price else " (MARKET)"
        return (
            f"OrderEvent({self.symbol} @ {self.timestamp}: "
            f"{direction} {abs(self.quantity)} shares{price_str})"
        )


class FillEvent(Event):
    """
    Handles filled order results from execution system.

    Attributes:
        symbol: Trading symbol
        timestamp: Fill timestamp
        quantity: Number of shares filled
        price: Fill price
        commission: Transaction cost
        slippage: Price difference due to slippage
    """

    def __init__(
        self,
        symbol: str,
        timestamp: datetime,
        quantity: int,
        price: float,
        commission: float = 0.0,
        slippage: float = 0.0,
    ):
        super().__init__(EventType.FILL)
        self.symbol = symbol
        self.timestamp = timestamp
        self.quantity = quantity  # Positive = BUY, Negative = SELL
        self.price = price
        self.commission = commission
        self.slippage = slippage

    def __str__(self) -> str:
        direction = "BUY" if self.quantity > 0 else "SELL"
        return (
            f"FillEvent({self.symbol} @ {self.timestamp}: "
            f"{direction} {abs(self.quantity)} @ ${self.price:.2f} "
            f"[Comm: ${self.commission:.2f}, Slippage: {self.slippage:.4f}]"
        )
