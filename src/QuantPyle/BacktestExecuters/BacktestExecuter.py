from abc import ABC, abstractmethod


class BacktestExecuter(ABC):
    """
    parent class for different methods to calculate multitple backtests, i.e. in parallel
    """
    def __init__(self):
        # uhhhh.... i dont think this needs anything???
        pass
    
    @abstractmethod
    def run(self, backtests:list):
        """
        run run run, as fast as you can, execute all the backtests as fast as you can.
        """
        pass