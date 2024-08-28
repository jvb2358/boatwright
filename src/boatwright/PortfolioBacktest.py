import logging
from .Strategy import Strategy
from .Backtest import Backtest
from .Brokers import BacktestBroker
from .BacktestExecutors import *
from copy import deepcopy


strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
class PortfolioBacktest():
    """
    takes several dataframes, presumably for a portfolio of assets,
    conducts backtest for each

    :param data_dict: dictionary with keys of asset symbols (e.g. "AAPL" or "BTC") and items of candle bar data as pd.DataFrames
    :param strategy_dict: either a dictionary with keys of asset symbols, and items of distinct boatwright.Strategies, or a boatwright.Strategy which is then applied to all assets
    :param broker_dict: either a dictionary with keys of asset symbols, and items of distinct boatwright.Brokers.BacktestBrokers, or a boatwright.Brokers.BacktestBroker which is then applied to all assets
    """

    def __init__(self, data_dict:dict, strategy_dict, broker_dict):
        self.data_dict = data_dict
        if not (isinstance(strategy_dict, dict) or isinstance(strategy_dict, Strategy)):
            strudel.error(' Raise TypeError( "strategy_dict must be a dictionary of strategies or a Strategy") because Condition: not (strategy_dict is an instance of dict BoolOp strategy_dict is an instance of Strategy)')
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

        if not (isinstance(broker_dict, dict) or isinstance(broker_dict, BacktestBroker)):
            strudel.error(' Raise TypeError( "broker_dict must be a dictionary of strategies or a BacktestBroker") because Condition: not (broker_dict is an instance of dict BoolOp broker_dict is an instance of BacktestBroker)')
            raise TypeError("broker_dict must be a dictionary of strategies or a BacktestBroker")
        if isinstance(broker_dict, BacktestBroker):
            # if just one broker is passed, apply it to every broker
            brok_dict = {}
            for key in data_dict.keys():
                brok_dict[key] = deepcopy(broker_dict)
            broker_dict = brok_dict
        assert(broker_dict.keys() == self.data_dict.keys()),"broker_dict and data_dict must have the same keys"
        self.broker_dict = broker_dict
    
    def divide_portfolio(self, split_dict:dict, starting_aum:float):
        """
        assigns a fractional portion of the starting_aum to each strategies broker

        :param split_dict: dictionary with asset symbols as keys and items of type float indicating the fraction of starting_aum to be assigned
        :param starting_aum: total starting value of the portfolio
        :return: None
        """
        assert(sum(list(split_dict.values())) <= 1),"sum(split_dict.values) must be <= 1"
        assert(split_dict.keys() == self.data_dict.keys()),"split_dict must have the same keys as data_dict"

        for key, broker in self.broker_dict.items():
            broker.starting_aum = split_dict[key] * starting_aum

    def run(self, executor:BacktestExecutor=SequentialExecutor(), verbose:bool=False):
        """
        runs the backtests

        :param executor: handles running the backtests
        :verbose: boolean toggle to print backtest progress bars to terminal 
        :return: None
        """
        self.backtests = [Backtest(strategy=self.strategy_dict[key], data=self.data_dict[key], broker=self.broker_dict[key]) for key in self.data_dict.keys()]
        executor.run(self.backtests, verbose=verbose)
