from .Strategy import Strategy
from .Data.Collection.Live.DataStream import DataStream
import numpy as np
import pandas as pd
import uuid
from datetime import datetime
import queue
import asyncio

class LiveExecution():
    """
    Execute a strategy in real time

    :param strategy: strategy
    :param data_stream: interface to websocket of real time data
    :param visualizer: optional, plots data, technical indicators, and any orders each step
    :param debug: boolean toggle to print debugging information
    """

    def __init__(self, strategy:Strategy, data_stream:DataStream, visualizer=None, task_id=None, debug=False):
        self.strategy = strategy
        self.data_stream = data_stream
        self.product_id = f"{self.strategy.symbol}-{self.strategy.broker.quote_symbol}"
        if task_id is None: task_id = uuid.uuid4().hex  # unique identifier
        self.task_id = task_id
        self.debug = debug
        self.stop = False
        self.pre_req_len = self.strategy.calc_prerequisite_data_length()
        self.cumulative_data = pd.DataFrame() # all the data since the start of live execution
        self.current_data = pd.DataFrame() # running data subset of columns OHLCV and len(strategy.prequisite_length), i.e. the smallest amount of data necessary to calculate the next point
        
    async def listen(self):
        while not self.stop:
            try:
                bar = await self.queue.get()
                self.queue.task_done()
                if self.debug: print("Live.Execution recieved a bar: \n", bar)
                await self.step(bar)
            except asyncio.CancelledError:
                self.stop = True
                break

    async def run(self, visualer=None):
        """
        get strategy.prerequisite_length of recent data (Data availablity delay is gonna ruin my day)
        start live execution listener
        start datastream (aka websocket client)
        """
        self.queue = asyncio.Queue()
        datastream_task = asyncio.create_task(self.data_stream.run(self.queue))
        listner_task = asyncio.create_task(self.listen())
        await asyncio.gather(datastream_task, listner_task)
    
    async def step(self, bar:pd.DataFrame):
        """
        actions on each bar of data recieved
        """
        
        # 1. update current data ---------------------------------------------
        self.current_data = pd.concat([self.current_data, bar])

        if len(self.current_data) < self.pre_req_len+1:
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
        self.strategy.broker.step(new_data)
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

