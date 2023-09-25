from abc import ABC, abstractmethod
from ..Backtest import Backtest

class PerformanceMetric(ABC):
    """
    parent class for backtest performance metrics e.g. ROI, sharpe, calmer ratio etc
    """

    def __init__(self, label:str):
        self.label = label
    
    @abstractmethod
    def calculate(self, backtest:Backtest):
        """
        calculates the peroformance metric for the given backtest
        """
        pass

