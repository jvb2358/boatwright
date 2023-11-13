from .Strategy import Strategy
from .Optimizations.ParameterScan import ParameterScan
import pandas as pd
import numpy as np
import copy

class ActiveOptimization(Strategy):
    """
    Every "opt_period" number of bars, run a parameter scan to determine the new optimal strategy parameters

    .. note::
        in the future, we will generalize Active Optimization to take, instead of parameter scan, a generalized "optimization" object
    """
    def __init__(self, strategy:Strategy, parameter_scan:ParameterScan, opt_period:int, opt_length:int, debug=False, verbose=False):
        super().__init__(strategy.symbol, strategy.broker, "Actively Optimized: "+strategy.strategy_id)
        self.strategy = strategy
        assert (parameter_scan.backtests is not None), "ActiveOptimization: parameter_scan must have backtests defined"
        self.parameter_scan = parameter_scan
        self.opt_period = opt_period # number of bars between each optimization
        self.opt_length = opt_length # number of bars of backdata to us in the optimization
        self.debug = debug
        self.verbose = verbose
        self.datetime_of_las_opt = None
    
    def calc_prerequisite_data_length(self):
        # choose the largest prequisite data length in the parameter scan
        prereq_lengths = [bt.strategy.calc_prerequisite_data_length() for bt in self.parameter_scan.backtests]
        return max(prereq_lengths) + self.opt_length
    
    def optimize(self, index):
        if self.debug: print("ActiveOptimization.optimize()")
        if self.verbose: print(f"optimizing, current date: {str(self.df.at[index, 'datetime'])}")

        # get the recent data to use for the optimization
        length = self.opt_length + self.parameter_scan.calc_prerequisite_data_length()
        opt_data = self.df[["timestamp", "datetime", "open", "high", "low", "close", "volume"]].iloc[(index-length):index]
        opt_data.reset_index(drop=True, inplace=True)

        # run the parameter scan
        # in future updates, this will be "optimal_parameters = self.optimizer.run(opt_data)"
        self.parameter_scan.set_backtests_data(data=opt_data)
        self.parameter_scan.run(verbose=self.verbose)

        # find the most profitable backtest in the parameter scan, return those strategy parameters
        final_aums = [bt.data["aum"].iloc[-1] for bt in self.parameter_scan.backtests]
        optimal_parameters = self.parameter_scan.backtests[np.argmax(final_aums)].strategy.p
        return optimal_parameters

    def calculate_signals(self, data:pd.DataFrame):
        self.df = data
        self.df["reoptimize"] = pd.Series([False] * len(self.df)) # just to keep track of when optimizations occur
        if self.datetime_of_las_opt is None:
            self.datetime_of_las_opt = self.df.at[0, 'datetime']

        # step_size for 1min data = 1, for 1hr data = 60, etc
        # step_size = self.df["timestamp"].iloc[1] - self.df["timestamp"].iloc[0]
        step_size = self.df.at[1, 'datetime'] - self.df.at[0, 'datetime']
        
        # start loop with enough data 'behind' to run first optimization
        i = self.calc_prerequisite_data_length()
        while i < len(self.df):
            if self.debug: print( f"active opt calc signals step: {i} of {len(self.df)}")

            # optimize parameters when timestamp is a multiple of opt_period (should work for backtest and live execution)
            # if self.df["timestamp"].iloc[i] % (self.opt_period * step_size) == 0:
            #     optimal_parameters = self.optimize(i)
            #     self.strategy.p = optimal_parameters
            #     # self.df["reoptimize"].iloc[i] = True
            #     self.df.at[i, 'reoptimize'] = True

            if self.df.at[i, "datetime"] - self.datetime_of_las_opt >= self.opt_period * step_size:
                optimal_parameters = self.optimize(i)
                self.strategy.p = optimal_parameters
                # self.df["reoptimize"].iloc[i] = True
                self.df.at[i, 'reoptimize'] = True
                self.datetime_of_las_opt = self.df.at[i, "datetime"]
            """
            NOTE: if a backtest or live execution starts at a timestamp which does not trigger an optimization, it will use whatever parameters are initialized in strategy
            but jon, why not just run an initial optimization? because then in live execution, where calc_signals gets called every step, ie every minute, an optimization would run
            """
            
            # generate data_slice
            slice_start = i - self.strategy.calc_prerequisite_data_length()
            slice_length = self.opt_period
            if i+slice_length >= len(self.df): slice_length = len(self.df) - i # protect against going beyond data length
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
                for c in data_slice.columns:
                    if c not in self.df.columns:
                        self.df[c] = pd.Series()

            # add calculated signals for dataslice to self.df
            self.df.iloc[i:i+slice_length] = data_slice

            # big step forward to the next slice
            i += slice_length
        
        self.df.reset_index(drop=True, inplace=True)
        return self.df
    
    def step(self, row):
        return self.strategy.step(row)
    
    def plot_info(self):
        plot_info = self.strategy.plot_info()
        ax_n = max([item["ax_n"] for key, item in plot_info.items()]) + 1
        plot_info["reoptimize"] = {"ax_n": ax_n, "color":"black"}
        for param, val in self.strategy.p.items():
            ax_n += 1
            plot_info[param] = {"ax_n": ax_n}
        return plot_info

