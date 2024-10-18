from boatwright.Data.CSVdatabase import CSVdatabase
from boatwright.Backtest import Backtest
from boatwright.Brokers import BacktestBroker
from boatwright.Visualization import plot_backtest
from marketOrderMACD import MarketMACD
from limitOrderMACD import LimitMACD
from stopOrderMACD import StopMACD
from datetime import datetime
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import datetime as dt

symbol = "BTC"
DB = CSVdatabase(source="QUICKSTART", debug=False, dir="~/boatwright/examples/quickstart_data/")
start = datetime(year=2024, month=1, day=1, hour=1, minute=0)
end = datetime(year=2024, month=1, day=20, hour=12, minute=0)

# market:
market = MarketMACD(fast_period=15, slow_period=30, symbol=symbol)
market_data = DB.load(symbol=symbol, start=start, end=end, prerequisite_data_length=market.calc_prerequisite_data_length(), granularity=1, granularity_unit="MINUTE", verbose=True)
market_broker = BacktestBroker(taker_fee=0, maker_fee=0, slippage=0, quote_symbol="USD")
marketBacktest = Backtest(broker=market_broker, strategy=market, data=market_data, debug=False)
marketBacktest.run(verbose=True)

# limit
limit = LimitMACD(fast_period=15, slow_period=30, time_in_force=dt.timedelta(minutes=5), symbol=symbol)
limit_data = DB.load(symbol=symbol, start=start, end=end, prerequisite_data_length=limit.calc_prerequisite_data_length(), granularity=1, granularity_unit="MINUTE", verbose=True)
limit_broker = BacktestBroker(taker_fee=0, maker_fee=0, slippage=0, quote_symbol="USD")
limitBacktest = Backtest(broker=limit_broker, strategy=limit, data=limit_data, debug=False)
limitBacktest.run(verbose=True)

# stop
stop = StopMACD(fast_period=15, slow_period=30, symbol=symbol)
stop_data = DB.load(symbol=symbol, start=start, end=end, prerequisite_data_length=limit.calc_prerequisite_data_length(), granularity=1, granularity_unit="MINUTE", verbose=True)
stop_broker = BacktestBroker(taker_fee=0, maker_fee=0, slippage=0, quote_symbol="USD")
stopBacktest = Backtest(broker=stop_broker, strategy=stop, data=stop_data, debug=False)
stopBacktest.run(verbose=True)


# --------- Visualiztion: ----------
dates = [dt.datetime.fromtimestamp(ts) for ts in marketBacktest.data["timestamp"]]

fig1, ax1 = plt.subplots(figsize=(10,6))
ax1.plot(dates, marketBacktest.data["close"], label=symbol, color="black")
ax1.set_ylabel(f"close price [{marketBacktest.broker.quote_symbol}]")

fig2, ax2 = plt.subplots(figsize=(10,6))
ax2.set_ylabel("assets under management [$]")
buy_and_hold = (marketBacktest.broker.starting_aum / marketBacktest.data["close"].iloc[0]) * marketBacktest.data["close"]
ax2.plot(dates, buy_and_hold, label="buy & hold", color="black")

# buy / sells markers
colors = ["C0", "C1", "C2"]
i = 0
for backtest in [marketBacktest, limitBacktest, stopBacktest]:
    color = colors[i]
    buy_orders = [o for o in backtest.strategy.broker.orders["FILLED"].values() if o.side=="BUY" and (o.type == "MARKET" or o.type == "LIMIT")]
    buy_dates = [order.time_closed for order in buy_orders]
    buy_prices = [order.info["avg_price"] for order in buy_orders]
    ax1.scatter(buy_dates, buy_prices, color=color, marker="^", label=None, zorder=5, alpha=0.75)

    sell_orders = [o for o in backtest.strategy.broker.orders["FILLED"].values() if o.side=="SELL" and (o.type == "MARKET" or o.type == "LIMIT")]
    sell_dates = [order.time_closed for order in sell_orders]
    sell_prices = [order.info["avg_price"] for order in sell_orders]
    ax1.scatter(sell_dates, sell_prices, color=color, marker="v", label=None, zorder=5, alpha=0.75)

    ax2.plot(dates, backtest.data["aum"], label=None, color=color)
    i += 1

# setup legend:
ax1.plot([], [], color="C0", label="market")
ax1.plot([], [], color="C1", label="limit")
ax1.plot([], [], color="C2", label="stop market")
ax1.scatter([], [], color="black", marker="^", label="buy")
ax1.scatter([], [], color="black", marker="v", label="sell")
ax1.legend(loc="best")

ax2.plot([], [], color="C0", label="market")
ax2.plot([], [], color="C1", label="limit")
ax2.plot([], [], color="C2", label="stop market")
ax2.legend(loc="best")


plt.show()

