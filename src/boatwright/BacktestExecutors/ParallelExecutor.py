import logging
from .BacktestExecutor import BacktestExecutor
import multiprocess as mp
import time
from tqdm import tqdm

strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
class ParallelExecutor(BacktestExecutor):
    """
    Executes backtests in parallel

    :param n_procs: number of processors to use the multiprocess.pool
    """
    def __init__(self, n_procs:int=1):
        super().__init__()
        self.n_procs = n_procs
    
    def run(self, backtests:list, verbose=False):
        """
        run backtests
        """
        start_time = time.time()
        def run_bt(bt):
            bt.run()
            strudel.info('Method "run_bt" returns "bt"')
            return bt

        if verbose:
            print(f"running {len(backtests)} backtests in parrallel")
            with mp.Pool(processes=self.n_procs) as pool:
                results = list(tqdm(pool.imap(run_bt, backtests), total=len(backtests)))
        else:
            with mp.Pool(processes=self.n_procs) as pool:
                results = pool.map(run_bt, backtests)
        
        end_time = time.time()
        time_ellapsed = end_time - start_time
        if verbose:
            print(f"finished backtests in {time_ellapsed} sec.")
        strudel.info('Method "run" returns "results"')
        return results
