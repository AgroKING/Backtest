"""
Backtest engine - orchestrates the event-driven backtesting system.

The engine coordinates all components:
- DataHandler (streams market events)
- Strategy (generates signals)
- Portfolio (manages positions and cash)
- ExecutionHandler (simulates fills)
- Metrics (calculates performance)

It runs the main event loop, processing market events
and passing them through the system.
"""

from typing import Optional, List, Dict
from datetime import datetime

from events import (
    MarketEvent,
    SignalEvent,
    OrderEvent,
    FillEvent,
    EventType,
    SignalType,
    OrderType,
)
from data_handler import CSVDataHandler
from strategy import Strategy, MovingAverageCrossover, RSIStrategy
from portfolio import Portfolio
from execution import ExecutionHandler
from metrics import PerformanceMetrics
from config import BacktestConfig


class BacktestEngine:
    """
    Main backtesting engine that orchestrates all components.

    Runs the event-driven backtest loop:
    1. Stream market events from DataHandler
    2. Feed to Strategy → SignalEvents
    3. Convert signals to OrderEvents
    4. Execute orders → FillEvents
    5. Update Portfolio with fills
    6. Record equity
    7. Calculate metrics
    """

    def __init__(self, config: BacktestConfig, strategy: Strategy):
        """
        Initialize backtest engine.

        Args:
            config: Backtest configuration
            strategy: Strategy to use for signal generation
        """
        self.config = config
        self.strategy = strategy

        # Initialize components
        self.data_handler = CSVDataHandler(
            config.data_path, config.symbol, fill_missing="forward"
        )
        self.portfolio = Portfolio(config)
        self.execution = ExecutionHandler(config)

        # Tracking
        self.events: List = []
        self.bars_processed: int = 0
        self.signals_generated: int = 0
        self.orders_executed: int = 0

    def _create_order_from_signal(
        self, signal: SignalEvent, current_price: float = None
    ) -> Optional[OrderEvent]:
        """
        Convert signal event to order event.

        Args:
            signal: Signal event from strategy
            current_price: Current market price for cash validation

        Returns:
            Order event ready for execution
        """
        # Determine order direction and quantity
        if signal.signal_type == SignalType.LONG:
            # Buy signal - use fixed position size
            quantity = self.config.position_size

            # Check if we have existing position (don't add if already long)
            current_position = self.portfolio.get_position(self.config.symbol)
            if current_position > 0:
                return None  # Already have a position

            # Check if we can afford it (use current price if available)
            if current_price:
                if not self.portfolio.can_buy(
                    self.config.symbol, quantity, current_price
                ):
                    return None  # Insufficient funds
            return OrderEvent(
                symbol=self.config.symbol,
                timestamp=signal.timestamp,
                order_type=OrderType.MARKET,
                quantity=quantity,
            )
        elif signal.signal_type == SignalType.EXIT:
            # Exit signal - close position
            current_position = self.portfolio.get_position(self.config.symbol)
            if current_position == 0:
                return None  # Already flat

            # Sell what we have
            quantity = -current_position  # Negative for sell
        else:
            return None

        return OrderEvent(
            symbol=self.config.symbol,
            timestamp=signal.timestamp,
            order_type=OrderType.MARKET,
            quantity=quantity,
        )

    def run(self) -> Dict[str, Any]:
        """
        Run the backtest.

        Returns:
            Dictionary with results and metrics
        """
        print("=" * 60)
        print("Starting Backtest")
        print("=" * 60)
        print(f"Initial Capital: ${self.config.initial_capital:,.2f}")
        print(f"Position Size: {self.config.position_size} shares")
        print(f"Slippage: {self.config.slippage_pct * 100:.2f}%")
        print(f"Commission: ${self.config.commission:.2f}/trade")
        print("-" * 60)

        # Main event loop
        market_events = self.data_handler.stream()
        current_price = 0.0

        for event in market_events:
            self.bars_processed += 1
            current_price = event.close

            # Step 1: Generate signals from market event
            signal = self.strategy.generate_signals(event)

            if signal is not None:
                self.signals_generated += 1

                # Step 2: Convert signal to order
                order = self._create_order_from_signal(signal, current_price)

                if order is not None:
                    # Step 3: Execute order
                    fill = self.execution.execute_order(order, event)

                    # Step 4: Update portfolio
                    self.portfolio.update(fill)
                    self.orders_executed += 1

            # Step 5: Record equity at end of each bar
            self.portfolio.update_equity(
                event.timestamp, {self.config.symbol: current_price}
            )

            # Progress indicator
            if self.bars_processed % 200 == 0:
                equity = self.portfolio.get_equity({self.config.symbol: current_price})
                print(f"Bar {self.bars_processed}: Equity = ${equity:,.2f}")

        # Calculate final metrics
        equity_curve = self.portfolio.get_equity_curve()
        trades = self.portfolio.get_trades()
        metrics = PerformanceMetrics.calculate_all_metrics(equity_curve, trades)

        # Print summary
        self._print_summary(metrics, trades)

        return {
            "metrics": metrics,
            "equity_curve": equity_curve,
            "trades": trades,
            "bars_processed": self.bars_processed,
            "signals_generated": self.signals_generated,
            "orders_executed": self.orders_executed,
        }

    def _print_summary(self, metrics: Dict, trades: List[Dict]) -> None:
        """Print backtest summary."""
        print("\n" + "=" * 60)
        print("BACKTEST RESULTS")
        print("=" * 60)

        total_return_pct = metrics["total_return"] * 100
        print(f"\n📊 PERFORMANCE METRICS")
        print(f"   Total Return:      {total_return_pct:>10.2f}%")
        print(f"   Sharpe Ratio:     {metrics['sharpe_ratio']:>10.2f}")
        print(f"   Max Drawdown:     {metrics['max_drawdown'] * 100:>10.2f}%")
        print(f"   Win Rate:         {metrics['win_rate'] * 100:>10.2f}%")
        print(f"   Volatility:       {metrics['volatility'] * 100:>10.2f}%")

        print(f"\n📈 TRADING STATS")
        print(f"   Bars Processed:   {self.bars_processed:>10}")
        print(f"   Signals Gen:     {self.signals_generated:>10}")
        print(f"   Orders Exec:     {self.orders_executed:>10}")
        print(f"   Total Trades:    {len(trades):>10}")

        if trades:
            buys = len([t for t in trades if t["side"] == "BUY"])
            sells = len([t for t in trades if t["side"] == "SELL"])
            print(f"   Buy Trades:      {buys:>10}")
            print(f"   Sell Trades:     {sells:>10}")

        portfolio_stats = self.portfolio.get_stats()
        print(f"\n💰 PORTFOLIO")
        print(f"   Final Cash:      ${portfolio_stats['cash']:>10,.2f}")

        for symbol, shares in portfolio_stats["positions"].items():
            if shares != 0:
                print(f"   {symbol} Position:     {shares:>10} shares")

        print("=" * 60)


