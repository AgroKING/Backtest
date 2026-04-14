"""
Main entry point for the backtesting engine.
"""

import os
import sys

PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))
if PACKAGE_DIR not in sys.path:
    sys.path.insert(0, PACKAGE_DIR)

from config import BacktestConfig
from engine import BacktestRunner, run_backtest
from data_handler import generate_sample_data


def plot_ascii(equity_curve, title="Equity Curve"):
    """Plot equity curve as ASCII art."""
    print(f"\n{title}:")
    print("-" * 50)
    equity_values = [e for _, e in equity_curve]
    if not equity_values:
        print("No data")
        return
    max_val = max(equity_values)
    step = max(1, len(equity_values) // 50)
    for i in range(0, len(equity_values), step):
        bar = equity_values[i]
        normalized = int((bar / max_val) * 40) if max_val > 0 else 0
        print(f"{i:4d} |" + "█" * normalized + f" ${bar:,.0f}")
    print("-" * 50)


def main():
    """Run backtest demonstration."""

    data_dir = os.path.join(PACKAGE_DIR, "data")
    os.makedirs(data_dir, exist_ok=True)
    data_path = os.path.join(data_dir, "sample.csv")

    print("Generating sample data...")
    generate_sample_data(data_path, num_bars=1000, start_price=100.0)
    print(f"Sample data saved to: {data_path}")

    config = BacktestConfig(
        initial_capital=100000.0,
        position_size=100,
        slippage_pct=0.0005,
        commission=1.0,
        data_path=data_path,
        symbol="AAPL",
        warmup_bars=50,
    )
    config.validate()

    try:
        print("\n" + "=" * 60)
        print("Running: Moving Average Crossover Strategy")
        print("=" * 60)

        results = run_backtest(
            config, strategy_name="ma_crossover", short_window=20, long_window=50
        )

        try:
            import matplotlib.pyplot as plt

            equity_curve = results["equity_curve"]
            timestamps = [t for t, _ in equity_curve]
            equity_values = [e for _, e in equity_curve]

            plt.figure(figsize=(12, 6))
            plt.plot(timestamps, equity_values, label="Portfolio Value", linewidth=1.5)
            plt.axhline(
                y=config.initial_capital,
                color="r",
                linestyle="--",
                label="Initial Capital",
            )
            plt.xlabel("Date")
            plt.ylabel("Portfolio Value ($)")
            plt.title("Equity Curve - MA Crossover")
            plt.legend()
            plt.grid(True, alpha=0.3)
            plt.xticks(rotation=45)
            plt.tight_layout()
            plt.savefig(os.path.join(data_dir, "equity_curve_ma.png"), dpi=100)
            print(f"\nEquity curve saved to: {data_dir}/equity_curve_ma.png")
            plt.close()
        except ImportError:
            plot_ascii(results["equity_curve"], "Equity Curve - MA Crossover")

    except Exception as e:
        print(f"Error: {e}")
        import traceback

        traceback.print_exc()

    try:
        print("\n" + "=" * 60)
        print("Running: RSI Strategy")
        print("=" * 60)

        results_rsi = run_backtest(
            config, strategy_name="rsi", rsi_period=14, oversold=30, overbought=70
        )

        try:
            import matplotlib.pyplot as plt

            equity_curve = results_rsi["equity_curve"]
            timestamps = [t for t, _ in equity_curve]
            equity_values = [e for _, e in equity_curve]

            plt.figure(figsize=(12, 6))
            plt.plot(timestamps, equity_values, label="Portfolio Value", linewidth=1.5)
            plt.axhline(
                y=config.initial_capital,
                color="r",
                linestyle="--",
                label="Initial Capital",
            )
            plt.xlabel("Date")
            plt.ylabel("Portfolio Value ($)")
            plt.title("Equity Curve - RSI Strategy")
            plt.legend()
            plt.grid(True, alpha=0.3)
            plt.xticks(rotation=45)
            plt.tight_layout()
            plt.savefig(os.path.join(data_dir, "equity_curve_rsi.png"), dpi=100)
            print(f"\nEquity curve saved to: {data_dir}/equity_curve_rsi.png")
            plt.close()
        except ImportError:
            plot_ascii(results_rsi["equity_curve"], "Equity Curve - RSI")

    except Exception as e:
        print(f"Error: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    main()
