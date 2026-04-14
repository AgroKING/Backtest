"""
Portfolio management for the backtesting engine.

Tracks cash balance, positions, and calculates portfolio value.
Handles position sizing and risk management.
"""

from typing import Dict, List, Tuple
from datetime import datetime
from collections import defaultdict
from events import FillEvent, SignalEvent
from config import BacktestConfig


class Portfolio:
    """
    Portfolio tracking system.
    
    Attributes:
        cash: Current cash balance
        positions: Dictionary mapping symbol to number of shares
        equity_history: Time series of portfolio value
        trades: List of all executed trades
    """
    
    def __init__(self, config: BacktestConfig):
        """
        Initialize portfolio.
        
        Args:
            config: Backtest configuration
        """
        self.config = config
        self.cash = config.initial_capital
        self.positions: Dict[str, int] = defaultdict(int)  # symbol -> shares
        self.equity_history: List[Tuple] = []  # (timestamp, total_value)
        self.trades: List[Dict] = []  # Trade history
        
        # Record initial equity
        self.equity_history.append((None, self.cash))
    
    def update(self, event: FillEvent) -> None:
        """
        Update portfolio state based on fill event.
        
        Args:
            event: Fill event from execution handler
        """
        symbol = event.symbol
        quantity = event.quantity
        price = event.price
        commission = event.commission
        
        # Calculate trade value
        trade_value = abs(quantity) * price
        total_cost = trade_value + commission
        
        # Update cash and positions
        if quantity > 0:  # Buy
            self.cash -= total_cost
            self.positions[symbol] += quantity
        else:  # Sell
            self.cash += (trade_value - commission)  # Subtract commission from proceeds
            self.positions[symbol] += quantity  # quantity is negative
        
        # Record trade
        trade_record = {
            'timestamp': event.timestamp,
            'symbol': symbol,
            'quantity': quantity,
            'price': price,
            'commission': commission,
            'side': 'BUY' if quantity > 0 else 'SELL',
            'value': trade_value
        }
        self.trades.append(trade_record)
    
    def update_equity(self, timestamp: datetime, current_prices: Dict[str, float]) -> None:
        """
        Update equity history with current market prices.
        
        Args:
            timestamp: Current timestamp
            current_prices: Dictionary of symbol -> current price
        """
        # Calculate total position value
        positions_value = sum(
            shares * current_prices.get(symbol, 0.0)
            for symbol, shares in self.positions.items()
        )
        
        total_equity = self.cash + positions_value
        self.equity_history.append((timestamp, total_equity))
    
    def can_buy(self, symbol: str, quantity: int, price: float) -> bool:
        """
        Check if we have sufficient cash to buy.
        
        Args:
            symbol: Trading symbol
            quantity: Number of shares to buy
            price: Price per share
            
        Returns:
            True if affordable, False otherwise
        """
        cost = quantity * price + self.config.commission
        return self.cash >= cost
    
    def can_sell(self, symbol: str, quantity: int) -> bool:
        """
        Check if we have sufficient position to sell.
        
        Args:
            symbol: Trading symbol
            quantity: Number of shares to sell (positive number)
            
        Returns:
            True if position sufficient, False otherwise
        """
        return self.positions.get(symbol, 0) >= quantity
    
    def get_position(self, symbol: str) -> int:
        """
        Get current position for a symbol.
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Number of shares (negative for short)
        """
        return self.positions.get(symbol, 0)
    
    def get_equity(self, current_prices: Dict[str, float]) -> float:
        """
        Calculate current portfolio equity.
        
        Args:
            current_prices: Dictionary of symbol -> current price
            
        Returns:
            Total portfolio value (cash + positions)
        """
        positions_value = sum(
            shares * current_prices.get(symbol, 0.0)
            for symbol, shares in self.positions.items()
        )
        return self.cash + positions_value
    
    def get_equity_curve(self) -> List[Tuple]:
        """
        Get equity history for plotting.
        
        Returns:
            List of (timestamp, equity_value) tuples
        """
        return self.equity_history.copy()
    
    def get_trades(self) -> List[Dict]:
        """
        Get list of all trades.
        
        Returns:
            List of trade dictionaries
        """
        return self.trades.copy()
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get portfolio statistics.
        
        Returns:
            Dictionary of portfolio stats
        """
        return {
            'cash': self.cash,
            'positions': dict(self.positions),
            'num_trades': len(self.trades),
            'buy_trades': len([t for t in self.trades if t['side'] == 'BUY']),
            'sell_trades': len([t for t in self.trades if t['side'] == 'SELL'])
        }