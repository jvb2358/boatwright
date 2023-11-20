from .PerformanceMetric import PerformanceMetric
from ..Backtest import Backtest

class ROI(PerformanceMetric):
    """
    Return On Investment (ROI)

    roi = final_aum - starting_aum
    """

    def __init__(self):
        super().__init__(label="ROI [$]")
    
    def calculate(self, backtest:Backtest):
        self.label = f"ROI [{backtest.strategy.broker.quote_symbol}]"
        final_aum = backtest.data["aum"].iloc[-1]
        roi = final_aum - backtest.strategy.broker.starting_aum
        return roi
