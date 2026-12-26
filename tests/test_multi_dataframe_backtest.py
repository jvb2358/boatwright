import asyncio
from copy import deepcopy

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from boatwright import Backtest, BacktestBroker, MultiDataframeBacktest, MultiDataframeStrategy, Strategy
from boatwright.Indicators import rsi
from boatwright.Orders.Order import MarketOrder
from boatwright.PerformanceMetrics import ROI
from boatwright.Visualization import plot_backtest


class TrendStrategy(MultiDataframeStrategy):
    def calc_prerequisite_data_length(self):
        return {"daily": 1, "fast": 1}

    def calculate_frame_signals(self, key, frame):
        if key == "daily":
            frame["average"] = frame["close"].rolling(2).mean()
        if key == "fast":
            frame["change"] = frame["close"].diff()
        return frame

    def calculate_signals(self, data):
        data["long"] = (data["close"] > data["daily__average"]) & (data["fast__change"] > 0)
        return data

    def step(self, row):
        holding = self.broker.assets[self.symbol]["qty"] > 0
        if row["long"] != holding:
            self.place_order(MarketOrder(self.symbol, "BUY" if row["long"] else "SELL", frac=1))


class Passive(MultiDataframeStrategy):
    def step(self, row):
        pass


@pytest.fixture
def frames():
    hourly = pd.DataFrame({"close": [20., 22., 24., 26.]},
                          index=pd.date_range("2025-01-03 13:00", periods=4, freq="h"))
    hourly["open"] = hourly["close"]
    hourly["low"] = hourly["close"] - 1
    hourly["high"] = hourly["close"] + 1
    hourly["volume"] = 100
    hourly["available_at"] = hourly.index + pd.Timedelta(hours=1)
    daily = pd.DataFrame({"datetime": pd.date_range("2025-01-01", periods=3),
                          "close": [10., 12., 1000.]})
    daily["available_at"] = daily["datetime"] + pd.Timedelta(hours=16)
    fast = pd.DataFrame({"close": [0., 1., 4., 5., 0., 9.]}, index=pd.to_datetime([
        "2025-01-03 13:50", "2025-01-03 13:55", "2025-01-03 14:01",
        "2025-01-03 14:55", "2025-01-03 15:01", "2025-01-03 16:00",
    ]))
    return {"daily": daily, "hourly": hourly.iloc[::-1], "fast": fast}


def test_native_signals_and_availability(frames, broker):
    original = {key: frame.copy() for key, frame in frames.items()}
    bt = MultiDataframeBacktest(TrendStrategy("BTC"), frames, broker, stepframe="hourly")
    bt.calculate_signals()
    data = bt.data
    assert bt.strategy.df is data
    assert data["datetime"].dt.hour.tolist() == [14, 15, 16, 17]
    assert data["bar_datetime"].dt.hour.tolist() == [13, 14, 15, 16]
    assert data["fast__datetime"].dt.strftime("%H:%M").tolist() == ["13:55", "14:55", "16:00", "16:00"]
    assert data["fast__change"].tolist() == [1, 1, 9, 9]
    assert data["daily__datetime"].dt.day.tolist() == [2, 2, 3, 3]
    assert data["daily__average"].tolist() == [11, 11, 506, 506]
    assert (data["daily__available_at"] <= data["datetime"]).all()
    assert data["long"].tolist() == [True, True, False, False]
    bt.calculate_signals()
    pd.testing.assert_frame_equal(data, bt.data)
    for key in frames:
        pd.testing.assert_frame_equal(frames[key], original[key])


