from alpaca.data.live import CryptoDataStream, StockDataStream
# import queue
import asyncio
import pandas as pd
from ....utils import *
from ....config import config_data
from .DataStream import DataStream
from .GranularityCorrector import GranularityCorrector
from datetime import datetime
from .DataStream import DataStream


class AlpacaPyDataStream(DataStream):
    """
    A DataStream is an interface to an external websocket client for streaming live candle data,
    and converting the received data to be compatible with boatwright.

    :param symbols: string, or list of strings of symbols to subscribe websocket client to
    :param granularity: desired data resolution i.e. "1-min"
    :param api_key: if broker_name is None will use this api_key
    :param api_secret: if broker_name is None will use this secret_key
    :param crypto: boolean toggle to indicate if subscribing to crypto data, or stock data
    :param verbose: boolean toggle to print extra information to terminal
    :param debug: boolean toggle to print debugging information to terminal
    """
    def __init__(self, symbols:str, granularity:str, api_key:str=None, api_secret:str=None, crypto:bool=False, debug:bool=False, verbose:bool=False):
        self.symbols = symbols
        if not (type(self.symbols) is str or type(self.symbols) is list):
            raise TypeError("symbol must be a string or a list of strings")
        
        # if type(self.symbols) is str:
        #     self.symbols = [self.symbols]
        # elif type(self.symbols) is list:
        #     self.symbols = self.symbols
        
        self.granularity, self.granularity_unit = interpret_granularity(granularity)
            
        if self.granularity_unit == "DAY":
            self.granularity_correction = GranularityCorrector(desired_granularity=granularity, input_granularity="1-day")
        else:
            self.granularity_correction = GranularityCorrector(desired_granularity=granularity, input_granularity="1-min")

        if api_key is None:
            self.api_key = config_data["ALPACA"]['key']
            self.api_secret = config_data["ALPACA"]['secret']
        else:
            self.api_key = api_key
            self.api_secret = api_secret
        self.debug = debug
        self.verbose = verbose

        if crypto is False: self.wss_client = StockDataStream(self.api_key, self.api_secret)
        else: self.wss_client = CryptoDataStream(self.api_key, self.api_secret)
        self.running = False
        self.previous_bars = {}  # Initialize previous_bars dictionary
        
    
    
    async def run(self, queue:asyncio.Queue):
        """
        launch datastream

        :param queue: asyncio.Queue or dictionary of {"symbol":asyncio.Queue, ...}
        """

        if type(self.symbols) is str and type(queue) is asyncio.Queue:
            self.queues = {self.symbols:queue}
            self.symbols = [self.symbols]
        elif type(self.symbols) is list and type(queue) is dict:
            self.queues = queue
        else:
            raise TypeError("queue must either be asyncio.Queue or a dict of asyncio.Queue")

        if self.granularity_unit == "DAY":
            self.wss_client.subscribe_daily_bars(self.handle_msg, *self.symbols)
        else:
            self.wss_client.subscribe_bars(self.handle_msg, *self.symbols)
        
        loop = asyncio.get_event_loop()
        self.running = True
        while self.running:
            try:
                if not loop.is_running():
                    await self.wss_client.run()
                else:
                    await self.wss_client._run_forever()
            except ValueError as e:
                print(e)
                if "connection limit exceeded" in str(e):
                    print("Connection limit exceeded. Waiting 10 seconds before retrying...")
                    await asyncio.sleep(10)
                else:
                    self.running = False
                    raise e
            except asyncio.CancelledError:
                self.running = False
                break
            except Exception as e:
                print(f"data websocket error, restarting connection: {e}")
                await asyncio.sleep(10)  # Wait before attempting to reconnect

    async def handle_msg(self, msg):
        """
        converts message collected from a websocket subscription to boatwright compatible format
        
        :param msg: message received from websocket
        """

        if self.debug: print("AlpacaPyBars.handle_msg(msg): ", msg)
        sym = msg.symbol
        bar = {
            "datetime": msg.timestamp, 
            "open":msg.open,
            "high":msg.high,
            "low":msg.low,
            "close":msg.close,
            "volume":msg.volume,
        }
        if self.verbose: print(f"AlpacaPyBars.handle_msg(msg) received a {sym} bar:\n", bar)

        await self.handle_bar(sym, bar)

