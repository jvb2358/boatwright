from QuantPyle import ParameterScan
from QuantPyle.ParameterScan import generate_parameter_combinations
from QuantPyle.Brokers import BacktestBroker
from QuantPyle.Data import DatabaseInterface
from QuantPyle.Visualization import param_scan_stack_aum, param_scan_1D
from QuantPyle.PerformanceMetrics import PercentProfit
from MACD import MACD
from datetime import datetime
import matplotlib.pyplot as plt

# 1. define the strategy and broker model, load data
br = BacktestBroker(taker_fee=0, maker_fee=0, slippage=0, quote_symbol="USD")
s = MACD(fast_period=0, slow_period=0, broker=br, base_symbol="BTC") # note that the parameters will be overwritten for each iteration of the parameter scan

start = datetime(year=2023, month=7, day=8, hour=0, minute=0)
end = datetime(year=2023, month=7, day=9, hour=0, minute=0)
db = DatabaseInterface(source="COINBASE")
data = db.load(symbol=s.base_symbol, start=start, end=end, interval=1, interval_unit="min") 
# NOTE: for each backtest data will be trimmed off the start of this data chunk such that each backtest (which have different prerequisite data requirements) is across the same date/time range


# 2. generate a list of parameters combinations to scan
scan = {
    "fast_period": [25,50,75,100,125],
    "slow_period": [50,100,150,200,250]
}
parameters_sets = generate_parameter_combinations(scan)
# for MACD remove scenarios where fast_period >= slow_period
parameters_sets = [p for p in parameters_sets if (p["fast_period"] < p["slow_period"])]

# 3. declare the parameter scan, initialize data, and run
parameter_scan = ParameterScan(strategy=s, scan=parameters_sets, data=data)
parameter_scan.make_backtests() # creates a backtest for each parameter combination
parameter_scan.set_backtests_data() # set the data for each backtest, correcting for different prerequisite data lengths
parameter_scan.run(verbose=True)

# 4. analyze results
param_scan_stack_aum(parameter_scan)
param_scan_1D(parameter_scan, parameter="fast_period", performance_metric=PercentProfit())
param_scan_1D(parameter_scan, parameter="slow_period", performance_metric=PercentProfit())
plt.show()
