from abc import ABC, abstractmethod


class BacktestExecutor(ABC):
    """
    parent class for different methods to calculate multitple backtests, i.e. in sequentially or parallel
    """
    def __init__(self):
        # uhhhh.... i dont think this needs anything???
        pass
    
    @abstractmethod
    def run(self, backtests:list):
        """
        run backtests
        """
        pass