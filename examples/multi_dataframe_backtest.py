"""Trade BTC hourly using daily, hourly, and one-minute RSI from the quickstart data."""

from datetime import datetime, timedelta
from pathlib import Path

from boatwright import BacktestBroker, MultiDataframeBacktest, MultiDataframeStrategy
from boatwright.Data.OHLCV.CSVdatabase import CSVdatabase
from boatwright.Indicators import rsi
from boatwright.Orders.Order import MarketOrder
from boatwright.Visualization import plot_backtest
import matplotlib.pyplot as plt


class MultiTimeframeRSI(MultiDataframeStrategy):
    def __init__(self, symbol="BTC", period=14):
        super().__init__(symbol)
        self.p["period"] = period

    def calc_prerequisite_data_length(self):
        return {key: self.p["period"] for key in ("daily", "hourly", "minute")}

    def calculate_frame_signals(self, key, frame):
        frame["rsi"] = rsi(frame["close"], period=self.p["period"])
        return frame

    def calculate_signals(self, data):
        daily = data["daily__rsi"]
        hourly = data["rsi"]  # The hourly stepframe keeps its original column names.
        minute = data["minute__rsi"]
        data["buy"] = (daily > 50) & (hourly < 50) & (minute < 50)
        data["sell"] = (daily > 50) & (hourly > 50) & (minute > 50)
        return data

    def step(self, row):
        holding = self.broker.assets[self.symbol]["qty"] > 0
        if row["buy"] and not holding:
            self.place_order(MarketOrder(self.symbol, "BUY", frac=1))
        elif row["sell"] and holding:
            self.place_order(MarketOrder(self.symbol, "SELL", frac=1))

    def plot_info(self):
        return {
            ("daily", "rsi"): {"ax_id": "RSI", "label": "Daily RSI", "color": "C0",
                               "drawstyle": "steps-post", "zorder": 3},
            ("hourly", "rsi"): {"ax_id": "RSI", "label": "Hourly RSI", "color": "C1", "zorder": 2},
            ("minute", "rsi"): {"ax_id": "RSI", "label": "Minute RSI", "color": "C2", "alpha": 0.4},
        }


def load_frames(strategy, start, end):
    """Load BTC bars for decisions between start and end, including RSI warm-up."""
    data_dir = Path(__file__).resolve().parent / "quickstart_data"
    database = CSVdatabase(source="ALPACA", dir=str(data_dir))
    warmup = strategy.calc_prerequisite_data_length()
    frames = {}
    for key, unit, duration in [
        ("daily", "DAY", timedelta(days=1)),
        ("hourly", "HOUR", timedelta(hours=1)),
        ("minute", "MINUTE", timedelta(minutes=1)),
    ]:
        # The CSVs label each bar by its open. Decisions use completed bars.
        frame = database.load(
            symbol=strategy.symbol, start=start - duration, end=end - duration,
            granularity_unit=unit, prerequisite_data_length=warmup[key],
        )
        frame["available_at"] = frame["datetime"] + duration
        frames[key] = frame
    return frames


if __name__ == "__main__":
    strategy = MultiTimeframeRSI()
    frames = load_frames(strategy, start=datetime(2025, 1, 1), end=datetime(2025, 7, 1, 23))
    backtest = MultiDataframeBacktest(
        strategy=strategy, data=frames, broker=BacktestBroker(maker_fee=0, taker_fee=0), stepframe="hourly",
    )
    backtest.run()
    
    plot_backtest(backtest)
    plt.show()
