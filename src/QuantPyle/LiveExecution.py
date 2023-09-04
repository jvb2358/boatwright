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

    :param broker: broker
    :param strategy: strategy
    :param data_stream: interface to websocket of real time data
    :param visualizer: optional, plots data, technical indicators, and any orders each step
    :param debug: boolean toggle to print debugging information
    """

    def __init__(self, strategy:Strategy, data_stream:DataStream, visualizer:None, task_id=None, debug=False):
        self.strategy = strategy
        self.data_stream = data_stream
        self.product_id = f"{self.strategy.symbol}-{self.strategy.broker.quote_symbol}"
        if task_id is None: task_id = uuid.uuid4().hex  # unique identifier
        self.task_id = task_id
        self.debug = debug
        self.stop = False
    
    async def listener(self):
        """
        'listens' for data to arive in the datastream queue
        """
        while not self.stop:
            try:
                # print(self.queue.qsize())
                bar = await self.queue.get()
                print("live_execution bar: ", bar)
                self.queue.task_done()
            except asyncio.CancelledError:
                break

    async def start(self):
        """
        get strategy.prerequisite_length of recent data (Data availablity delay is gonna ruin my day)
        start websocket
        """
        self.queue = asyncio.Queue()
        listener_task = asyncio.create_task(self.listener())
        datastream_task = asyncio.create_task(self.data_stream.start(self.queue))
        await asyncio.gather(datastream_task, listener_task)
    
    def step(self, bar):
        """
        actions on each new bar of data
        """
        # 
        # update small pd.data instance (of size strategy.prequisite length, and just ohlcv)
        # calculate signals (should just produce 1 new data row)
        # 