
import boatwright
from boatwright.Visualization import plot_backtest
from StopLoss_TakeProfit_MACD import StopLoss_TakeProfit_MACD
from datetime import datetime
import matplotlib.pyplot as plt

# 1. define the backtest broker model
broker = boatwright.Brokers.BacktestBroker(taker_fee=0, maker_fee=0, slippage=0, quote_symbol="USD")

# 2. define the strategy
strategy = StopLoss_TakeProfit_MACD(fast_period=7, slow_period=14, stop_loss_pct=5, take_profit_pct=5, symbol="BTC")

# 3. load data for the backtet (including prequisite data for necessary for signal generation)
database = boatwright.Data.CSVdatabase(source="QUICKSTART", debug=False, dir="../quickstart_data/")
start = datetime(year=2024, month=1, day=1, hour=1, minute=0)
end = datetime(year=2024, month=1, day=20, hour=12, minute=0)
data = database.load(symbol=strategy.symbol, start=start, end=end, prerequisite_data_length=strategy.calc_prerequisite_data_length(), granularity=1, granularity_unit="MINUTE", verbose=True)

# 4. declare and run the backtest
backtest = boatwright.Backtest(strategy=strategy, broker=broker, data=data, debug=False)
backtest.run(verbose=True)

# 5. analyze results
plot_backtest(backtest)
plt.show()
