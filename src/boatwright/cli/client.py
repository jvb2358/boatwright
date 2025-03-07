import argparse
import importlib.util
import pandas as pd
import matplotlib.pyplot as plt
from ..Data.Collection.Historical.AlpacaPyCollector import AlpacaPyCollector
from ..Data.Collection.Historical.CoinbaseCollector import CoinbaseCollector
from ..Data.CSVdatabase import CSVdatabase
from ..Logging import readSignalLog, readOrderLogs
from ..Backtest import Backtest
from ..Brokers.BacktestBroker import BacktestBroker
from ..Visualization.plot_backtest import plot_backtest
from ..config import config_data
import datetime
import os

def collect_historical_data(save_loc:str=None):
    source = input("source? (e.g. ALPACA, COINBASE, etc): ").strip().upper()
    api_key = config_data[source]["key"]
    secret_key = config_data[source]["secret"]
    if source == "ALPACA":
        collector = AlpacaPyCollector(api_key, secret_key)
    elif source == "COINBASE":
        collector = CoinbaseCollector(api_key, secret_key)

    symbol = input("Symbol? (e.g. AAPL, BTC/USD): ").strip().upper()
    crypto = input("Is this a crypto currency? (y/n):").strip().lower()
    if crypto is None:
        crypto = False
    elif crypto in ("t", "true", "1", "yes", "y"):
        crypto = True
    elif crypto in ("f", "false", "0", "no", "n"):
        crypto = False
    else:
        raise ValueError("Invalid boolean value")

    start = input("Start date? (YYYY-MM-DD): ")
    end = input("End date? (YYYY-MM-DD): ")
    start_date = datetime.datetime.strptime(start, "%Y-%m-%d").date()
    end_date = datetime.datetime.strptime(end, "%Y-%m-%d").date()

    granularity = input("Data granularity? (MINUTE, HOUR, DAY): ").strip().upper()
    if granularity in ("M", "MIN", "MINUTE"):
        granularity = "MINUTE"
    elif granularity in ("H", "HR", "HOUR"):
        granularity = "HOUR"
    elif granularity in ("D", "DAY"):
        granularity = "DAY"
    else:
        raise ValueError("Invalid granularity")

    data = collector.collect(symbol, start_date, end_date, granularity)
    CSVdatabase(source, save_loc).save(symbol, data, granularity)

def plot(data_file, orders_path):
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

def main():
    parser = argparse.ArgumentParser(description="Boatwright Command Line Client")
    
    subparsers = parser.add_subparsers(dest="command")

    # Subparser for collecting historical data
    parser_collect = subparsers.add_parser("collect", help="Collect historical data")
    parser_collect.add_argument("-loc", "--save_loc", default=None, help="directory to save data to")

    # # Subparser for running live execution
    # parser_backtest = subparsers.add_parser("live", help="Run live execution")
    # parser_backtest.add_argument("--strategy", required=True, help="Trading strategy")
    # parser_backtest.add_argument("--broker", required=True, help="Broker interface")
    # parser_backtest.add_argument("--debug", action="store_true", help="Enable debugging")

    # Subparser for plotting log data
    parser_plot = subparsers.add_parser("plot", help="Plot data from live execution log")
    parser_plot.add_argument("-df", "--data_file", default="./Logs/data.csv", help="Data log file")
    parser_plot.add_argument("-op", "--orders_path", default="./Logs/", help="Directory of order logs")

    args = parser.parse_args()

    if args.command == "collect":
        collect_historical_data(save_loc=args.save_loc)
    # elif args.command == "backtest":
    #     run_backtest(args.strategy, args.broker, args.debug)
    elif args.command == "plot":
        plot(data_file=args.data_file, orders_path=args.orders_path)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
