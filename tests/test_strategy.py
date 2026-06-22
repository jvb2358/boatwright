from textwrap import dedent

import pytest

from boatwright.Brokers.BacktestBroker import BacktestBroker
from boatwright.Orders.Order import MarketOrder
from boatwright.Strategy import Strategy


def test_strategy_is_abstract():
    with pytest.raises(TypeError):
        Strategy(symbol="BTC")


def test_place_order_requires_broker(strategy):
    with pytest.raises(AttributeError):
        strategy.place_order(MarketOrder(symbol="BTC", side="BUY", frac=0.25))


def test_set_broker_and_place_order(strategy):
    broker = BacktestBroker(starting_aum=10000, maker_fee=0.0, taker_fee=0.0, slippage=0.0)
    broker.set_asset_allocation("BTC", 1.0)
    broker.assets["BTC"].update(
        {
            "datetime": strategy.__class__.__name__,
            "open": 100.0,
            "high": 105.0,
            "low": 95.0,
            "close": 100.0,
            "volume": 1000.0,
        }
    )

    strategy.set_broker(broker)
    order = MarketOrder(symbol="BTC", side="BUY", frac=0.10)
    strategy.place_order(order)

    assert order.order_id in broker.orders["OPEN"]


def test_load_strategy_from_file(tmp_path):
    strategy_file = tmp_path / "temp_strategy.py"
    strategy_file.write_text(
        dedent(
            """
            class TempStrategy:
                def calc_prerequisite_data_length(self):
                    return 0

                def calculate_signals(self, data):
                    return data

                def step(self, row):
                    return None
            """
        ),
        encoding="utf-8",
    )

    loaded = Strategy.load_strategy(str(strategy_file))
    assert loaded.__name__ == "TempStrategy"
