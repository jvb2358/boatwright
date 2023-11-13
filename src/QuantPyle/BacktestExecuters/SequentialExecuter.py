from .BacktestExecuter import BacktestExecuter
import time
import numpy as np
import datetime

class SequentialExecuter(BacktestExecuter):
    """
    executes backtests one by one.
    """
    def __init__(self):
        super().__init__()
    
    def run(self, backtests:list, verbose=False):
        i = 0
        times = []
        avg_time = 0
        for bt in backtests:
            i += 1
            if verbose: 
                avg = str(datetime.timedelta(seconds=avg_time))
                eta = str(datetime.timedelta(seconds=avg_time*(len(backtests)-i)))
                print(f"backtest {i} of {len(backtests)}, avg(time/backtest)={avg}, ETA={eta} [hr:min:sec]", end="    \r")
            start_time = time.time()
            bt.run()
            run_time = time.time() - start_time
            times.append(run_time)
            avg_time = np.mean(times)
        if verbose: print("\n")
        