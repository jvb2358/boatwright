from .Strategy import Strategy
from .Brokers.BacktestBroker import BacktestBroker
from .Backtest import Backtest
from .Data.DatabaseInterface import DatabaseInterface
import numpy as np
from datetime import datetime
import itertools
import copy


class ParameterScan():
    """
    A parameter scan runs a set of backtests for each combination of the specified set of parameters

    :param strategy: strategy object.
    :param parameter_scan: dictionary of strategy parameters and the values to scan
    :param broker: broker object.
    :param start_date: start date for backtests
    :param end_date: end date for backtests
    :param interval: number of steps between bars 1 (in interval unit)
    :param interval_unit: i.e. min
    ::
        # example parameter scan dictionary:

        parameter_scan = {
            "fast_period": [10, 20, 30]},
            "slow_period": [50, 100, 150]},
        }

    **Methods**

    """

    def __init__(self, strategy:Strategy, parameter_scan:dict, broker:BacktestBroker, database_interface:DatabaseInterface, start_date:datetime, end_date:datetime, interval:int=1, interval_unit:str="min"):
        self.strategy = strategy
        self.parameter_scan = parameter_scan
        self.broker = broker
        self.database_interface = database_interface
        self.start_date = start_date
        self.end_date = end_date
        self.interval = interval
        self.interval_unit = interval_unit
    
    def generate_parameter_combinations(self):
        """
        uses parameter_scan like {"fast_period": [10,20,30], "slow_period":[50,100]}
        returns parameter combinations like [{"fast_period":10, "slow_period": 50}, {"fast_period":10, "slow_period": 100}, {"period":20, "slow_period": 50} ... ]
        """
        parameters = list(self.parameter_scan.keys())
        parameter_scans = list(self.parameter_scan.values())
        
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
    
    def make_backtests(self):
        parameter_scan = self.generate_parameter_combinations()
        self.backtests = []
        for params in parameter_scan:
            s = copy.deepcopy(self.strategy) # gotta make sure we arent just editing the same strategy object over and over

            # update strategy parameters
            for param_key, param_value in params.items():
                s.p[param_key] = param_value
            
            s.prerequisite_data_length = s.calc_prerequisite_data_length()

            # retrieve data (note that prequsite data length changes with different parameters)
            d = self.database_interface.load(symbol=s.base_symbol, start=self.start_date, end=self.end_date, prerequisite_data_length=s.prerequisite_data_length, interval=1, interval_unit="min")
            b = Backtest(broker=self.broker, strategy=s, data=d)
            self.backtests.append(b)
            