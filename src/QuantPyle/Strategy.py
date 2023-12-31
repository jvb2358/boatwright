from .Brokers.Broker import Broker
import pandas as pd
from abc import ABC, abstractmethod


class Strategy(ABC):
    """
    Strategies systematically place and manage orders with the broker.
    This parent class imposes the methods necessary for the rest of package to run backtests and live execution instances.

    :param symbol: symbol being to be traded by the strategy, e.g. "AAPL" or "BTC"
    :param strategy_id: optional strategy ID, defaults to the class name
    :ivar broker: upon the initialization of a :class:`Backtest` or :class:`LiveExecution` instance a :class:`Broker` is attributed to the strategy which it can place orders to and query

    """

    def __init__(self, symbol:str, strategy_id=None):
        self.p = {} 
        self.symbol = symbol
        if strategy_id is None: self.strategy_id = self.__class__.__name__
        else: self.strategy_id = strategy_id
    
    @abstractmethod
    def calc_prerequisite_data_length(self):
        """
        :return: length of dataframe required to generate all signals in :meth:`calculate_signals`
        :rtype: int
        """
        pass

    @abstractmethod
    def calculate_signals(self, data:pd.DataFrame):
        """
        takes a dataframe and returns an updated dataframe with additional columns for any technical inidcator signals required for the strategy

        :param data: pandas dataframe with columns [datetime, open, high, low, close, volume]
        :return: dataframe with additional columns of technical indicators
        :rtype: pd.DataFrame
        """
        pass
    
    @abstractmethod
    def step(self, row):
        """
        actions to taken on each 'bar' of data in a :class:`Backtest` or :class:`LiveExecution` instance. 
        e.g. check buy/sell triggers and create or check orders accordingly.

        :param row: one row of the pd.Dataframe calculated by :meth:`calculate_signals`
        :return: None

        .. note:: 
            logic should only be applied to the passed row, and not self.dataframe. 
            avoid accessing other rows such as self.df.iloc[i-10]; rather in 'calculate signals' calculate another pd.Series of the delayed data
        """
        pass

    @abstractmethod
    def plot_info(self):
        """
        This optional method is called by :meth:`Visualization.plot_backtest()` for instruction on how to plot signals. 
        :return: dictionary of information specifying how technical indicators should be plotted.
        :rtype: dict

        .. note::
            See Examples.Strategy and Examples.Backtest for an example of how the dict should be structured
        """

        return None
    