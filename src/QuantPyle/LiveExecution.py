from .Strategy import Strategy
from .Data.Collection.Live.DataStream import DataStream
import numpy as np
import pandas as pd
import uuid
from datetime import datetime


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
    
    def start(self):
        """
        get strategy.prerequisite_length of recent data (Data availablity delay is gonna ruin my day)
        start websocket
        """
        pass
    
    def step(self):
        pass