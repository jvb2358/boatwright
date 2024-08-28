import logging
from .BacktestExecutor import BacktestExecutor
import time
import numpy as np
import datetime
from tqdm import tqdm

strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
class SequentialExecutor(BacktestExecutor):
    """
    Executes backtests one at a time
    """
    def __init__(self):
        super().__init__()

    def run(self, backtests:list, verbose=False):
        """
        runs backtests

        :param backtests: list of backtests to be run
        :param verbose: boolean option for printing progress bar
        """
        start_time = time.time()
        if verbose:
            print(f"running {len(backtests)} backtests")
            for bt in tqdm(backtests):
                bt.run()
        else:
            for bt in backtests:
                bt.run()
        
        end_time = time.time()
        time_ellapsed = end_time - start_time
        if verbose:
            print(f"finished backtests in {time_ellapsed} sec.")
        strudel.info('Method "run" returns "backtests"')
        return backtests
        