def test_plot_native_and_aligned_series(frames, broker, monkeypatch):
    class RSIStrategy(Passive):
        def calculate_frame_signals(self, key, frame):
            frame["rsi"] = rsi(frame["close"], period=2)
            return frame

    frames["minute"] = frames.pop("fast")
    frames["minute"].loc[pd.Timestamp("2025-01-03 17:00")] = 8.
    frames["minute"].loc[pd.Timestamp("2025-01-03 17:01")] = 3.
    bt = MultiDataframeBacktest(RSIStrategy("BTC"), frames, broker, stepframe="hourly")
    bt.run()
    options = {
        ("daily", "rsi"): {"ax_id": "RSI", "label": "Daily RSI", "drawstyle": "steps-post"},
        ("hourly", "rsi"): {"ax_id": "RSI", "label": "Hourly RSI"},
        ("minute", "rsi"): {"ax_id": "RSI", "label": "Minute RSI"},
        "minute__rsi": {"ax_id": "decisions"},
    }
    original = deepcopy(options)
    monkeypatch.setattr(bt.strategy, "plot_info", lambda: options)
    monkeypatch.setattr(bt.strategy, "calculate_frame_signals", lambda *args: pytest.fail("Recomputed RSI"))
    expected_times = {
        "daily": ["16:00"],
        "hourly": ["14:00", "15:00", "16:00", "17:00"],
        "minute": ["14:01", "14:55", "15:01", "16:00", "17:00"],
    }
    for _ in range(2):
        figs, axs = plot_backtest(bt, candles=False)
        try:
            lines = axs["RSI"].get_lines()
            assert [line.get_label() for line in lines] == ["Daily RSI", "Hourly RSI", "Minute RSI"]
            assert lines[0].get_drawstyle() == "steps-post"
            for key, line in zip(expected_times, lines):
                times = pd.to_datetime(["2025-01-03 " + time for time in expected_times[key]])
                source = frames[key]
                close = pd.Series(source["close"].to_numpy(), index=source.get("available_at", source.index))
                np.testing.assert_array_equal(line.get_xdata(), mdates.date2num(times))
                np.testing.assert_allclose(line.get_ydata(), rsi(close.sort_index(), period=2).loc[times])
            aligned, = axs["decisions"].lines
            np.testing.assert_array_equal(aligned.get_xdata(), mdates.date2num(bt.data["datetime"]))
            np.testing.assert_allclose(aligned.get_ydata(), bt.data["minute__rsi"])
            assert options == original
        finally:
            for fig in figs.values():
                plt.close(fig)


@pytest.mark.parametrize("key", [("missing", "close"), ("daily", "missing")])
def test_unknown_native_plot_series_names_the_key(frames, broker, monkeypatch, key):
    bt = MultiDataframeBacktest(Passive("BTC"), frames, broker, stepframe="hourly")
    bt.run()
    monkeypatch.setattr(bt.strategy, "plot_info", lambda: {key: {}})
    with pytest.raises(KeyError) as error:
        plot_backtest(bt)
    assert repr(key) in str(error.value)


def test_single_dataframe_plot_info(strategy, sample_ohlcv_data, broker, monkeypatch):
    bt = Backtest(strategy, sample_ohlcv_data, broker)
    bt.run()
    monkeypatch.setattr(strategy, "plot_info", lambda: {"signal": {"color": "red"}})
    figs, axs = plot_backtest(bt, candles=False)
    try:
        line, = axs["signal"].lines
        assert line.get_label() == "signal"
        assert line.get_color() == "red"
        np.testing.assert_array_equal(line.get_xdata(), mdates.date2num(bt.data["datetime"]))
        np.testing.assert_array_equal(line.get_ydata(), bt.data["signal"])
    finally:
        for fig in figs.values():
            plt.close(fig)


@pytest.mark.parametrize("asynchronous", [False, True])
def test_order_timing_and_equity(frames, broker, asynchronous):
    bt = MultiDataframeBacktest(TrendStrategy("BTC"), frames, broker, stepframe="hourly")
    if asynchronous:
        asyncio.run(bt.run_async())
    else:
        bt.calculate_signals()
        bt.run(skip_calculate_signals=True)
    buy, sell = broker.orders["FILLED"].values()
    assert (buy.time_opened.hour, buy.time_closed.hour, buy.info["avg_price"]) == (14, 15, 22)
    assert (sell.time_opened.hour, sell.time_closed.hour, sell.info["avg_price"]) == (16, 17, 26)
    qty = buy.info["filled_size"]
    assert bt.data["base_amount"].tolist() == [0, qty, qty, 0]
    assert bt.data["aum"].tolist() == pytest.approx([10000, 10000, 10000 + 2 * qty, 10000 + 4 * qty])
    assert ROI().calculate(bt) == pytest.approx(4 * qty)


def test_future_prices_cannot_change_earlier_signals_or_orders(frames):
    def run():
        bt = MultiDataframeBacktest(TrendStrategy("BTC"), frames, BacktestBroker(), stepframe="hourly")
        bt.run()
        return bt

    first = run()
    frames["daily"].loc[2, "close"] = 0
    frames["fast"].iloc[-1, 0] = 900
    second = run()
    pd.testing.assert_frame_equal(first.data.iloc[:2], second.data.iloc[:2])
    assert first.data["long"].iloc[2] != second.data["long"].iloc[2]
    for bt in [first, second]:
        buy = next(iter(bt.broker.orders["FILLED"].values()))
        assert buy.side == "BUY"
        assert buy.time_opened == bt.data["datetime"].iloc[0]
        assert buy.time_closed == bt.data["datetime"].iloc[1]


