from BacktestExecuter import BacktestExecuter

class ParrallelExecuter(BacktestExecuter):
    """
    executes backtests in parrallel
    """
    def __init__(self, n_procs=1):
        super().__init__()
        self.n_procs = n_procs
    
    def run(self, backtests:list):
        # damn. you probably thought this was already written huh. 
        pass
        