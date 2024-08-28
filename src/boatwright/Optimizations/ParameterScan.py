import logging
from ..Strategy import Strategy
from ..Backtest import Backtest
from ..Brokers import BacktestBroker
from .Optimization import Optimization
from ..BacktestExecutors import BacktestExecutor, SequentialExecutor
import numpy as np
import pandas as pd
import copy


strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
class ParameterScan(Optimization):
    """
    A parameter scan runs a set of backtests for each combination of the specified set of parameters

    :param strategy: strategy
    :param symbol: e.g. "BTC" or "APPL"
    :param broker: broker
    :param data: OHLCV data to conduct backtests
    :param executer: handles running the backtests
    :param scan: list of strategy parameters 
    .. Note::
        example scan list:
        ::
            [
                {"fast_period": 10, "slow_period": 20},
                {"fast_period": 10, "slow_period": 30},
                {"fast_period": 15, "slow_period": 20},
                ...
            ]

            
    **Methods**

    """

    def __init__(self, strategy_class:Strategy, symbol:str, broker:BacktestBroker, loss_function, scan:list, data:pd.DataFrame, executor:BacktestExecutor=SequentialExecutor()):
        super().__init__(strategy_class, symbol, broker, loss_function, data, executor)
        self.scan = scan
        self.data = data
        self.executor = executor
    
    def make_backtests(self):
        """
        Generates a list of backtests (self.backtests) each with a different combination of parameters

        :return: None
        """
        self.backtests = []
        for params in self.scan:
            # ensure we arent editing the same objects over and over:
            # s = copy.deepcopy(self.strategy)

            # update strategy parameters
            for param_key, param_value in params.items():
                # common to use np.arange, or np.linspace... so offer some protection against these pesky non json serializable datatypes
                if isinstance(param_value, np.integer):
                    strudel.info(' Assign params[param_key]=int( param_value) because param_value is an instance of np.integer')
                    params[param_key] = int(param_value)
                if isinstance(param_value, np.floating):
                    strudel.info(' Assign params[param_key]=float( param_value) because param_value is an instance of np.floating')
                    params[param_key] = float(param_value)
                if isinstance(param_value, np.ndarray):
                    strudel.info(' Assign params[param_key]=param_value.tolist() because param_value is an instance of np.ndarray')
                    params[param_key] = param_value.tolist()
            s = self.strategy_class(symbol=self.symbol, **params)
            bt = Backtest(strategy=s, data=self.data, broker=self.broker)
            self.backtests.append(bt)
        if self.data is not None:
            strudel.info(' Call self.set_backtests_data( self.data) because self.data is not None')
            self.set_backtests_data(self.data)
    
    def set_backtests_data(self, data:dict=None):
        """
        For each backtest trim excess data from the start, such that each backtest is for the same date range

        :param data: OHLCV data for parameter scan
        """
        if data is not None:
            strudel.info(' Assign self.data=data because data is not None')
            self.data = data
        
        prereq_lengths = [bt.strategy.calc_prerequisite_data_length() for bt in self.backtests]
        start_dex = max(prereq_lengths)
        for bt in self.backtests:
            d = copy.deepcopy(self.data)
            d.drop(index=range(start_dex - bt.strategy.calc_prerequisite_data_length()), inplace=True)
            d.reset_index(drop=True, inplace=True)
            bt.data = d
    
    def run(self, verbose=False):
        """
        runs backtests using the executer

        :param verbose: boolean toggle for printing progress bar to terminal
        :return: (:class:`Strategy`) The strategy which minimizes self.loss_function
        """
        self.set_backtests_data()
        self.backtests = self.executor.run(self.backtests, verbose=verbose)
        losses = [self.loss_function(b) for b in self.backtests]
        min_dex = np.argmin(losses)
        return self.backtests[min_dex].strategy
    
    def calc_prerequisite_data_length(self):
        """
        finds prerequisite data scan for the ParameterScan by calling :meth:`calc_prerequisite_data_length()` for on each strategy

        :return: (:class:`int`) prerequisite data length
        """
        # choose the largest prequisite data length in the parameter scan
        prereq_lengths = [bt.strategy.calc_prerequisite_data_length() for bt in self.backtests]
        strudel.info('Return max( prereq_lengths)')
        return max(prereq_lengths)
