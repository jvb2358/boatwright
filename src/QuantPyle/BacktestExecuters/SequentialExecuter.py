from .BacktestExecuter import BacktestExecuter
import json

class SequentialExecuter(BacktestExecuter):
    """
    executes backtests one by one. 
    """
    def __init__(self):
        super().__init__()
    
    def run(self, backtests:list, verbose=False):
        i = 0
        for bt in backtests:
            i += 1
            if verbose: print(f"backtest {i} of {len(backtests)}")
            bt.run()
        