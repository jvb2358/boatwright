from .Strategy import Strategy
from .Brokers.BacktestBroker import BacktestBroker
from .Backtest import Backtest
from .BacktestExecuters.BacktestExecuter import BacktestExecuter
from .BacktestExecuters.SequentialExecuter import SequentialExecuter
import numpy as np
import pandas as pd
import itertools
import copy


def generate_parameter_combinations(parameter_values):
        """
        uses parameter_values like {"fast_period": [10,20,30], "slow_period":[50,100]}
        returns parameter combinations like [{"fast_period":10, "slow_period": 50}, {"fast_period":10, "slow_period": 100}, {"period":20, "slow_period": 50} ... ]
        """
        parameters = list(parameter_values.keys())
        parameter_scans = list(parameter_values.values())
        
        # generates list of combinations of the values
        combos = list(itertools.product(*parameter_scans))
        
        # generate a list of dictionaries for each parameter combination
        parameter_combinations = []
        for c in combos:
            params = {}
            for i in range(len(parameters)):
                params[parameters[i]] = c[i]
            parameter_combinations.append(params)
        return parameter_combinations


class ParameterScan():
    """
    A parameter scan runs a set of backtests for each combination of the specified set of parameters

    :param strategy: strategy object.
    :param parameter_scan: list of strategy parameters
    :param broker: broker object.
    :param data: candle stick data to conduct backtests on
    :param executer: handles the running of all the backtests
    ::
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

    def __init__(self, strategy:Strategy, scan:list, broker:BacktestBroker, data:pd.DataFrame, executer:BacktestExecuter=SequentialExecuter()):
        self.strategy = strategy
        self.scan = scan
        self.broker = broker
        self.data = data
        self.executer = executer
    
    def make_backtests(self):
        self.backtests = []
        for params in self.scan:
            # ensure we arent editing the same objects over and over:
            s = copy.deepcopy(self.strategy) 
            br = copy.deepcopy(self.broker)

            # update strategy parameters
            for param_key, param_value in params.items():
                # common to use np.arange, or np.linspace... so offer some protection against these non json serializable datatypes
                if isinstance(param_value, np.integer): param_value = int(param_value)
                if isinstance(param_value, np.floating): param_value = float(param_value)
                if isinstance(param_value, np.ndarray): param_value = param_value.tolist()
                s.p[param_key] = param_value

            bt = Backtest(broker=br, strategy=s, data=self.data)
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
    
    def calc_prerequisite_data_length(self):
        # choose the largest prequisite data length in the parameter scan
        prereq_lengths = [bt.strategy.calc_prerequisite_data_length() for bt in self.backtests]
        return max(prereq_lengths)

            