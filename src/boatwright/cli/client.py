import argparse
import pandas as pd
import matplotlib.pyplot as plt

from .collect import collect_historical_data
from .plot_live_exec import plot_live_exec
from .web_activity_analysis import web_activity_analysis
from .backtest import run_backtest

import datetime
import os

def main():
    parser = argparse.ArgumentParser(description="Boatwright Command Line Client")
    
    subparsers = parser.add_subparsers(dest="command")

    # Subparser for collecting historical data
    parser_collect = subparsers.add_parser("collect", help="Collect historical data")
    parser_collect.add_argument("-loc", "--save_loc", default=None, help="directory to save data to, defaults to config DATA_DIR")
    parser_collect.add_argument("-src", "--source", default=None, help="data source to collect from, defaults to config DEFAULT_DATA_SOURCE")

    # # Subparser for running live execution
    # parser_backtest = subparsers.add_parser("live", help="Run live execution")
    # parser_backtest.add_argument("--strategy", required=True, help="Trading strategy")
    # parser_backtest.add_argument("--broker", required=True, help="Broker interface")
    # parser_backtest.add_argument("--debug", action="store_true", help="Enable debugging")

    # Subparser for plotting log data
    parser_plot = subparsers.add_parser("plot", help="Plot data from live execution log")
    parser_plot.add_argument("-df", "--data_file", default="./Logs/data.csv", help="Data log file")
    parser_plot.add_argument("-op", "--orders_path", default="./Logs/", help="Directory of order logs")

    # Subparser for web activity analysis
    parser_web = subparsers.add_parser("web_activity", help="Analyze web activity for a stock")
    parser_web.add_argument("ticker", type=str, help="Stock ticker symbol to analyze (e.g. AAPL, BTC/USD)")
    parser_web.add_argument("-sd", "--start_date", type=str, default=None, help="Start date for the analysis (YYYY-MM-DD)")
    parser_web.add_argument("-l", "--limit", type=int, default=1000, help="Maximum number of Reddit/AlpacaNews submissions to fetch")
    parser_web.add_argument("-v", "--verbose", action="store_true", help="Enable verbose output")

    # Subparser for executing a backtest 
    parser_backtest = subparsers.add_parser("backtest", help="Run a backtest")
    parser_backtest.add_argument("-f", "--strategy_file", type=str, required=True, help="Path to the trading strategy file")
    parser_backtest.add_argument("-d", "--data_source", type=str, default=None, help="Data source to collect from, defaults to config DEFAULT_DATA_SOURCE")

    args = parser.parse_args()

    if args.command == "collect":
        collect_historical_data(save_loc=args.save_loc)
    elif args.command == "web_activity":
        start_date = datetime.datetime.strptime(args.start_date, "%Y-%m-%d")
        web_activity_analysis(
            ticker=args.ticker,
            start_date=start_date,
            limit=args.limit,
            verbose=args.verbose
        )
    elif args.command == "plot":
        plot_live_exec(data_file=args.data_file, orders_path=args.orders_path)
    elif args.command == "backtest":
        run_backtest(strategy_file=args.strategy_file, data_source=args.data_source)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
