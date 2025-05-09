from .Strategy import Strategy
from .Brokers.Broker import Broker
from .Data.Collection.Live.DataStream import DataStream
import numpy as np
import pandas as pd
from datetime import datetime
import asyncio

class LiveExecution():
    """
    Execute a strategy in real time

    :param strategy: strategy
    :param broker: broker, can be either a backtest broker or live broker interface
    :param allocated_frac: value between 0 and 1 indicating the fraction of the total equity to allocate towards this strategy (default 1)
    :param debug: boolean toggle to print debugging information to terminal
    """

    def __init__(self, strategy:Strategy, broker:Broker, allocated_frac:float=1, debug=False):
        self.strategy = strategy
        self.broker = broker
        self.strategy.broker = self.broker
        self.broker.set_asset_allocation(self.strategy.symbol, allocated_frac)
        self.debug = debug
        self.stop = False
        self.pre_req_len = self.strategy.calc_prerequisite_data_length()
        self.cumulative_data = pd.DataFrame() # all the data since the start of live execution
        self.current_data = pd.DataFrame() # running data subset of columns OHLCV and len(strategy.prequisite_length), i.e. the smallest amount of data necessary to calculate the next point
        self.queue = asyncio.Queue() # queue to put bar data
        self.listeners = []

    def register_listener(self, listener):
        """
        register a listener to be updated with each row of data (only for asynchronous runs)
        """
        if not hasattr(listener, 'run') or not callable(listener.run):
            raise TypeError("Listener must have a 'run' method")
        if not hasattr(listener, 'queue') or not isinstance(listener.queue, asyncio.Queue):
            raise TypeError("Listener must have a attribute queue of type asyncio.Queue")
        self.listeners.append(listener)

    def notify_listeners(self, row:pd.DataFrame):
        """
        puts a row of data in each listeners queue

        :param row: one row of data with all signals calculated, and aum, base, quote values updated
        """
        for listener in self.listeners:
            listener.queue.put_nowait(row)

    def set_prerequisite_data(self, data:pd.DataFrame):
        """
        seeds self.current_data and self.cumulative_data with the provided data, intended to be the most recent historical data

        :param data: dataframe of most recent OHLCV data
        """
        self.current_data = self.strategy.calculate_signals(data)
        
        if len(self.current_data) < self.pre_req_len+1:
            raise Warning("Insufficient data passed to LiveExecution. Going to need to wait for more")

        if len(self.current_data) > self.pre_req_len+1:
            # There's too much current data, drop the oldest rows
            amount_of_extra_data = len(self.current_data)-self.pre_req_len-2
            self.current_data.drop(self.current_data.index[:amount_of_extra_data], inplace=True)
            self.current_data.reset_index(drop=True, inplace=True)
        
        self.cumulative_data = self.current_data

    async def run(self):
        """
        launch live execution
        """
        if self.debug: print("Live Execution Started")

        # set the queue to run in this event loop
        self.queue._loop = asyncio.get_event_loop()

        if self.strategy.order_handler is not None:
            self.broker.register_listener(self.strategy.order_handler)
        
        # launch the listeners
        asyncio.create_task(self.broker.run())
        for listener in self.listeners:
            asyncio.create_task(listener.run())

        while not self.stop:
            try:
                bar = await self.queue.get()
                
                # reformat bar 'dict' to pd.DataFrame
                for key, item in bar.items():
                    bar[key] = [item]
                bar = pd.DataFrame(bar)

                self.queue.task_done()
                if self.debug: print("Live.Execution received a bar: \n", bar)
                await self.step(bar)
            except asyncio.CancelledError:
                self.stop = True
                await self.broker.stop()
                for listener in self.listeners:
                    await listener.stop()
                break
    
    async def step(self, bar:pd.DataFrame):
        """
        actions on each bar of data recieved

        :param bar: a new bar of the most recent OHLCV volume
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
        self.broker.step(self.strategy.symbol, new_data)
        self.strategy.step(new_data)

        # 4. update live execution asset data --------------------------------
        self.cumulative_data.at[self.cumulative_data.index[-1], 'aum'] = self.broker.assets[self.strategy.symbol]["allocated_cash"] + (self.broker.assets[self.strategy.symbol]["qty"] * self.cumulative_data.at[self.cumulative_data.index[-1], 'close'])
        self.cumulative_data.at[self.cumulative_data.index[-1], 'quote_amount'] = self.broker.cash
        self.cumulative_data.at[self.cumulative_data.index[-1], 'base_amount'] = self.broker.assets[self.strategy.symbol]["qty"]

        # 5. potentially add logging and visualization here? 
        # nominally these will be handled by seperate objects which can 'listen' for changes to a LiveExecution object

        if self.debug:
            print("Cumulative Data:")
            print(self.cumulative_data)

        # Notify listeners about the new data
        self.notify_listeners(self.cumulative_data.iloc[self.cumulative_data.index[-1]])

