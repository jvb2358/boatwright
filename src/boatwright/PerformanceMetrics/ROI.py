import logging
from .PerformanceMetric import PerformanceMetric
from ..Backtest import Backtest

strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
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
        strudel.info('Method "calculate" returns "roi"')
        return roi
