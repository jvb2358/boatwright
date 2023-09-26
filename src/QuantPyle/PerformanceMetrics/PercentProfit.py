from .PerformanceMetric import PerformanceMetric
from ..Backtest import Backtest

class PercentProfit(PerformanceMetric):
    """
    percent profit of the backtest
    """

    def __init__(self):
        super().__init__(label="Percent Profit [%]")
    
    def calculate(self, backtest:Backtest):
        """
        percent profit = 100 * (final_aum - starting_aum) / starting_aum
        """
        final_aum = backtest.data["aum"].iloc[-1]
        profit = final_aum - backtest.strategy.broker.starting_aum
        return 100 * profit / backtest.strategy.broker.starting_aum

