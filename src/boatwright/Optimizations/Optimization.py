import logging
from abc import ABC, abstractmethod
import itertools
from ..Strategy import Strategy
from ..Brokers import BacktestBroker
from ..BacktestExecutors import BacktestExecutor, SequentialExecutor
import pandas as pd

strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
class Optimization(ABC):
    """
    Optimizations here are considered to be any routine which systematicly runs backtests searching for better performing strategy parameters by means of a loss function

    :param strategy: the strategy being optimized
    :param loss_function: a method taking a backtest which is minimized by the optimization, e.g. f_loss = -ROI(backtest) would maximize profit
    :param broker: broker object.
    :param data: candle stick data to conduct backtests on
    :param executer: handles the running of all the backtests
    :ivar backtests: (:class:`list`) the list of backtests each optimization generates as it runs

    **Methods**
    """

    def __init__(self, strategy_class:Strategy, symbol:str, broker:BacktestBroker, loss_function, data:pd.DataFrame, executer:BacktestExecutor=SequentialExecutor()):
        self.strategy_class = strategy_class
        self.symbol = symbol
        self.broker = broker
        self.loss_function = loss_function
        self.data = data
        self.executer = executer
    
    @abstractmethod
    def run(self, verbose:bool=False):
        """
        runs backtests using the backtest executer

        :param verbose: boolean toggle for printing progress to the terminal
        :return: (:class:`Strategy`) The strategy which minimizes self.loss_function
        """
        pass
    
    @abstractmethod
    def calc_prerequisite_data_length(self):
        """
        calculates the largest possible prerequiste data length possible for the strategy and parameter space
        """
        pass


def generate_parameter_combinations(parameter_values:dict):
    """
    :param parameter_values: like {"fast_period": [10,20,30], "slow_period":[50,100]}
    :return: list of parameter combinations like [{"fast_period":10, "slow_period": 50}, {"fast_period":10, "slow_period": 100}, {"period":20, "slow_period": 50} ... ]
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
    strudel.info('Method "generate_parameter_combinations" returns "parameter_combinations"')
    return parameter_combinations
