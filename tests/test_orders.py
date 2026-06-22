from datetime import datetime, timedelta

from boatwright.Orders.Order import LimitOrder, MarketOrder, StopOrder, TrailingOrder


def test_market_order_initialization():
    order = MarketOrder(symbol="BTC", side="BUY", frac=0.5)
    assert order.type == "MARKET"
    assert order.configuration["frac"] == 0.5


def test_limit_order_trigger_logic():
    buy = LimitOrder(symbol="BTC", side="BUY", limit_price=99.0, frac=1)
    sell = LimitOrder(symbol="BTC", side="SELL", limit_price=101.0, frac=1)

    assert buy.triggered(open=100, high=102, low=98, close=101, volume=1)
    assert sell.triggered(open=100, high=102, low=98, close=101, volume=1)


def test_stop_and_trailing_trigger_logic():
    stop_order = StopOrder(order=MarketOrder("BTC", "SELL", frac=1), target_price=95.0, less_than=True)
    assert stop_order.triggered(94.0)
    assert not stop_order.triggered(96.0)

    trailing = TrailingOrder(
        order=MarketOrder("BTC", "SELL", frac=1),
        price=100.0,
        pct_less_than_max=3.0,
    )
    assert not trailing.triggered(102.0)
    assert trailing.triggered(98.5)


def test_order_expiration_modes():
    now = datetime(2025, 1, 1)

    gtc = MarketOrder("BTC", "BUY", frac=1)
    gtc.time_opened = now
    assert gtc.expired(now + timedelta(days=10)) is False

    gtd = MarketOrder("BTC", "BUY", frac=1)
    gtd.time_in_force = now + timedelta(hours=2)
    gtd.time_opened = now
    assert gtd.expired(now + timedelta(hours=1)) is False
    assert gtd.expired(now + timedelta(hours=3)) is True
