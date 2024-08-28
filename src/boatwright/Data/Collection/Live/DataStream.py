import logging
from abc import ABC, abstractmethod
# import queue
import asyncio
import pandas as pd
from ....utils import *
from ....config import config_data


strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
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
            strudel.error(' Raise TypeError( "symbol must be a string or a list of strings") because Condition: not (type( self.symbols) is str BoolOp type( self.symbols) is list)')
            raise TypeError("symbol must be a string or a list of strings")

        self.granularity, self.granularity_unit = interpret_granularity(granularity)
        self.api_key = api_key
        self.api_secret = api_secret
        if broker_name is not None:
            strudel.info(' broker_name is not None')
            self.api_key = config_data[broker_name]['key']
            self.api_secret = config_data[broker_name]['secret']
        self.debug = debug
    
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
