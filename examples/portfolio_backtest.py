import QuantPyle
from QuantPyle.Data.Collection.Historical import AlpacaCollector
from QuantPyle import PortfolioBacktest
from QuantPyle.Brokers import BacktestBroker
from MACD import MACD
from datetime import datetime
import matplotlib.pyplot as plt
import pandas as pd


start = datetime(year=2023, month=6, day=1, hour=1, minute=0)
end = datetime(year=2023, month=12, day=1, hour=12, minute=0)
granularity_unit="HOUR"
syms = ["AAPL", "MSFT", "GOOGL", "AMZN", "AMD", "NVDA", "INTC"]

# If you haven't already, collect the historical data
# collector = AlpacaCollector()
database = QuantPyle.Data.CSVdatabase(source="ALPACA", debug=False)
# for sym in syms:
#     data = collector.collect(sym, start, end, granularity_unit, verbose=True) # retrieves data via Alpaca API 
#     database.save(sym, data, granularity_unit, verbose=False) # saves data as .csv files

broker_params = {"taker_fee":0, "maker_fee":0, "slippage":0, "quote_symbol":"USD", "starting_aum":1000}
strategy = MACD(fast_period=7, slow_period=14, symbol=None, broker=BacktestBroker(**broker_params))

data_dict = {}
for sym in syms:
    data_dict[sym] = database.load(symbol=sym, start=start, end=end, prerequisite_data_length=strategy.calc_prerequisite_data_length(), granularity=1, granularity_unit=granularity_unit, verbose=False)

portfolio = PortfolioBacktest(data_dict, strategy_dict=strategy)
portfolio.divide_portfolio(split_dict={"AAPL":.1, "MSFT":.1, "GOOGL":.1, "AMZN":.1, "AMD":.1, "NVDA":.1, "INTC":.4}, starting_aum=10000)
portfolio.run(verbose=True)

QuantPyle.Visualization.plot_portfolio(portfolio)
plt.show()