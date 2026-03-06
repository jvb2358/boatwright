from .PerformanceMetric import PerformanceMetric
from ..Backtest import Backtest
import numpy as np


class CalmerRatio(PerformanceMetric):
    """
    Calmar Ratio = Annualized Return / Maximum Drawdown

    The Calmar ratio relates the annualized rate of return to the worst
    peak-to-trough decline observed over the backtest period.  A higher
    value indicates better risk-adjusted performance.

    .. note::
        Maximum drawdown is expressed as a positive percentage (e.g. 20 for
        a 20% drawdown).  If the maximum drawdown is zero the method returns
        ``np.inf``.
    """

    def __init__(self):
        super().__init__(label="Calmar Ratio")

    def calculate(self, backtest: Backtest, increments_per_year: float = 365) -> float:
        """
        :param backtest: input backtest
        :param increments_per_year: number of bars per year used to annualise
            the return (e.g. 365 for daily crypto, 252 for daily equities,
            525_600 for 1-minute crypto).
        :return: Calmar ratio (annualized return / max drawdown).
        """
        aum = backtest.data["aum"].dropna()

        # --- annualised return -------------------------------------------
        n_bars = len(aum)
        total_return = (aum.iloc[-1] / aum.iloc[0]) - 1          # fractional
        annualized_return = (1 + total_return) ** (increments_per_year / n_bars) - 1
        annualized_return_pct = annualized_return * 100

        # --- maximum drawdown (positive percentage) -----------------------
        rolling_peak = aum.cummax()
        drawdown = (aum - rolling_peak) / rolling_peak * 100      # negative values
        max_drawdown = abs(drawdown.min())                         # positive scalar

        if max_drawdown == 0:
            return np.inf

        return annualized_return_pct / max_drawdown
