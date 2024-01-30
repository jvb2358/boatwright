from boatwright.Brokers import BacktestBroker
from boatwright.Data import DatabaseInterface
from boatwright import Backtest
from boatwright.Visualization import plot_backtest
from StopLoss_TakeProfit_MACD import StopLoss_TakeProfit_MACD
from datetime import datetime
import matplotlib.pyplot as plt

# 1. define the backtest broker model
broker = BacktestBroker(taker_fee=0, maker_fee=0, slippage=0, quote_symbol="USD")

# 2. define the strategy
strategy = StopLoss_TakeProfit_MACD(fast_period=7, slow_period=14, stop_loss_pct=5, take_profit_pct=5, symbol="BTC", broker=broker)

# 3. load data for the backtet (including prequisite data for necessary for signal generation)
database = DatabaseInterface(source="COINBASE", debug=False)
start = datetime(year=2023, month=5, day=1, hour=1, minute=0)
end = datetime(year=2023, month=5, day=1, hour=12, minute=0)
data = database.load(symbol=strategy.symbol, start=start, end=end, prerequisite_data_length=strategy.calc_prerequisite_data_length(), interval=1, interval_unit="min")

# 4. declare and run the backtest
backtest = Backtest(strategy=strategy, data=data, debug=False)
backtest.run()

# 5. analyze results
plot_backtest(backtest)
plt.show()
