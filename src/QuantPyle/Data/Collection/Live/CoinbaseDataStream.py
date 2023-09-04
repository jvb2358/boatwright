from ....External_Interfaces.Coinbase.Coinbase_Advanced_websocket2 import Coinbase_Advanced_wss
from .DataStream import DataStream
from ....config import config_data
from datetime import datetime
import asyncio

class CoinbaseDataStream(DataStream):
    """
    QuantPyle interface to the coinbase websocket client
    """

    def __init__(self, symbol, granularity:str="1-min", broker_name:str="COINBASE", api_key:str=None, api_secret:str=None, quote_symbol:str="USD", debug:bool=False):
        super().__init__(symbol, granularity, debug)
        if broker_name is not None:
            # read api keys from config file
            self.api_key = config_data[broker_name]['key']
            self.api_secret = config_data[broker_name]['secret']
        self.quote_symbol = quote_symbol

    async def handle_message(self, message):
        print("\ndatastream message handling")
        print("message: ",message)

        try:
            if message["sequence_num"] == 0: 
                # first message is a big chunk of (presumably) recent data, which needs to be incorporated...
                print("passing...")
                return
            
            candle = message["events"][0]["candles"][0]
            bar = {
                "timestamp": float(candle["start"]),
                "datetime": datetime.fromtimestamp(float(candle["start"])),
                "open": float(candle["open"]),
                "high": float(candle["high"]),
                "low": float(candle["low"]),
                "close": float(candle["close"]),
                "volume": float(candle["volume"]),
            }
            print("bar: ", bar)
            await self.queue.put(bar)
            print("queue size: ", self.queue.qsize())
        except:
            print("WARNING: Coinbase message not handled: ", message)


    async def start(self, queue):
        """
        launch websocket
        """
        self.queue = queue
        subscription = {"product_ids":["-".join([self.symbol,self.quote_symbol])], "channel":"candles"}
        self.coinbase_ws = Coinbase_Advanced_wss(self.api_key, self.api_secret, subscription, handle_message=self.handle_message, debug=True)
        await self.coinbase_ws.start(message_handler=self.handle_message)

    def close(self):
        pass
    
    def data_handler(self):
        pass