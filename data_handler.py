"""
Data handler for loading and streaming historical market data.

Supports CSV files with OHLCV data and provides a streaming interface
to yield MarketEvent objects one at a time for memory efficiency.
"""

import csv
from datetime import datetime
from typing import Generator, Optional
import os
from events import MarketEvent


class CSVDataHandler:
    """
    Streams historical market data from CSV files.

    Expected CSV format:
    Date,Open,High,Low,Close,Volume
    2023-01-01,150.00,155.00,149.00,153.00,1000000

    Features:
    - Memory efficient streaming (generator-based)
    - Handles missing data with forward-fill option
    - Validates data integrity
    - Supports date parsing
    """

    def __init__(self, csv_path: str, symbol: str, fill_missing: str = "forward"):
        """
        Initialize the data handler.

        Args:
            csv_path: Path to CSV file with OHLCV data
            symbol: Trading symbol for the data
            fill_missing: How to handle missing values ('forward', 'backward', 'skip')
        """
        self.csv_path = csv_path
        self.symbol = symbol
        self.fill_missing = fill_missing

        # Validate file exists
        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"Data file not found: {csv_path}")

        # Cache for forward/backward fill
        self._last_valid_bar: Optional[dict] = None
        self._peek_buffer: list = []  # For backward fill lookahead

    def _parse_date(self, date_str: str) -> datetime:
        """
        Parse date string to datetime object.
        Supports YYYY-MM-DD format.
        """
        try:
            return datetime.strptime(date_str.strip(), "%Y-%m-%d")
        except ValueError:
            # Try with time component
            try:
                return datetime.strptime(date_str.strip(), "%Y-%m-%d %H:%M:%S")
            except ValueError:
                raise ValueError(f"Unable to parse date: {date_str}")

    def _validate_bar(self, bar: dict) -> bool:
        """
        Validate that OHLCV data makes sense.

        Returns:
            True if valid, False otherwise
        """
        try:
            # All prices must be positive
            if (
                bar["open"] <= 0
                or bar["high"] <= 0
                or bar["low"] <= 0
                or bar["close"] <= 0
            ):
                return False

            # High must be >= low
            if bar["high"] < bar["low"]:
                return False

            # Open and close must be between high and low
            if not (bar["low"] <= bar["open"] <= bar["high"]):
                return False
            if not (bar["low"] <= bar["close"] <= bar["high"]):
                return False

            # Volume must be non-negative
            if bar["volume"] < 0:
                return False

            return True
        except (KeyError, TypeError):
            return False

    def _handle_missing_data(self, bar: dict) -> Optional[dict]:
        """
        Handle missing data based on fill_missing strategy.

        Returns:
            Filled bar data or None if should be skipped
        """
        # Check if any essential field is missing or invalid
        required_fields = ["open", "high", "low", "close", "volume"]
        if any(field not in bar or bar[field] is None for field in required_fields):
            if self.fill_missing == "skip":
                return None
            elif self.fill_missing == "forward" and self._last_valid_bar:
                # Use last valid bar's data
                filled_bar = self._last_valid_bar.copy()
                filled_bar.update(bar)  # Keep timestamp from current bar
                return filled_bar
            elif self.fill_missing == "backward":
                # Will be handled in lookahead (more complex)
                # For now, treat as skip
                return None

        return bar

    def stream(self) -> Generator:
        """
        Stream market data as MarketEvent objects.

        Yields:
            MarketEvent: One bar at a time in chronological order

        Note:
            This is a generator that reads the CSV file line by line
            for memory efficiency with large datasets.
        """
        with open(self.csv_path, "r", newline="") as csvfile:
            reader = csv.DictReader(csvfile)

            # Reset cache
            self._last_valid_bar = None

            for row_num, row in enumerate(reader, start=2):  # Start at 2 for header
                try:
                    # Parse the row
                    bar = {
                        "timestamp": self._parse_date(row["Date"]),
                        "open": float(row["Open"]),
                        "high": float(row["High"]),
                        "low": float(row["Low"]),
                        "close": float(row["Close"]),
                        "volume": int(row["Volume"]),
                    }

                    # Validate the bar
                    if not self._validate_bar(bar):
                        # Handle invalid/missing data
                        handled_bar = self._handle_missing_data(bar)
                        if handled_bar is None:
                            continue  # Skip this bar
                        bar = handled_bar

                    # Update cache for forward fill
                    self._last_valid_bar = bar.copy()

                    # Create and yield MarketEvent
                    event = MarketEvent(
                        symbol=self.symbol,
                        timestamp=bar["timestamp"],
                        open_price=bar["open"],
                        high=bar["high"],
                        low=bar["low"],
                        close=bar["close"],
                        volume=bar["volume"],
                    )

                    yield event

                except (ValueError, KeyError) as e:
                    # Log and skip malformed rows
                    print(f"Warning: Skipping malformed row {row_num}: {e}")
                    continue


# Utility function for creating sample data
def generate_sample_data(
    filename: str, num_bars: int = 1000, start_price: float = 100.0
) -> None:
    """
    Generate sample OHLCV data for testing.

    Args:
        filename: Output CSV file path
        num_bars: Number of bars to generate
        start_price: Starting price
    """
    import random
    from datetime import datetime, timedelta

    # Ensure directory exists
    os.makedirs(
        os.path.dirname(filename) if os.path.dirname(filename) else ".", exist_ok=True
    )

    with open(filename, "w", newline="") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["Date", "Open", "High", "Low", "Close", "Volume"])

        current_price = start_price
        start_date = datetime(2023, 1, 1)

        for i in range(num_bars):
            # Generate realistic OHLCV
            daily_return = random.gauss(0.0005, 0.02)  # 0.05% mean, 2% std
            open_price = current_price
            close_price = open_price * (1 + daily_return)

            # Intra-day volatility
            intra_day_vol = abs(random.gauss(0, 0.015))
            high_price = max(open_price, close_price) * (1 + intra_day_vol)
            low_price = min(open_price, close_price) * (1 - intra_day_vol)

            # Volume correlated with volatility
            base_volume = 1000000
            volume_multiplier = 1 + abs(daily_return) * 50
            volume = int(base_volume * volume_multiplier * random.uniform(0.5, 1.5))

            # Write bar
            date_str = (start_date + timedelta(days=i)).strftime("%Y-%m-%d")
            writer.writerow(
                [
                    date_str,
                    f"{open_price:.2f}",
                    f"{high_price:.2f}",
                    f"{low_price:.2f}",
                    f"{close_price:.2f}",
                    volume,
                ]
            )

            current_price = close_price
