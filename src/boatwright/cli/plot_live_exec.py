from ..Logging import readSignalLog, readOrderLogs
from ..Backtest import Backtest
from ..Brokers.BacktestBroker import BacktestBroker
from ..Visualization.plot_backtest import plot_backtest
import importlib.util
import os
import matplotlib.pyplot as plt


def plot_live_exec(data_file, orders_path):
    metadata, data = readSignalLog(data_file)
    print(metadata)

    # Ensure the strategy file path is correct
    strategy_file = metadata["strategy_file"]
    if not os.path.isfile(strategy_file):
        raise FileNotFoundError(f"Strategy file not found: {strategy_file}")

    # Dynamic loading of the strategy module
    spec = importlib.util.spec_from_file_location("strategy", strategy_file)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load strategy module from file: {strategy_file}")

    strategy_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(strategy_module)
    strategy_class = getattr(strategy_module, metadata["strategy_class"])
    strategy = strategy_class(**metadata["strategy_params"], symbol=metadata["symbol"])

    # Load the log data and set up, but dont run, a backtest object
    backtest = Backtest(strategy=strategy, data=data, broker=BacktestBroker())
    backtest.broker.orders = readOrderLogs(orders_path)
    
    # plot the backtest
    plot_backtest(backtest)
    plt.show()