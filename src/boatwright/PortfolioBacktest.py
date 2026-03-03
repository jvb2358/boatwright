from .Strategy import Strategy
from .Backtest import Backtest
from .Brokers import BacktestBroker
from .BacktestExecutors import *
from copy import deepcopy


class PortfolioBacktest():
    """
    takes several dataframes, presumably for a portfolio of assets,
    conducts backtest for each

    :param data_dict: dictionary with keys of asset symbols (e.g. "AAPL" or "BTC") and items of candle bar data as pd.DataFrames
    :param strategy_dict: either a dictionary with keys of asset symbols, and items of distinct boatwright.Strategies, or a boatwright.Strategy which is then applied to all assets
    :param broker: boatwright.Brokers.BacktestBroker
    """

    def __init__(self, data_dict:dict, strategy_dict, broker:BacktestBroker, debug:bool=False):
        self.data_dict = data_dict
        self.debug = debug
        if not (isinstance(strategy_dict, dict) or isinstance(strategy_dict, Strategy)):
            raise TypeError("strategy_dict must be a dictionary of strategies or a Strategy")
        if isinstance(strategy_dict, Strategy):
            # if just one strategy is passed, apply it to every asset
            strat_dict = {}
            for key in data_dict.keys():
                strat_dict[key] = deepcopy(strategy_dict)
                strat_dict[key].symbol = key
            strategy_dict = strat_dict
        assert(strategy_dict.keys() == self.data_dict.keys()),"strategy_dict and data_dict must have the same keys"
        self.strategy_dict = strategy_dict
        self.broker = broker
    
    def divide_portfolio(self, split_dict:dict):
        """
        assigns a fractional portion of the starting_aum to each asset

        :param split_dict: dictionary with asset symbols as keys and items of type float indicating the fraction of starting_aum to be assigned
        :return: None
        """
        self.split_dict = split_dict
        assert(sum(list(split_dict.values())) <= 1),"sum(split_dict.values) must be <= 1"
        assert(split_dict.keys() == self.data_dict.keys()),"split_dict must have the same keys as data_dict"

        for s, f in split_dict.items():
            self.broker.set_asset_allocation(s, f)
            # self.broker.assets[s] = {"qty": 0, "allocated_cash": f * self.broker.starting_aum, "open":0, "high":0, "low":0, "close":0, "volume":0, "time":None}

    def run(self, executor:BacktestExecutor=SequentialExecutor(), verbose:bool=False):
        """
        runs the backtests

        :param executor: handles running the backtests
        :verbose: boolean toggle to print backtest progress bars to terminal 
        :return: None
        """
        self.backtests = [Backtest(strategy=self.strategy_dict[key], data=self.data_dict[key], broker=self.broker, allocated_frac=self.split_dict[key], debug=self.debug) for key in self.data_dict.keys()]
        executor.run(self.backtests, verbose=verbose)
