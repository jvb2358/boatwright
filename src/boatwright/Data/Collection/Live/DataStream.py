from abc import ABC, abstractmethod
# import queue
import asyncio
import pandas as pd
from ....utils import *
from ....config import config_data


class DataStream(ABC):
    """
    A DataStream is an interface to an external websocket client for streaming live candle data,
    and converting the received data to be compatible with boatwright.

    :param symbols: string, or list of strings of symbols to subscribe websocket client to
    :param granularity: desired data resolution i.e. "1-min"
    :param broker_name: (optional) broker name to load api keys from config file 
    :param api_key: if broker_name is None will use this api_key
    :param api_secret: if broker_name is None will use this secret_key
    :param debug: boolean toggle to print debugging information to terminal
    """
    def __init__(self, symbols:str, granularity:str, broker_name:str, api_key:str, api_secret:str, debug:bool=False):
        self.symbols = symbols
        if not (type(self.symbols) is str or type(self.symbols) is list):
            raise TypeError("symbol must be a string or a list of strings")

        self.granularity, self.granularity_unit = interpret_granularity(granularity)
        self.api_key = api_key
        self.api_secret = api_secret
        if broker_name is not None:
            self.api_key = config_data[broker_name]['key']
            self.api_secret = config_data[broker_name]['secret']
        self.debug = debug
    
    async def handle_bar(self, sym, bar):
        """
        Checks if the bar is identical to the previous bar, and if not, updates previous_bars and places the bar in the appropriate queue.

        :param sym: symbol of the bar
        :param bar: bar data
        """
        if sym in self.previous_bars.keys() and self.previous_bars[sym] == bar:
            if self.debug: print(f"Identical bar for {sym}, skipping...")
            return

        # Update the previous bar
        self.previous_bars[sym] = bar

        # Corrects granularity 
        if self.granularity_correction is not None:
            bar = self.granularity_correction.handle_bar(bar)
            if bar is None: return  # waiting for more data for correct granularity
        
        await self.queues[sym].put(bar)
        if self.debug: print(f"{sym} queue size: ", self.queues[sym].qsize())

    @abstractmethod
    async def run(self, queue:asyncio.Queue):
        """
        launch datastream

        :param queue: asyncio.Queue or dictionary of {"symbol":asyncio.Queue, ...}
        """
        pass
    
    @abstractmethod
    async def handle_msg(self, msg):
        """
        converts message collected from a websocket subscription to boatwright compatabile format
        
        :param msg: message recieved from websocket
        """
        pass

