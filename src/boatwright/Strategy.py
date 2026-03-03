from .Brokers.Broker import Broker
import pandas as pd
from abc import ABC, abstractmethod
import asyncio
import importlib.util
import os
import inspect


class Strategy(ABC):
    """
    Strategies systematically place and manage orders with the broker.
    This parent class imposes the methods necessary for the rest of package to run backtests and live execution instances.

    :param symbol: symbol being to be traded by the strategy, e.g. "AAPL" or "BTC"
    :param strategy_id: optional strategy ID, defaults to the class name
    :param order_handler: optional order handler to be used by the strategy, defaults to None
    :ivar broker: upon the initialization of a :class:`Backtest` or :class:`LiveExecution` instance a :class:`Broker` is attributed to the strategy and order_handler
    """

    def __init__(self, symbol:str, strategy_id=None, order_handler=None):
        self.p = {} 
        self.symbol = symbol

        if strategy_id is None: self.strategy_id = self.__class__.__name__
        else: self.strategy_id = strategy_id

        self.order_handler = order_handler
    
    def place_order(self, order):
        """
        place an order with the broker

        :param order: order to be placed
        """
        try:
            self.broker.place_order(order)
        except AttributeError:
            raise AttributeError("Broker not set. Set the broker with set_broker() before placing an order")
    
    def set_broker(self, broker:Broker):
        """
        set the broker for the strategy
        """
        self.broker = broker
        if self.order_handler is not None:
            self.order_handler.set_broker(broker)
    
    @abstractmethod
    def calc_prerequisite_data_length(self):
        """
        :return: length of dataframe required to generate all signals in :meth:`calculate_signals`
        :rtype: int
        """
        pass

    @abstractmethod
    def calculate_signals(self, data:pd.DataFrame):
        """
        takes a dataframe and returns an updated dataframe with additional columns for any technical inidcator signals required for the strategy

        :param data: pandas dataframe with columns [datetime, open, high, low, close, volume]
        :return: (:class:`pd.DataFrame`) dataframe with additional columns of technical indicators
        """
        pass
    
    @abstractmethod
    def step(self, row):
        """
        actions to taken on each 'bar' of data in a :class:`Backtest` or :class:`LiveExecution` instance. 
        e.g. check buy/sell triggers and create or check orders accordingly.

        :param row: one row of the pd.Dataframe calculated by :meth:`calculate_signals`
        :return: None

        .. note:: 
            logic should only be applied to the passed row, and not self.dataframe. 
            avoid accessing other rows such as self.df.iloc[i-10]; rather in 'calculate signals' calculate another pd.Series of the delayed data
        """
        pass

    def plot_info(self):
        """
        This optional method is called by :meth:`Visualization.plot_backtest()` for instruction on how to plot signals. 
        :return: (:class:`dict`) dictionary of information specifying how technical indicators should be plotted.

        .. note::
            See Examples.Strategy and Examples.Backtest for an example of how the dict should be structured
        """
        return None
    
    @classmethod
    def load_strategy(cls, strategy_file:str):
        """
        Loads strategy from given file. The strategy file should contain a class that inherits from boatwright.Strategy and implements the abstract methods.
        If there are multiple strategy classes in the file, the first is selected by default.

        Parameters:
        :param strategy_file: path to the file containing the strategy

        :return: uninstantiated Strategy class
        """
        if not os.path.isfile(strategy_file):
            raise FileNotFoundError(f"Strategy file not found: {strategy_file}")

        # Dynamic loading of the strategy module
        spec = importlib.util.spec_from_file_location("strategy", strategy_file)
        if spec is None or spec.loader is None:
            raise ImportError(f"Cannot load strategy module from file: {strategy_file}")
        
        strategy_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(strategy_module)

        # Find first strategy class in the module
        for name, obj in inspect.getmembers(strategy_module):
            if inspect.isclass(obj) and hasattr(obj, 'calculate_signals') and hasattr(obj, 'step'):
                return obj

        raise ValueError("No strategy class found in the file")
    
# ------------------------- Order Handler -------------------------

class OrderHandler(ABC):
    """
    Parent class for defining how a strategy handles order updates, e.g. what do if an order fails
    """
    def __init__(self):
        self.queue = asyncio.Queue() # queue to put orders in
        self.running = False
    
    def set_broker(self, broker:Broker):
        """
        set the broker for the order_handler
        """
        self.broker = broker
    
    async def run(self):
        """
        run the an asynchronous listener for order updates sent to self.queue
        """
        self.queue._loop = asyncio.get_event_loop()
        # asyncio.create_task(self.order_handler.run())
        self.running = True
        while self.running:
            try:
                order = await self.queue.get()
                if order.status == "OPEN":
                    self.handle_open_order(order)
                elif order.status == "PARTIALLY_FILLED":
                    self.handle_partially_filled_order(order)
                elif order.status == "FILLED":
                    self.handle_filled_order(order)
                elif order.status == "CANCELLED":
                    self.handle_canceled_order(order)
                elif order.status == "FAILED":
                    self.handle_failed_order(order)
                else:
                    raise Warning(f"order status: {order['status']} not recognized")
                self.queue.task_done()
            except asyncio.CancelledError:
                self.running = False
                break
    
    async def stop(self):
        self.running = False
    
    def handle_open_order(self, order):
        """
        action to take when an order is opened
        """
        pass

    def handle_partially_filled(self, order):
        """
        action to take when an order is partially_filled
        """
        pass

    def handle_filled_order(self, order):
        """
        action to take when an order is filled
        """
        pass

    def handle_canceled_order(self, order):
        """
        action to take when an order is canceled
        """
        pass

    def handle_failed_order(self, order):
        """
        action to take when an order is failed
        """
        pass
