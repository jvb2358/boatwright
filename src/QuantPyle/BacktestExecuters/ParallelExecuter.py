from .BacktestExecuter import BacktestExecuter
import multiprocessing
import time

class ParallelExecuter(BacktestExecuter):
    """
    executes backtests in parrallel
    """
    def __init__(self, n_procs=1):
        super().__init__()
        self.n_procs = n_procs
    
    def run(self, backtests:list, verbose=False):
        start_time = time.time()
        i = 0
        if verbose: 
            print("begin running backtests in parallel \n")
            print(f"completed {i} of {len(backtests)}", end="\r")
        
        def callback(x):
            i += 1
            print(f"completed {i} of {len(backtests)}", end="\r")
            
        with multiprocessing.Pool(processes=self.n_procs) as pool:
            pool.map_async(lambda bt: bt.run(), backtests, callback=callback)
            pool.close()
            pool.join()
        
        end_time = time.time()
        time_ellapsed = end_time - start_time
        if verbose: print(f"\nfinished backtests in {time_ellapsed} sec.")

        
        




def process_task(task):
    # Simulate some time-consuming task
    time.sleep(2)
    return task

def track_tasks_done(result):
    global tasks_done
    tasks_done += 1
    print(f"Task {tasks_done} completed.")
    