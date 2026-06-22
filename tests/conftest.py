import os
import sys
from datetime import datetime

import pandas as pd
import pytest


# Ensure local package imports resolve without requiring an editable install.
ROOT = os.path.dirname(os.path.dirname(__file__))
SRC = os.path.join(ROOT, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

from boatwright.Strategy import Strategy  # noqa: E402
from boatwright.Brokers.BacktestBroker import BacktestBroker  # noqa: E402


class DummyStrategy(Strategy):
    """Minimal concrete Strategy used by unit tests."""

    def calc_prerequisite_data_length(self):
        return 2

    def calculate_signals(self, data: pd.DataFrame):
        data = data.copy()
        data["signal"] = (data["close"] > data["open"]).astype(int)
        return data

    def step(self, row):
        return None


@pytest.fixture
def sample_ohlcv_data():
    rows = []
    base = datetime(2025, 1, 1)
    for i in range(8):
        close = 100.0 + i
        rows.append(
            {
                "datetime": base + pd.Timedelta(days=i),
                "open": close - 1,
                "high": close + 1,
                "low": close - 2,
                "close": close,
                "volume": 1000 + i,
            }
        )
    return pd.DataFrame(rows)


@pytest.fixture
def strategy():
    return DummyStrategy(symbol="BTC")


@pytest.fixture
def broker():
    # Set fees/slippage to zero for deterministic tests unless explicitly needed.
    return BacktestBroker(starting_aum=10000, maker_fee=0.0, taker_fee=0.0, slippage=0.0)