def test_single_frame_matches_backtest(sample_ohlcv_data):
    class BuyOnce(Strategy):
        def calc_prerequisite_data_length(self):
            return 2

        def calculate_signals(self, data):
            data["trigger"] = data["close"].diff(2) > 0
            return data

        def step(self, row):
            if row["trigger"] and self.broker.assets[self.symbol]["qty"] == 0:
                self.place_order(MarketOrder(self.symbol, "BUY", frac=0.5))

    class MultiBuyOnce(MultiDataframeStrategy):
        calculate_signals = BuyOnce.calculate_signals
        step = BuyOnce.step

        def calc_prerequisite_data_length(self):
            return {"only": 2}

    single = Backtest(BuyOnce("BTC"), sample_ohlcv_data.copy(), BacktestBroker())
    multi = MultiDataframeBacktest(MultiBuyOnce("BTC"), {"only": sample_ohlcv_data}, BacktestBroker())
    single.run()
    multi.run()
    pd.testing.assert_frame_equal(single.data, multi.data[single.data.columns], check_dtype=False)
    single_order, = single.broker.orders["FILLED"].values()
    multi_order, = multi.broker.orders["FILLED"].values()
    assert (multi_order.time_opened, multi_order.time_closed) == (single_order.time_opened, single_order.time_closed)
    assert multi_order.info["avg_price"] == single_order.info["avg_price"]


def test_timezones_and_default_stepframe(frames, broker):
    hourly = frames["hourly"].drop(columns="available_at").tz_localize("America/New_York")
    fast = frames["fast"].tz_localize("America/New_York").tz_convert("Europe/Paris")
    bt = MultiDataframeBacktest(Passive("BTC"), {"hour": hourly, "fast": fast}, broker)
    bt.calculate_signals()
    assert bt.stepframe == "hour"
    assert str(bt.data["datetime"].dt.tz) == "UTC"
    assert bt.data["datetime"].dt.hour.tolist() == [19, 20, 21]
    assert bt.data["fast__close"].tolist() == [1, 5, 9]


def test_no_eligible_step(frames, broker):
    frames["daily"]["available_at"] += pd.Timedelta(days=7)
    bt = MultiDataframeBacktest(TrendStrategy("BTC"), frames, broker, stepframe="hourly")
    with pytest.raises(ValueError, match="No eligible step"):
        bt.run()


def test_steps_start_after_each_native_warmup(frames, broker):
    class WarmupStrategy(TrendStrategy):
        def calc_prerequisite_data_length(self):
            return {"hourly": 1, "fast": 5}

    bt = MultiDataframeBacktest(WarmupStrategy("BTC"), frames, broker, stepframe="hourly")
    bt.run()
    assert bt.data["datetime"].dt.hour.tolist() == [16, 17]
    assert bt.data["fast__change"].tolist() == [9, 9]
    assert not broker.orders["FILLED"]


@pytest.mark.parametrize(("problem", "error"), [
    ("duplicate", "fast.*duplicate"), ("missing", "fast.*missing"), ("timezone", "fast.*aware"),
    ("collision", "fast.*colliding"), ("absent_step", "Unknown stepframe"), ("warmup", "daily.*warm-up"),
    ("empty", "No eligible step.*fast"), ("account_column", "collide.*aum"),
])
def test_invalid_input(frames, broker, problem, error):
    stepframe = "hourly"
    if problem == "duplicate":
        frames["fast"] = pd.concat([frames["fast"], frames["fast"]])
    elif problem == "missing":
        frames["fast"]["available_at"] = pd.NaT
    elif problem == "timezone":
        frames["fast"] = frames["fast"].tz_localize("UTC")
    elif problem == "collision":
        frames["hourly"]["fast__close"] = 0
    elif problem == "absent_step":
        stepframe = "unknown"
    elif problem == "warmup":
        frames["daily"] = frames["daily"].iloc[:1]
    elif problem == "empty":
        frames["fast"] = frames["fast"].iloc[:0]
    elif problem == "account_column":
        frames["hourly"]["aum"] = 0
    with pytest.raises(ValueError, match=error):
        MultiDataframeBacktest(TrendStrategy("BTC"), frames, broker, stepframe=stepframe).run()


def test_skip_requires_preparation(frames, broker):
    bt = MultiDataframeBacktest(Passive("BTC"), frames, broker, stepframe="hourly")
    with pytest.raises(ValueError, match="calculate_signals"):
        bt.run(skip_calculate_signals=True)
