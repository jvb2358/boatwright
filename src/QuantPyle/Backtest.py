from .Strategy import Strategy
import numpy as np
import pandas as pd
import uuid
import time
from datetime import datetime
from tqdm import tqdm


class Backtest():
    """
    Backtest class:

    :param strategy: strategy
    :param broker: broker
    :param data: candlestick data
    :param debug: boolean toggle to print debugging information

    """

    def __init__(self, strategy:Strategy, data:pd.DataFrame, task_id=None, progress_function=None, debug=False):
        self.strategy = strategy
        self.product_id = f"{self.strategy.symbol}-{self.strategy.broker.quote_symbol}"
        self.data = data
        if task_id is None: task_id = uuid.uuid4().hex  # unique identifier
        self.task_id = task_id
        self.progress_function = progress_function
        self.debug = debug
    
    def initialize_data(self):
        """
        load data, and calculate strategy signals. trim prerequisite data after.
        """
        if self.debug:
            print("Backtest.initialize_data()")
        
        # calculate the indicator signals:
        self.data = self.strategy.calculate_signals(self.data) # this should update the self.data dataframe with any new signals.
        
        # delete the prequisite data, ensurings that dataframe only has 'good' data:
        self.data.drop(index=range(self.strategy.calc_prerequisite_data_length()), inplace=True)
        self.data.reset_index(drop=True, inplace=True)
        self.strategy.df = self.data
        
        # set broker to intial values i.e. starting cash in USD and 0 BTC or AAPL
        self.strategy.broker.reset()

    def run(self, verbose=False):
        """
        Execute the backtest

        :param verbose: boolean toggle for printing progress to the terminal
        """
        if self.debug: print("Backtest.run()")
        start_time = time.time()
        
        if verbose: print("Calulcating Signals")
        self.initialize_data()
        aum = []
        quote_amount = []
        base_amount = []

        # --------------------- Loop through data rows -----------------------
        if verbose: 
            print("Starting Backtest")
            iterrows = tqdm(self.data.iterrows(), total=self.data.shape[0])
        else:
            iterrows = self.data.iterrows()
        for index, row in iterrows:

            # # progress info:
            # if self.progress_function is not None:
            #     self.progress_function(
            #         task_id=self.task_id,
            #         state='PROGRESS',
            #         meta={'current': (index + 1), 'total': len(self.data.index)}
            #     )
            # if verbose:
            #     print('current: ', index + 1, ', total: ', len(self.data.index), end="\r")

            # 1. broker triggers any pending orders, cancels expired orders etc, then updates aum
            self.strategy.broker.step(row)

            # 2. strategy triggers any new orders, and places them with the broker
            self.strategy.step(row)

            # 3. update backtest aum data
            aum.append(self.strategy.broker.aum)
            quote_amount.append(self.strategy.broker.quote_amount)
            base_amount.append(self.strategy.broker.base_amount)
            
        # --------------------- End Loop through data rows -----------------------
        
        self.data["aum"] = aum
        self.data["quote_amount"] = quote_amount
        self.data["base_amount"] = base_amount

        end_time = time.time()
        self.runtime = end_time - start_time

        # if self.progress_function is not None:
        #     self.progress_function(
        #         task_id=self.task_id,
        #         state='COMPLETE',
        #         meta=None
        #     )
        
        # if verbose: print("\nCompleted Backtest")
