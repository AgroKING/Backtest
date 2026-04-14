"""
Configuration for the backtesting engine.

Centralizes all parameters to make the system easily configurable.
"""

from dataclasses import dataclass


@dataclass
class BacktestConfig:
    """
    Configuration parameters for backtesting.

    Attributes:
        initial_capital: Starting cash amount
        position_size: Number of shares per trade (fixed)
        slippage_pct: Slippage as percentage of price (e.g., 0.0005 = 0.05%)
        commission: Fixed commission per trade ($)
        data_path: Path to CSV data file
        symbol: Trading symbol to backtest
        warmup_bars: Minimum bars needed before strategy can trade
    """

    initial_capital: float = 100000.0
    position_size: int = 100
    slippage_pct: float = 0.0005  # 0.05%
    commission: float = 1.0  # $1 per trade
    data_path: str = "data/sample.csv"
    symbol: str = "AAPL"
    warmup_bars: int = 50  # Default warmup period

    def validate(self) -> None:
        """Validate configuration parameters."""
        if self.initial_capital <= 0:
            raise ValueError("Initial capital must be positive")
        if self.position_size <= 0:
            raise ValueError("Position size must be positive")
        if self.slippage_pct < 0:
            raise ValueError("Slippage percentage cannot be negative")
        if self.commission < 0:
            raise ValueError("Commission cannot be negative")
        if self.warmup_bars < 0:
            raise ValueError("Warmup bars cannot be negative")
