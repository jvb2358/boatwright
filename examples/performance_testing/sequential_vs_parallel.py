import boatwright
from boatwright.Optimizations import generate_parameter_combinations, ParameterScan
from boatwright.PerformanceMetrics import PercentProfit
from boatwright.BacktestExecutors import ParallelExecutor, SequentialExecutor
from MACD import MACD
from datetime import datetime
import time

if __name__ == '__main__':
    br =  boatwright.Brokers.BacktestBroker(taker_fee=0.4, maker_fee=0.6, slippage=0, quote_symbol="USD")
    s = MACD(fast_period=1, slow_period=2, broker=br, symbol="BTC")
    start = datetime(year=2023, month=10, day=1, hour=0, minute=0)
    end = datetime(year=2023, month=11, day=1, hour=0, minute=0)
    db = boatwright.Data.CSVdatabase(source="COINBASE")
    data = db.load(symbol=s.symbol, start=start, end=end, granularity=1, granularity_unit="MINUTE") 

    scan = {
        "fast_period": [25,50,75,100,125],
        "slow_period": [100,150,200,250,300]
    }
    parameters_sets = generate_parameter_combinations(scan)
    parameters_sets = [p for p in parameters_sets if (p["fast_period"] < p["slow_period"])]
    loss_function = lambda b: -PercentProfit().calculate(b)

    param_scan_seq = ParameterScan(strategy=s, loss_function=loss_function, scan=parameters_sets, data=data, executor=SequentialExecutor())
    param_scan_par = ParameterScan(strategy=s, loss_function=loss_function, scan=parameters_sets, data=data, executor=ParallelExecutor(n_procs=3))

    seq_start = time.time()
    param_scan_seq.make_backtests()
    optimal_strategy = param_scan_seq.run(verbose=True)
    seq_runtime = time.time() - seq_start

    par_start = time.time()
    param_scan_par.make_backtests()
    optimal_strategy = param_scan_par.run(verbose=True)
    par_runtime = time.time() - par_start

    backtest_lengths = sum([len(bt.data) for bt in param_scan_par.backtests]) / len(param_scan_par.backtests)

    print(f"number of backtests: {len(parameters_sets)}")
    print(f"length of backtest: {backtest_lengths}")
    print(f"sequential runtime: {seq_runtime} s")
    print(f"parallel runtime: {par_runtime} s")

