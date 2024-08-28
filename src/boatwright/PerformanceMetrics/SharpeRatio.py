import logging
from .PerformanceMetric import PerformanceMetric
from ..Backtest import Backtest
import numpy as np

strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
class SharpeRatio(PerformanceMetric):
    """
    Sharpe Ratio = (Return Rates - Risk Free Rate) / std(Return Rates - Risk Free Rate)
    Annualized Sharpe Ratio = sharpe * sqrt(number of periods per year) 

    .. note:
        The Sharpe ratio is typically applied for an annual term of daily data.
        Be sure to adjust risk_free_rate and increments_per_year appropriately.
    """

    def __init__(self):
        super().__init__(label="Sharpe Ratio")
    
    def calculate(self, backtest:Backtest, risk_free_rate:float=0, increments_per_year:float=1):
        """
        :param backtest: input backtest
        :param risk_free_rate: reference risk free rate of return, in percent, on each increment in the backtest. e.g. .15% per day, or .01% per minute
        :param increments_per_year: e.g. 365 for daily crypto data, or 252 for daily stock data (aproximate number of trading days per year)
        """
        percent_change = 100 * backtest.data["aum"].pct_change(1)
        excess_returns = percent_change - risk_free_rate
        sharpe = excess_returns.mean() / excess_returns.std()
        annualized_sharpe = sharpe * np.sqrt(increments_per_year)
        strudel.info('Method "calculate" returns "annualized_sharpe"')
        return annualized_sharpe
