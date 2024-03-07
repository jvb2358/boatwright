from ..Strategy import Strategy
from ..Backtest import Backtest
from ..Brokers.BacktestBroker import BacktestBroker
from .plot_backtest import plot_backtest
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import datetime as dt
import pandas as pd


def live_exec_intermittant_visualization(data_file:str, strategy:Strategy=None, figsize=(6.5,3)):
    """
    construct and plot a backtest using the provided data and strategy

    :param data_file: .csv type file, presumably generated with LiveExecutionLogger()
    :param strategy: 
    """

    data = pd.read_csv(data_file)
    backtest = Backtest(strategy=strategy, data=data, broker=BacktestBroker())
    plot_backtest(backtest)