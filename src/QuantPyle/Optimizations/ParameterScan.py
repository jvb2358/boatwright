from ..Strategy import Strategy
from ..Backtest import Backtest
from .Optimization import Optimization
from ..BacktestExecuters.BacktestExecuter import BacktestExecuter
from ..BacktestExecuters.SequentialExecuter import SequentialExecuter
import numpy as np
import pandas as pd

import copy


class ParameterScan(Optimization):
    """
    A parameter scan runs a set of backtests for each combination of the specified set of parameters

    :param strategy: strategy object.
    :param parameter_scan: list of strategy parameters
    :param broker: broker object.
    :param data: candle stick data to conduct backtests on
    :param executer: handles the running of all the backtests
    
    .. note::
        # example parameter_scan list:

        [{
            "fast_period": 10},
            "slow_period": 20},
        },
        {
            "fast_period": 10},
            "slow_period": 30},
        },
        {
            "fast_period": 15},
            "slow_period": 20},
        },
        ...
        ]

    **Methods**

    """

    def __init__(self, strategy:Strategy, loss_function, scan:list, data:pd.DataFrame, executer:BacktestExecuter=SequentialExecuter()):
        super().__init__(strategy, loss_function, data, executer)
        self.strategy = strategy
        self.scan = scan
        self.data = data
        self.executer = executer
    
    def make_backtests(self):
        self.backtests = []
        for params in self.scan:
            # ensure we arent editing the same objects over and over:
            s = copy.deepcopy(self.strategy)

            # update strategy parameters
            for param_key, param_value in params.items():
                # common to use np.arange, or np.linspace... so offer some protection against these non json serializable datatypes
                if isinstance(param_value, np.integer): param_value = int(param_value)
                if isinstance(param_value, np.floating): param_value = float(param_value)
                if isinstance(param_value, np.ndarray): param_value = param_value.tolist()
                s.p[param_key] = param_value

            bt = Backtest(strategy=s, data=self.data)
            self.backtests.append(bt)
    
    def set_backtests_data(self, data=None):
        if data is not None: self.data = data
        # for each backtest trim excess data from the start, such that each backtest is for the same date range
        prereq_lengths = [bt.strategy.calc_prerequisite_data_length() for bt in self.backtests]
        start_dex = max(prereq_lengths)
        for bt in self.backtests:
            d = copy.deepcopy(self.data)
            d.drop(index=range(start_dex - bt.strategy.calc_prerequisite_data_length()), inplace=True)
            d.reset_index(drop=True, inplace=True)
            bt.data = d
    
    def run(self, verbose=False):
        """
        runs backtests using the backtest executer
        """
        self.executer.run(self.backtests, verbose=verbose)
        losses = [self.loss_function(b) for b in self.backtests]
        min_dex = np.argmin(losses)
        return self.backtests[min_dex].strategy
    
    def calc_prerequisite_data_length(self):
        # choose the largest prequisite data length in the parameter scan
        prereq_lengths = [bt.strategy.calc_prerequisite_data_length() for bt in self.backtests]
        return max(prereq_lengths)

            