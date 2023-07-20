from abc import ABC, abstractmethod
from ..Backtest import Backtest

class PerformanceMetric(ABC):
    """
    parent class for backtest performance metrics i.e. ROI, sharpe and calmer ratios etc
    """

    def __init__(self, label:str):
        self.label = label
    
    @abstractmethod
    def calculate(self, backtest:Backtest):
        """
        calculates the peroformance metric for the given backtest
        """
        pass

