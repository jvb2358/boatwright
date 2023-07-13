import sys
sys.path.append('../..')
# from src.Candles.DatabaseInterface import DatabaseInterface
from src.Backtest import Backtest
from src.Brokers import BacktestBroker
from example_MACD import MACD
from src.Visualization.plot_backtest import plot_backtest
from datetime import datetime
import matplotlib.pyplot as plt

# DB = DatabaseInterface(source="COINBASE", debug=True)

start = datetime(year=2023, month=5, day=1, hour=1, minute=0)
end = datetime(year=2023, month=5, day=1, hour=12, minute=0)

broker = BacktestBroker(taker_fee=0, maker_fee=0)
strategy = MACD(fast_period=10, slow_period=20, product_id="BTC-USD")
backtest = Backtest(broker, strategy, "BTC-USD", start, end, 1, "min", data_source="COINBASE", debug=True)
backtest.run()
plot_backtest(backtest)

# print("BACKTEST ORDERS")
# print(backtest.orders)
# for order in backtest.orders:
#     print(order.status)

# backtest.orders[0].print_order()
# backtest.orders[1].print_order()

# print("BROKER ORDERS")
# print(broker.orders)
# for order_id, order in broker.orders.items():
#     print(order.status)



plt.show()
