# from decimal import *
# import os
from .Brokers import BacktestBroker
from .Strategy import Strategy
from .Data import DatabaseInterface
import numpy as np
import pandas as pd
import uuid
from datetime import datetime


class Backtest():
    """
    Backtest class:

    :param broker: broker
    :param strategy: strategy
    :param data: candlestick data
    """

    def __init__(self, strategy:Strategy, data:pd.DataFrame, task_id=None, progress_function=None, debug=False):
        self.strategy = strategy
        self.product_id = f"{self.strategy.base_symbol}-{self.strategy.broker.quote_symbol}"
        self.data = data
        if task_id is None: task_id = uuid.uuid4().hex  # unique identifier
        self.task_id = task_id
        self.progress_function = progress_function
        self.debug = debug
    
    def initialize_data(self):
        """load data, and calculate strategy signals. trim prerequisite data after."""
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
        """
        if self.debug: print("Backtest.run()")
        
        if verbose: print("Calulcating Signals")
        self.initialize_data()
        aum = []
        quote_amount = []
        base_amount = []

        # --------------------- Loop through data rows -----------------------
        if verbose: print("Starting Backtest \n")
        for index, row in self.data.iterrows():

            if index >= len(self.data):
                print("Uh ohhhhh")
                print(self.data)

            # progress info:
            if self.progress_function is not None:
                self.progress_function(
                    task_id=self.task_id,
                    state='PROGRESS',
                    meta={'current': (index + 1), 'total': len(self.data.index)}
                )
            if verbose:
                print('current: ', index + 1, ', total: ', len(self.data.index), end="\r")

            # 1. broker triggers any pending orders, cancels expired orders etc, then updates aum
            self.strategy.broker.step(row)

            # 2. strategy triggers any new orders, and places them with the broker
            self.strategy.step(index, row)

            # 3. update data aum
            aum.append(self.strategy.broker.get_aum())
            quote_amount.append(self.strategy.broker.quote_amount)
            base_amount.append(self.strategy.broker.base_amount)
            
        # --------------------- End Loop through data rows -----------------------
        

        self.data["aum"] = aum
        self.data["quote_amount"] = quote_amount
        self.data["base_amount"] = base_amount

        if self.progress_function is not None:
            self.progress_function(
                task_id=self.task_id,
                state='COMPLETE',
                meta=None
            )
        
        if verbose: print("\nCompleted Backtest")
