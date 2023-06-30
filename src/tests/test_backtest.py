import sys
sys.path.append('../..')
# from src.Candles.DatabaseInterface import DatabaseInterface
from src.Backtest import Backtest
from src.Brokers import BacktestBroker
from example_MACD import MACD
from datetime import datetime
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import datetime as dt

# DB = DatabaseInterface(source="COINBASE", debug=True)

start = datetime(year=2023, month=5, day=1, hour=1, minute=0)
end = datetime(year=2023, month=5, day=1, hour=12, minute=0)

broker = BacktestBroker(taker_fee=0, maker_fee=0)
strategy = MACD(fast_period=10, slow_period=20, product_id="BTC-USD")
backtest = Backtest(broker, strategy, "BTC-USD", start, end, 1, "min", data_source="COINBASE", debug=True)
backtest.run()

# print("BACKTEST ORDERS")
# print(backtest.orders)
# for order in backtest.orders:
#     print(order.status)

backtest.orders[0].print_order()
backtest.orders[1].print_order()

# print("BROKER ORDERS")
# print(broker.orders)
# for order_id, order in broker.orders.items():
#     print(order.status)

dates = [dt.datetime.fromtimestamp(ts) for ts in backtest.data["timestamp"]]

fig, ax = plt.subplots()
ax.plot(dates, backtest.data["aum"], label="aum")
ax.set_ylabel("aum [$]")
ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d, %H:%M'))
for label in ax.get_xticklabels(which='major'):
    label.set(rotation=30, horizontalalignment='right')
fig.tight_layout()


fig = plt.figure()
ax = fig.add_subplot(sharex=ax)
ax.plot(dates, backtest.data["close"], label="BTC-USD")

buy_orders = [order for order in backtest.orders if order.side=="BUY" and order.status=="FILLED"]
sell_orders = [order for order in backtest.orders if order.side=="SELL"]
# print(f"sell order: {sell_orders}")
sell_orders[0].print_order()

buy_dates = [dt.datetime.fromtimestamp(order.time_closed) for order in buy_orders]
buy_prices = [order.info["avg_price"] for order in buy_orders]
ax.scatter(buy_dates, buy_prices, color="lime")

sell_dates = [dt.datetime.fromtimestamp(order.time_closed) for order in sell_orders]
sell_prices = [order.info["avg_price"] for order in sell_orders]
ax.scatter(sell_dates, sell_prices, color="red")

ax.set_ylabel("price [$]")
ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d, %H:%M'))
for label in ax.get_xticklabels(which='major'):
    label.set(rotation=30, horizontalalignment='right')
fig.tight_layout()

plt.show()
