from boatwright.Backtest import Backtest


def test_backtest_calculate_signals_adds_columns(strategy, sample_ohlcv_data, broker):
    backtest = Backtest(strategy=strategy, data=sample_ohlcv_data.copy(), broker=broker)
    backtest.calculate_signals()

    assert "signal" in backtest.data.columns
    assert len(backtest.data) == len(sample_ohlcv_data) - strategy.calc_prerequisite_data_length()


def test_backtest_run_populates_equity_columns_and_runtime(strategy, sample_ohlcv_data, broker):
    backtest = Backtest(strategy=strategy, data=sample_ohlcv_data.copy(), broker=broker)
    backtest.run(verbose=False)

    assert "aum" in backtest.data.columns
    assert "quote_amount" in backtest.data.columns
    assert "base_amount" in backtest.data.columns
    assert backtest.runtime >= 0


def test_backtest_run_with_skip_calculate_signals(strategy, sample_ohlcv_data, broker):
    data = strategy.calculate_signals(sample_ohlcv_data.copy())
    backtest = Backtest(strategy=strategy, data=data, broker=broker)
    backtest.run(skip_calculate_signals=True, verbose=False)

    assert "aum" in backtest.data.columns
    assert len(backtest.data) == len(sample_ohlcv_data)
