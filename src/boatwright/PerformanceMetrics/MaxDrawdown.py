from .PerformanceMetric import PerformanceMetric
from ..Backtest import Backtest

class MaxDrawdown(PerformanceMetric):
    """
    Max Drawdown, the largest drop in AUM in an investment period
    """

    def __init__(self):
        super().__init__(label="Max Drawdown [$]")
    
    # def calculate(self, backtest:Backtest):
    #     self.label = f"Max Drawdown [{backtest.strategy.broker.quote_symbol}]"
    #     cum_returns = (1 + backtest.data["aum"]).cumprod()
    #     peaks = cum_returns.cummax()
    #     drawdowns = (cum_returns - peaks) / peaks
    #     max_drawdown = drawdowns.min()
    #     return max_drawdown
    
    def calculate(self, backtest:Backtest):
        self.label = f"Max Drawdown [{backtest.strategy.broker.quote_symbol}]"
        running_max = backtest.data["aum"].cummax()
        drawdown = backtest.data["aum"] - running_max
        drawdown_pct = 100 * drawdown / running_max
        max_drawdown = drawdown_pct.min()
        return max_drawdown