class BacktestRunner:
    """
    Factory for creating and running backtests.

    Provides convenient methods to create engines with different strategies.
    """

    STRATEGIES = {"ma_crossover": MovingAverageCrossover, "rsi": RSIStrategy}

    @classmethod
    def create_engine(
        cls,
        config: BacktestConfig,
        strategy_name: str = "ma_crossover",
        **strategy_params,
    ) -> BacktestEngine:
        """
        Create a backtest engine with specified strategy.

        Args:
            config: Backtest configuration
            strategy_name: Name of strategy ('ma_crossover' or 'rsi')
            **strategy_params: Parameters for the strategy

        Returns:
            Configured BacktestEngine
        """
        strategy_class = cls.STRATEGIES.get(strategy_name)
        if strategy_class is None:
            raise ValueError(f"Unknown strategy: {strategy_name}")

        strategy = strategy_class(symbol=config.symbol, **strategy_params)

        return BacktestEngine(config, strategy)


def run_backtest(
    config: BacktestConfig, strategy_name: str = "ma_crossover", **strategy_params
) -> Dict[str, Any]:
    """
    Convenience function to run a backtest.

    Args:
        config: Backtest configuration
        strategy_name: Strategy to use
        **strategy_params: Strategy-specific parameters

    Returns:
        Dictionary with results
    """
    engine = BacktestRunner.create_engine(config, strategy_name, **strategy_params)
    return engine.run()
