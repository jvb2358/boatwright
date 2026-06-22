import pandas as pd

from boatwright.PerformanceMetrics import CalmerRatio, MaxDrawdown, PercentProfit, ROI, SharpeRatio


class _BacktestStub:
    def __init__(self, aum_series):
        self.data = pd.DataFrame({"aum": aum_series})

        class _Broker:
            starting_aum = 10000
            quote_symbol = "USD"

        class _Strategy:
            broker = _Broker()

        self.strategy = _Strategy()


def test_roi_and_percent_profit_calculate_expected_values():
    backtest = _BacktestStub([10000, 11000, 12000])

    assert ROI().calculate(backtest) == 2000
    assert PercentProfit().calculate(backtest) == 20


def test_max_drawdown_returns_negative_percent():
    backtest = _BacktestStub([10000, 12000, 9000, 13000])
    result = MaxDrawdown().calculate(backtest)

    assert result < 0


def test_sharpe_and_calmar_return_numeric_values():
    backtest = _BacktestStub([10000, 10200, 10100, 10400, 10800])

    sharpe = SharpeRatio().calculate(backtest, risk_free_rate=0, increments_per_year=365)
    calmar = CalmerRatio().calculate(backtest, increments_per_year=365)

    assert sharpe == sharpe  # not NaN
    assert calmar == calmar  # not NaN
