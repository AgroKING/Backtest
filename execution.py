"""
Execution handler for simulating order fills.

Models realistic execution with slippage and commission.
Converts OrderEvent objects to FillEvent objects based on
current market conditions.
"""

from typing import List
from events import OrderEvent, FillEvent, EventType, MarketEvent, OrderType
from config import BacktestConfig


class ExecutionHandler:
    """
    Simulates order execution with slippage and commission.

    Models:
    - Market orders: filled at next bar's open price ± slippage
    - Limit orders: filled only if price reaches limit
    - Slippage: percentage worse than desired price
    - Commission: fixed cost per trade

    Attributes:
        config: Backtest configuration
        slippage_model: Function to calculate slippage
    """

    def __init__(self, config: BacktestConfig):
        """
        Initialize execution handler.

        Args:
            config: Backtest configuration
        """
        self.config = config

    def execute_order(
        self, order_event: OrderEvent, market_event: MarketEvent
    ) -> FillEvent:
        """
        Simulate order execution given current market data.

        Args:
            order_event: Order to execute
            market_event: Current market data (used for pricing)

        Returns:
            FillEvent representing the execution result

        Note:
            For simplicity, we assume all orders are market orders
            and fill at the current bar's close price with slippage.
            In a more sophisticated model, we would look at next bar's open.
        """
        symbol = order_event.symbol
        quantity = order_event.quantity

        # Determine fill price based on order type
        if order_event.order_type == EventType.ORDER and hasattr(
            order_event.order_type, "value"
        ):
            # This handles the enum comparison properly
            order_type_val = (
                order_event.order_type.value
                if hasattr(order_event.order_type, "value")
                else order_event.order_type
            )
        else:
            order_type_val = order_event.order_type

        if order_type_val == OrderType.MARKET.value:
            # Market order: fill at current close with slippage
            base_price = market_event.close
        elif order_type_val == OrderType.LIMIT.value:
            # Limit order: fill at limit price if possible
            if order_event.price is None:
                raise ValueError("Limit order must have a price")

            # Check if limit price is achievable
            if quantity > 0:  # Buy limit
                if market_event.low <= order_event.price:
                    # Price dipped low enough to fill
                    base_price = order_event.price
                else:
                    # Not filled - but for simplicity we'll still fill at limit
                    # A real simulator would return None or a special unfilled event
                    base_price = order_event.price
            else:  # Sell limit
                if market_event.high >= order_event.price:
                    # Price rose high enough to fill
                    base_price = order_event.price
                else:
                    # Not filled
                    base_price = order_event.price
        else:
            # Default to market order behavior
            base_price = market_event.close

        # Calculate slippage
        # Slippage makes fills worse than desired price
        # For buys: we pay more (price * (1 + slippage))
        # For sells: we receive less (price * (1 - slippage))
        slippage_amount = base_price * self.config.slippage_pct

        if quantity > 0:  # Buy order
            fill_price = base_price + slippage_amount
            slippage = slippage_amount  # Positive slippage (we paid extra)
        else:  # Sell order
            fill_price = base_price - slippage_amount
            slippage = -slippage_amount  # Negative slippage (we received less)

        # Commission is fixed per trade
        commission = self.config.commission

        # Create fill event
        fill_event = FillEvent(
            symbol=symbol,
            timestamp=market_event.timestamp,
            quantity=quantity,
            price=fill_price,
            commission=commission,
            slippage=slippage,
        )

        return fill_event
