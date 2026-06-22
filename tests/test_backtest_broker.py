from datetime import datetime, timedelta
import importlib

import pandas as pd

from boatwright.Orders.Order import LimitOrder, MarketOrder, StopOrder


def _step_bar(broker, dt, open_, high, low, close, volume=1000.0, symbol="BTC"):
    broker.step(
        symbol,
        pd.Series(
            {
                "datetime": dt,
                "open": open_,
                "high": high,
                "low": low,
                "close": close,
                "volume": volume,
            }
        ),
    )


def test_broker_reset_and_update_aum(broker):
    broker.reset()
    assert broker.cash == broker.starting_aum
    assert broker.aum == broker.starting_aum
    assert broker.orders["OPEN"] == {}

    broker.assets["BTC"] = {"qty": 2.0, "close": 100.0}
    broker.cash = 50.0
    assert broker.update_aum() == 250.0


def test_market_order_executes_after_next_step(broker):
    broker.set_asset_allocation("BTC", 1.0)
    t0 = datetime(2025, 1, 1, 0, 0)
    t1 = t0 + timedelta(minutes=1)

    _step_bar(broker, t0, 100.0, 102.0, 98.0, 100.0)

    order = MarketOrder(symbol="BTC", side="BUY", frac=0.5)
    broker.place_order(order)
    assert order.status == "OPEN"

    _step_bar(broker, t1, 101.0, 103.0, 99.0, 101.0)
    assert order.status == "FILLED"
    assert broker.assets["BTC"]["qty"] > 0


def test_limit_order_moves_open_to_filled(monkeypatch, broker):
    broker.set_asset_allocation("BTC", 1.0)
    t0 = datetime(2025, 1, 1, 0, 0)
    t1 = t0 + timedelta(minutes=1)

    _step_bar(broker, t0, 100.0, 101.0, 99.0, 100.0)

    # Avoid probabilistic flakes by forcing random draw to execute.
    broker_module = importlib.import_module("boatwright.Brokers.BacktestBroker")
    monkeypatch.setattr(broker_module.random, "random", lambda: 0.0)

    order = LimitOrder(symbol="BTC", side="BUY", limit_price=100.5, frac=0.2)
    broker.place_order(order)
    assert order.status == "OPEN"

    _step_bar(broker, t1, 100.0, 102.0, 99.0, 101.0)
    assert order.status == "FILLED"


def test_stop_order_triggers_and_suborder_executes(broker):
    broker.set_asset_allocation("BTC", 1.0)
    t0 = datetime(2025, 1, 1, 0, 0)
    t1 = t0 + timedelta(minutes=1)
    t2 = t1 + timedelta(minutes=1)

    _step_bar(broker, t0, 100.0, 101.0, 99.0, 100.0)
    broker.assets["BTC"]["qty"] = 1.0

    sell_order = MarketOrder(symbol="BTC", side="SELL", size=0.5)
    stop = StopOrder(order=sell_order, target_price=99.0, less_than=True)
    broker.place_order(stop)
    assert stop.status == "OPEN"

    # Stop condition met; stop transitions to FILLED and submits inner order.
    _step_bar(broker, t1, 100.0, 100.5, 97.0, 98.0)
    assert stop.status == "FILLED"

    # Inner market sell executes on following bar due same-bar protection.
    _step_bar(broker, t2, 98.0, 99.0, 96.0, 97.0)
    assert broker.assets["BTC"]["qty"] < 1.0
