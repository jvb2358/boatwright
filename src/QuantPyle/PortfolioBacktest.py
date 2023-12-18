from .Strategy import Strategy
from .Backtest import Backtest
from .BacktestExecutors import SequentialExecutor, ParallelExecutor


class PortfolioBacktest():
    """
    takes several dataframes, presumably for a portfolio of assets,
    conducts backtest for each
    """

    def __init__(self, data_dict:dict, strategy_dict):
        self.data_dict = data_dict
        if not type(strategy_dict) in [Strategy, dict]:
            raise TypeError("strategy_dict must be a dictionary of strategies or a Strategy")
        if isinstance(strategy_dict, Strategy):
            # if just one strategy is passed, apply it to every asset
            strat_dict = {}
            for key in data_dict.keys():
                strat_dict[key] = strategy_dict
            strategy_dict = strat_dict
        self.strategy_dict = strategy_dict
    
    def divide_portfolio(self, split_dict:dict, starting_aum:float):
        """
        assigns a fractional portion of the starting_aum to each strategies broker
        """
        for key, strat in self.strategy_dict.items():
            strat.broker.starting_aum = split_dict[key] * starting_aum

    def run(self, executor=SequentialExecutor(), verbose=False):
        self.backtests = [Backtest(strategy=self.strategy_dict[key], data=self.data_dict[key]) for key in self.data_dict.keys()]
        executor.run(self.backtests, verbose=verbose)
