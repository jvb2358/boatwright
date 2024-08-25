from ....External_Interfaces.Alpaca.WebsocketClients.AlpacaWebsockets2 import AlpacaCryptoWebsocketClient
from .DataStream import DataStream
from .GranularityCorrector import GranularityCorrector
from datetime import datetime
import asyncio


class AlpacaCryptoBars(DataStream):
    """
    boatwright interface to the Alpaca Crypto Data websocket client:
    boatwright.External_Interfaces.Alpaca.WebsocketClients.Alpaca_Crpyto_Data 
    for bars and daily bars websocket subscriptions only

    :param symbol: string, or list of strings of symbols to subscribe the Alpaca websocket client to
    :param quote_symbol: currency of price data, default: "USD"
    :param granularity: desired data resolution, defaults to "1=min"
    :param broker_name: defaults to ALPACA, to load api keys from config file
    :param api_key: if broker_name is None will use this api_key
    :param api_secret: if broker_name is None will use this secret_key
    :param debug: boolean toggle to print debugging information to terminal
    """

    def __init__(self, symbol:str, quote_symbol:str="USD", granularity:str="1-min", broker_name:str="ALPACA", api_key:str=None, api_secret:str=None, debug:bool=False):
        super().__init__(symbol, granularity, broker_name, api_key, api_secret, debug)
        self.quote_symbol = quote_symbol

        if type(self.symbols) is str:
            symbols = [self.symbols+f"/{self.quote_symbol}"]
        elif type(self.symbols) is list:
            symbols = [s+f"/{self.quote_symbol}" for s in self.symbols]
            
        if self.granularity_unit is "DAY":
            self.subscription = {"action":"subscribe", "dailyBars":symbols}
            self.granularity_correction = GranularityCorrector(desired_granularity=granularity, input_granularity="1-day")
        else:
            self.subscription = {"action":"subscribe", "bars":symbols}
            self.granularity_correction = GranularityCorrector(desired_granularity=granularity, input_granularity="1-min")

    async def handle_msg(self, msg:dict):
        """
        Handles the message from the websocket client,
        converting Alpaca websocket bar data to boatwright compatible format and if necessary adjusting granularity.
        puts bar data in asyncio.Queue/s passed in run() method
        
        :param msg: message recieved from Alpaca websocket
        """
        if self.debug:
            print("AlpacaCryptoBars.handle_msg(msg): ", msg)
        # {'T': 'b', 'S': 'ETH/USD', 'o': 3409.6, 'h': 3409.6, 'l': 3409.6, 'c': 3409.6, 'v': 0, 't': '2024-03-02T14:31:00Z', 'n': 0, 'vw': 0}
        if not (msg["T"] == "b" or msg["T"] == "d"):
            return # protect against msgs which are not bar or dailybar data

        bar = {
            "datetime":datetime.fromisoformat(msg["t"][:-1]),
            "open":float(msg["o"]),
            "high":float(msg["h"]),
            "low":float(msg["l"]),
            "close":float(msg["c"]),
            "volume":float(msg["v"]),
        }
        if self.debug:
            print("bar: ", bar)

        # corrects granularity 
        bar = self.granularity_correction.handle_bar(bar)
        if bar is None:
            return None # waiting for more data for correct granularity
        
        sym = msg["S"].split("/")[0]
        await self.queues[sym].put(bar)
        if self.debug: print(f"{sym} queue size: ", self.queues[sym].qsize())

    async def run(self, queue):
        """
        run websocket client, putting 'bar' data into provided queue/s

        :param queue: asyncio.Queue to put 'bars', or dictionary of queues as {"BTC": queue, "ETH": queue, ...}
        """
        if type(self.symbols) is str and type(queue) is asyncio.Queue:
            self.queues = {self.symbols:queue}
        elif type(self.symbols) is list and type(queue) is dict:
            self.queues = queue
        else:
            raise TypeError("queue must either be asyncio.Queue or a dict of asyncio.Queue")
        
        self.ws = AlpacaCryptoWebsocketClient(self.api_key, self.api_secret, self.subscription, data_handler=self.handle_msg, debug=self.debug)
        await self.ws.start()
