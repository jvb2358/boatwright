import logging
from .Strategy import Strategy
from .Brokers.Broker import Broker
from .Data.Collection.Live.DataStream import DataStream
import numpy as np
import pandas as pd
from datetime import datetime
import asyncio
import os

strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
class LiveExecution():
    """
    Execute a strategy in real time

    :param strategy: strategy
    :param broker: broker, can be either a backtest broker or live broker interface  
    :param debug: boolean toggle to print debugging information to terminal
    """

    def __init__(self, strategy:Strategy, broker:Broker, debug=False):
        self.strategy = strategy
        self.broker = broker
        self.strategy.broker = self.broker
        self.debug = debug
        self.stop = False
        self.pre_req_len = self.strategy.calc_prerequisite_data_length()
        self.cumulative_data = pd.DataFrame() # all the data since the start of live execution
        self.current_data = pd.DataFrame() # running data subset of columns OHLCV and len(strategy.prequisite_length), i.e. the smallest amount of data necessary to calculate the next point
        self.queue = asyncio.Queue() # queue to put bar data

    async def run(self):
        # set the queue to run in this event loop
        self.queue._loop = asyncio.get_event_loop()

        while not self.stop:
            try:
                bar = await self.queue.get()
                
                # reformat bar 'dict' to pd.DataFrame
                for key, item in bar.items():
                    bar[key] = [item]
                bar = pd.DataFrame(bar)

                self.queue.task_done()
                if self.debug:
                    print("Live.Execution recieved a bar: \n", bar)
                await self.step(bar)
            except asyncio.CancelledError:
                self.stop = True
                break
    
    async def step(self, bar:pd.DataFrame):
        """
        actions on each bar of data recieved
        """
        
        # 1. update current data ---------------------------------------------
        self.current_data = pd.concat([self.current_data, bar])

        if len(self.current_data) < self.pre_req_len+1:
            strudel.info(' len( self.current_data) < self.pre_req_len BinOp 1')
            # There isn't enough data. need to wait for more. continue.
            return

        if len(self.current_data) > self.pre_req_len+1:
            # There's too much current data, drop the oldest rows
            amount_of_extra_data = len(self.current_data)-self.pre_req_len-2
            self.current_data.drop(self.current_data.index[:amount_of_extra_data], inplace=True)
            self.current_data.reset_index(drop=True, inplace=True)

        # 2. Calculate signals for the 'step'  -------------------------------
        new_data = self.strategy.calculate_signals(self.current_data)
        # delete the prequisite data, which should leave just one 'new' row of data:
        new_data = new_data.iloc[-1:].copy()
        
        # append the new row of data to the cumulative data set
        self.cumulative_data = pd.concat([self.cumulative_data, new_data])
        self.cumulative_data.reset_index(drop=True, inplace=True)

        # 3. broker and strategy 'step' with new data ------------------------
        new_data = new_data.to_dict('records')[0] # converts to dictionary, analgous to calling "for index, row in self.data.iterrows()" as in Backtest
        self.broker.step(new_data)
        self.strategy.step(new_data)

        # 4. update live execution asset data --------------------------------
        self.cumulative_data.at[self.cumulative_data.index[-1], 'aum'] = self.strategy.broker.aum
        self.cumulative_data.at[self.cumulative_data.index[-1], 'quote_amount'] = self.strategy.broker.quote_amount
        self.cumulative_data.at[self.cumulative_data.index[-1], 'base_amount'] = self.strategy.broker.base_amount

        # 5. potentially add logging and visualization here? 
        # nominally these will be handled by seperate objects which can 'listen' for changes to a LiveExecution object

        if self.debug:
            print("Cumulative Data:")
            print(self.cumulative_data)


class LiveExecutionLogger():
    """
    Saves LiveExecution.cumulative_data progress to file

    :param live_exec: LiveExecution object to log
    :param file_path: filepath/name to log data to
    :param update_interval: time in seconds to check live_exec for updates
    :param debug: boolean toggle for printing debuging information to terminal
    """

    def __init__(self, live_exec:LiveExecution, file_path:str, update_interval:int=1, debug:bool=False):
        self.live_exec = live_exec
        self.file_path = file_path
        self.update_interval = update_interval
        self.debug = debug
        self.data_length = 0
        self.file_exists = os.path.exists(self.file_path)
    
    async def run(self):
        if self.debug:
            print("starting logger")
        while self.live_exec.stop is False:
            # if no new data, sleep for update_interval
            print(self.data_length, len(self.live_exec.cumulative_data))
            if self.data_length >= len(self.live_exec.cumulative_data):
                strudel.info(' self.data_length >= len( self.live_exec.cumulative_data)')
                await asyncio.sleep(self.update_interval)
                continue
            
            if self.debug:
                print("logger found new data")
            n_new_bars = len(self.live_exec.cumulative_data) - self.data_length
            new_bars = self.live_exec.cumulative_data.tail(n_new_bars) # get the last n bars of the cumulative data
            new_bars.to_csv(self.file_path, mode='a', header=(not self.file_exists), index=False)
            if not self.file_exists:
                strudel.info(' Assign self.file_exists=True because Attribute self.file_exists is evaluated to False')
                self.file_exists = True # update files exists
            self.data_length = len(self.live_exec.cumulative_data)
