from QuantPyle.Data.DatabaseInterface import DatabaseInterface
from QuantPyle.Backtest import Backtest
from QuantPyle.Brokers import BacktestBroker
from QuantPyle.Visualization.plot_backtest import plot_backtest
from marketOrderMACD import MarketMACD
from limitOrderMACD import LimitMACD
from stopOrderMACD import StopMACD
from datetime import datetime
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import datetime as dt

base_symbol = "BTC"
DB = DatabaseInterface(source="COINBASE", debug=False)
start = datetime(year=2023, month=5, day=1, hour=1, minute=0)
end = datetime(year=2023, month=5, day=1, hour=12, minute=0)

# market:
market = MarketMACD(fast_period=15, slow_period=30, base_symbol=base_symbol)
market_data = DB.load(symbol=base_symbol, start=start, end=end, prerequisite_data_length=market.calc_prerequisite_data_length(), interval=1, interval_unit="min")
market_broker = BacktestBroker(taker_fee=0, maker_fee=0, slippage=0, quote_symbol="USD")
marketBacktest = Backtest(broker=market_broker, strategy=market, data=market_data, debug=False)
marketBacktest.run()

# limit
limit = LimitMACD(fast_period=15, slow_period=30, base_symbol=base_symbol)
limit_data = DB.load(symbol=base_symbol, start=start, end=end, prerequisite_data_length=limit.calc_prerequisite_data_length(), interval=1, interval_unit="min")
limit_broker = BacktestBroker(taker_fee=0, maker_fee=0, slippage=0, quote_symbol="USD")
limitBacktest = Backtest(broker=limit_broker, strategy=limit, data=limit_data, debug=False)
limitBacktest.run()

# stop
stop = StopMACD(fast_period=15, slow_period=30, base_symbol=base_symbol)
stop_data = DB.load(symbol=base_symbol, start=start, end=end, prerequisite_data_length=limit.calc_prerequisite_data_length(), interval=1, interval_unit="min")
stop_broker = BacktestBroker(taker_fee=0, maker_fee=0, slippage=0, quote_symbol="USD")
stopBacktest = Backtest(broker=stop_broker, strategy=stop, data=stop_data, debug=False)
stopBacktest.run()


# --------- Visualiztion: ----------
dates = [dt.datetime.fromtimestamp(ts) for ts in marketBacktest.data["timestamp"]]

fig, ax = plt.subplots(figsize=(10,6))
ax.plot(dates, marketBacktest.data["close"], label=marketBacktest.product_id, color="black")
ax.set_ylabel(f"close price [{marketBacktest.broker.quote_symbol}]")

# buy / sells markers
colors = ["C0", "C1", "C2"]
i = 0
for backtest in [marketBacktest, limitBacktest, stopBacktest]:
    color = colors[i]
    buy_orders = [o for id, o in backtest.broker.orders.items() if o.side=="BUY" and o.status=="FILLED" and not o.type == "STOP"]
    buy_dates = [order.time_closed for order in buy_orders]
    buy_prices = [order.info["avg_price"] for order in buy_orders]
    ax.scatter(buy_dates, buy_prices, color=color, marker="^", label=None, zorder=5, alpha=0.75)

    sell_orders = [o for id, o in backtest.broker.orders.items() if o.side=="SELL" and o.status=="FILLED" and not o.type == "STOP"]
    # sell_dates = [dt.datetime.fromtimestamp(order.time_closed) for order in sell_orders]
    sell_dates = [order.time_closed for order in sell_orders]
    sell_prices = [order.info["avg_price"] for order in sell_orders]
    ax.scatter(sell_dates, sell_prices, color=color, marker="v", label=None, zorder=5, alpha=0.75)
    i += 1

# setup legend:
ax.plot([], [], color="C0", label="market")
ax.plot([], [], color="C1", label="limit")
ax.plot([], [], color="C2", label="stop market")
ax.scatter([], [], color="black", marker="^", label="buy")
ax.scatter([], [], color="black", marker="v", label="sell")
ax.legend(loc="best")


plt.show()

