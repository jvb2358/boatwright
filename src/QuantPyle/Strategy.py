from .Brokers.Broker import Broker
# from decimal import *
import pandas as pd
# import numpy as np
# import itertools
from abc import ABC, abstractmethod
# from scipy.signal import argrelextrema


class Strategy(ABC):
    """
    Strategies systematically place and manage orders with the broker.
    This parent class imposes the methods necessary for the rest of package to run backtests and live execution instances.

    :param symbol: symbol being to be traded by the strategy, e.g. "AAPL" or "BTC"
    :param broker: broker object which orders will be placed with, e.g. :class:`.Brokers.BacktestBroker` for backtests or a broker API interface for live execution
    :param strategy_id: optional strategy ID, defaults to the class name

    """

    def __init__(self, symbol:str, broker:Broker, strategy_id=None):
        self.p = {} 
        self.symbol = symbol
        self.broker = broker
        if strategy_id is None: self.strategy_id = self.__class__.__name__
        else: self.strategy_id = strategy_id
    
    @abstractmethod
    def calc_prerequisite_data_length(self):
        """
        calculates the prerequiste data length required to generate all signals
        """
        pass

    @abstractmethod
    def calculate_signals(self, data:pd.DataFrame):
        """
        takes a dataframe and returns an updated dataframe with additional columns for any technical inidcator signals required for the strategy

        :param data: dataframe of timestamp open high low close volume 
        """
        pass
    
    @abstractmethod
    def step(self, row):
        """
        actions to take on each 'bar' of data in a backtest or live exection instance. 
        e.g. check buy/sell triggers and create or check orders accordingly.

        :param row: one row of the pd.Dataframe (self.df) which can be interacted with as a dictionary

        .. note:: 
            logic should only be applied to the passed row, and not self.dataframe. 
            avoid accessing other rows such as self.df.iloc[i-10]; rather in 'calculate signals' calculate another pd.Series of the delayed data
        """
        pass

    @abstractmethod
    def plot_info(self):
        """
        returns a dictionary of information specifying how technical indicators should be plotted.
        """
        return None
    