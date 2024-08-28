import logging
from .Strategy import Strategy
from .Optimizations import Optimization
import pandas as pd
import copy

strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
class ActiveOptimization(Strategy):
    """
    Every "opt_period" number of bars, run an optimization to determine the new optimal strategy parameters

    :param strategy: A strategy
    :param optimization: A optimization
    :param opt_period: how often the optimization should be run, in number of bars / steps
    :param opt_length: the amount of the most recent data to use for the optimization
    :param verbose: (optional) boolean toggle for printing each optimization progress to terminal, defaults to False
    :param debug: (optional) boolean toggle for printing debugging information to terminal, defaults to False

    """
    def __init__(self, strategy:Strategy, optimization:Optimization, opt_period:int, opt_length:int, debug:bool=False, verbose:bool=False):
        super().__init__(strategy.symbol, "Actively Optimized:"+strategy.strategy_id)
        self.strategy = strategy
        self.optimization = optimization
        self.opt_period = opt_period # number of bars between each optimization
        self.opt_length = opt_length # number of bars of backdata to use in the optimization
        self.debug = debug
        self.verbose = verbose
        self.datetime_of_las_opt = None
    
    def calc_prerequisite_data_length(self):
        """
        :return: (:class:`int`) length of dataframe required to generate all signals in :meth:`calculate_signals`
        """
        return self.optimization.calc_prerequisite_data_length() + self.opt_length
    
    def optimize(self, index:int):
        """
        run the optimization using data taken with repect to the given index

        :param index: the current index in either the Backtest or LiveExecution
        :return: (:class:`dict`) the optimal strategy parameters
        """
        if self.debug:
            print("ActiveOptimization.optimize()")
        if self.verbose:
            print(f"optimizing, current date: {str(self.df.at[index, 'datetime'])}")

        # get the recent data to use for the optimization
        length = self.opt_length + self.optimization.calc_prerequisite_data_length()
        opt_data = self.df[["datetime", "open", "high", "low", "close", "volume"]].iloc[(index-length):index]
        opt_data.reset_index(drop=True, inplace=True)
        if self.debug:
            print(opt_data)

        # run the parameter scan
        # in future updates, this will be "optimal_parameters = self.optimizer.run(opt_data)"
        self.optimization.data = opt_data
        optimal_strategy = self.optimization.run(verbose=self.verbose)
        return optimal_strategy.p

    def calculate_signals(self, data:pd.DataFrame):
        """
        calculates signals by calling :meth:`self.strategy.calculate_signals()` while also periodically optimizing the strategy on the most recent data

        :param data: pandas dataframe with columns [datetime, open, high, low, close, volume]
        :return: (:class:`pd.DataFrame`) dataframe with additional columns of technical indicators
        """
        self.df = data
        self.df["reoptimize"] = pd.Series([False] * len(self.df)) # just to keep track of when optimizations occur
        if self.datetime_of_las_opt is None:
            strudel.info(' Assign self.datetime_of_las_opt=self.df.at[tuple of length 2.] because self.datetime_of_las_opt is None')
            self.datetime_of_las_opt = self.df.at[0, 'datetime']

        # step_size for 1min data = 1, for 1hr data = 60, etc
        # step_size = self.df["timestamp"].iloc[1] - self.df["timestamp"].iloc[0]
        step_size = self.df.at[1, 'datetime'] - self.df.at[0, 'datetime']
        
        # start loop with enough data 'behind' to run first optimization
        i = self.calc_prerequisite_data_length()
        while i < len(self.df):
            if self.verbose:
                print( f"active opt calc signals step: {i} of {len(self.df)}")

            # optimize parameters when timestamp is a multiple of opt_period (should work for backtest and live execution)
            # if self.df["timestamp"].iloc[i] % (self.opt_period * step_size) == 0:
            #     optimal_parameters = self.optimize(i)
            #     self.strategy.p = optimal_parameters
            #     # self.df["reoptimize"].iloc[i] = True
            #     self.df.at[i, 'reoptimize'] = True

            if self.df.at[i, "datetime"] - self.datetime_of_las_opt >= self.opt_period * step_size:
                self.strategy.p = self.optimize(i)
                self.df.at[i, 'reoptimize'] = True
                self.datetime_of_las_opt = self.df.at[i, "datetime"]
            """
            NOTE: if a backtest or live execution starts at a timestamp which does not trigger an optimization, it will use whatever parameters are initialized in strategy
            but jon, why not just run an initial optimization? because then in live execution, where calc_signals gets called every step, ie every minute, an optimization would run
            """
            
            # generate data_slice
            slice_start = i - self.strategy.calc_prerequisite_data_length()
            slice_length = self.opt_period
            if i+slice_length >= len(self.df):
                strudel.info(' Assign slice_length=len( self.df) BinOp i({i}) because i({i}) BinOp slice_length({slice_length}) >= len( self.df)')
                slice_length = len(self.df) - i # protect against going beyond data length
            slice_end = i + slice_length
            data_slice = copy.deepcopy(self.df.iloc[slice_start:slice_end])
            data_slice.reset_index(drop=True, inplace=True)
            
            # calculate signals for this data slice
            data_slice = self.strategy.calculate_signals(data_slice)
            data_slice.drop(index=range(self.strategy.calc_prerequisite_data_length()), inplace=True)
            data_slice.reset_index(drop=True, inplace=True)
            
            # add optimal parameters to data_slice
            for param, val in self.strategy.p.items():
                data_slice[param] = pd.Series([val] * len(data_slice))
                
            # if necessary, add new columns to self.df
            if not len(data_slice.columns) == len(self.df.columns):
                strudel.info(' len( data_slice.columns) == len( self.df.columns)')
                for c in data_slice.columns:
                    if c not in self.df.columns:
                        strudel.info(' Assign self.df[c]=pd.Series() because c not in self.df.columns')
                        self.df[c] = pd.Series()

            # add calculated signals for dataslice to self.df
            self.df.iloc[i:i+slice_length] = data_slice

            # big step forward to the next slice
            i += slice_length
        
        self.df.reset_index(drop=True, inplace=True)
        return self.df
    
    def step(self, row):
        """
        calls :meth:`self.strategy.step()`

        :param row: one row of the pd.Dataframe calculated by :meth:`calculate_signals`
        :return: None
        """
        strudel.info('Return self.strategy.step( row)')
        return self.strategy.step(row)
    
    def plot_info(self):
        """
        calls :meth:`self.strategy.plot_info()` and appends columns:

        * reoptimize - indicating when along the dataset the strategy was reoptimized
        * a column for each parameter in the strategy - indicating the optimized parameter values along the dataset
        
        :return: (:class:`dict`) dictionary of information specifying how technical indicators should be plotted.
        """
        plot_info = self.strategy.plot_info()
        ax_n = max([item["ax_n"] for key, item in plot_info.items()]) + 1
        plot_info["reoptimize"] = {"ax_n": ax_n, "color":"black"}
        for param, val in self.strategy.p.items():
            ax_n += 1
            plot_info[param] = {"ax_n": ax_n}
        strudel.info('Method "plot_info" returns "plot_info"')
        return plot_info
