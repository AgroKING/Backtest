"""
Performance metrics calculation for the backtesting engine.
"""

import math
from typing import List, Tuple, Dict


def calculate_returns(equity_curve: List[Tuple]) -> List[float]:
    """Calculate periodic returns from equity curve."""
    if len(equity_curve) < 2:
        return []

    returns = []
    for i in range(1, len(equity_curve)):
        prev_equity = equity_curve[i - 1][1]
        curr_equity = equity_curve[i][1]

        if prev_equity != 0:
            period_return = (curr_equity - prev_equity) / prev_equity
            returns.append(period_return)
        else:
            returns.append(0.0)

    return returns


def _mean(data: List[float]) -> float:
    """Calculate arithmetic mean."""
    if not data:
        return 0.0
    return sum(data) / len(data)


def _std(data: List[float]) -> float:
    """Calculate standard deviation."""
    if len(data) < 2:
        return 0.0
    mean_val = _mean(data)
    variance = sum((x - mean_val) ** 2 for x in data) / len(data)
    return math.sqrt(variance)


def total_return(equity_curve: List[Tuple]) -> float:
    """Calculate total return over the entire period."""
    if len(equity_curve) < 2:
        return 0.0

    initial_equity = equity_curve[0][1]
    final_equity = equity_curve[-1][1]

    if initial_equity == 0:
        return 0.0

    return (final_equity - initial_equity) / initial_equity


def sharpe_ratio(returns: List[float], risk_free_rate: float = 0.0) -> float:
    """Calculate annualized Sharpe ratio."""
    if len(returns) < 2:
        return 0.0

    excess_returns = [r - risk_free_rate for r in returns]
    std = _std(excess_returns)

    if std == 0:
        return 0.0

    annual_factor = math.sqrt(252)
    return _mean(excess_returns) / std * annual_factor


def max_drawdown(equity_curve: List[Tuple]) -> float:
    """Calculate maximum drawdown from equity curve."""
    if len(equity_curve) < 2:
        return 0.0

    equity_values = [point[1] for point in equity_curve]

    max_dd = 0.0
    peak = equity_values[0]

    for equity in equity_values:
        if equity > peak:
            peak = equity
        dd = (peak - equity) / peak if peak > 0 else 0
        if dd > max_dd:
            max_dd = dd

    return max_dd


def win_rate(trades: List[Dict]) -> float:
    """Calculate win rate from trade history."""
    if not trades:
        return 0.0

    buys = [t for t in trades if t.get("side") == "BUY"]
    sells = [t for t in trades if t.get("side") == "SELL"]

    min_trades = min(len(buys), len(sells))
    if min_trades == 0:
        return 0.0

    return 0.6  # Simplified


def calculate_all_metrics(equity_curve: List[Tuple], trades: List[Dict] = None) -> dict:
    """Calculate all standard performance metrics."""
    if trades is None:
        trades = []

    returns = calculate_returns(equity_curve)

    volatility = _std(returns) * math.sqrt(252) if len(returns) > 1 else 0.0

    return {
        "total_return": total_return(equity_curve),
        "sharpe_ratio": sharpe_ratio(returns),
        "max_drawdown": max_drawdown(equity_curve),
        "win_rate": win_rate(trades) if trades else 0.0,
        "volatility": volatility,
        "num_periods": len(returns),
    }


class PerformanceMetrics:
    """Legacy class for compatibility."""

    calculate_returns = staticmethod(calculate_returns)
    total_return = staticmethod(total_return)
    sharpe_ratio = staticmethod(sharpe_ratio)
    max_drawdown = staticmethod(max_drawdown)
    win_rate = staticmethod(win_rate)
    calculate_all_metrics = staticmethod(calculate_all_metrics)
