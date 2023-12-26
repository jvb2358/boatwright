from .Strategy import Strategy
from .Backtest import Backtest
from .BacktestExecutors import SequentialExecutor, ParallelExecutor
from copy import deepcopy


class PortfolioBacktest():
    """
    takes several dataframes, presumably for a portfolio of assets,
    conducts backtest for each

    :param data_dict: dictionary with keys of asset symbols (e.g. "AAPL" or "BTC") and items of candle bar data as pd.DataFrames
    :param strategy_dict: either a dictionary with keys of asset symbols, and items of distinct QuantPyle.Strategies, or a QuantPyle.Strategy which is then applied to all assets
    """

    def __init__(self, data_dict:dict, strategy_dict):
        self.data_dict = data_dict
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
    
    def divide_portfolio(self, split_dict:dict, starting_aum:float):
        """
        assigns a fractional portion of the starting_aum to each strategies broker

        :param split_dict: dictionary with asset symbols as keys and items of type float indicating the fraction of starting_aum to be assigned
        :param starting_aum: total starting value of the portfolio
        """
        assert(sum(list(split_dict.values())) <= 1),"sum(split_dict.values) must be <= 1"
        assert(split_dict.keys() == self.data_dict.keys()),"split_dict must have the same keys as data_dict"

        for key, strat in self.strategy_dict.items():
            strat.broker.starting_aum = split_dict[key] * starting_aum

    def run(self, executor=SequentialExecutor(), verbose=False):
        """
        runs the backtests
        """
        self.backtests = [Backtest(strategy=self.strategy_dict[key], data=self.data_dict[key]) for key in self.data_dict.keys()]
        executor.run(self.backtests, verbose=verbose)
