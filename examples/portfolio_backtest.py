import QuantPyle
from QuantPyle import PortfolioBacktest
from QuantPyle.Brokers import BacktestBroker
from MACD import MACD
from datetime import datetime
import matplotlib.pyplot as plt
import pandas as pd


broker_params = {"taker_fee":0, "maker_fee":0, "slippage":0, "quote_symbol":"USD"}

strategy_dict = {
    "AAPL":MACD(fast_period=7, slow_period=14, symbol="AAPL", broker=BacktestBroker(**broker_params)),
    "MSFT":MACD(fast_period=7, slow_period=14, symbol="MSFT", broker=BacktestBroker(**broker_params))
}

database = QuantPyle.Data.CSVdatabase(source="ALPACA", debug=False)
start = datetime(year=2023, month=9, day=1, hour=1, minute=0)
end = datetime(year=2023, month=12, day=1, hour=12, minute=0)
aapl_data = database.load(symbol="AAPL", start=start, end=end, prerequisite_data_length=strategy_dict["AAPL"].calc_prerequisite_data_length(), granularity=1, granularity_unit="HOUR", verbose=True)
msft_data = database.load(symbol="MSFT", start=start, end=end, prerequisite_data_length=strategy_dict["MSFT"].calc_prerequisite_data_length(), granularity=1, granularity_unit="HOUR", verbose=True)

data_dict = {
    "AAPL":aapl_data,
    "MSFT":msft_data
}

portfolio = PortfolioBacktest(data_dict, strategy_dict)
portfolio.divide_portfolio(split_dict={"AAPL":0.25,"MSFT":0.5}, starting_aum=1000)
portfolio.run(verbose=True)

QuantPyle.Visualization.plot_portfolio(portfolio)
plt.show()