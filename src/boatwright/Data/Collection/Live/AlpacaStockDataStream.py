from ....External_Interfaces.Alpaca.WebsocketClients.Alpaca_Stock_Data import AlpacaStockData_wss
from .DataStream import DataStream
from ....config import config_data
from datetime import datetime
import asyncio
import pandas as pd

class AlpacaStockDataStream(DataStream):
    """
    boatwright interface to the Alpaca Stock Data websocket client: boatwright.External_Interfaces.Alpaca.WebsocketClients.Alpaca_Stock_Data
    """

    def __init__(self, symbol, granularity:str="1-min", broker_name:str="ALPACA", api_key:str=None, api_secret:str=None, quote_symbol:str="USD", debug:bool=False):
        super().__init__(symbol, granularity, debug)
        if broker_name is not None:
            # read api keys from config file
            self.api_key = config_data[broker_name]['key']
            self.api_secret = config_data[broker_name]['secret']
        self.quote_symbol = quote_symbol
        self.debug = debug

    async def handle_message(self, message):
        print("\ndatastream message handling")
        print("message: ",message)

        try:
            if message["sequence_num"] == 0: 
                # first message is a big chunk of (presumably) recent data, which needs to be incorporated...
                print("passing...")
                return

            print(message["timestamp"]) # 2023-09-10T16:38:46.669430677Z
            # print(message["timestamp"][:-7]+"+00:00")

            dt = datetime.fromisoformat(message["timestamp"][:19])
            # dt = datetime.strptime(message["timestamp"], format='%Y-%m-%dT%H:%M:%SZ')
            print(dt)
            print(dt.timestamp())
            candle = message["events"][0]["candles"][0]
            bar = {
                "timestamp": [dt.timestamp()],
                # "datetime": [datetime.fromtimestamp(float(candle["start"]))],
                "datetime": [dt],
                "open": [float(candle["open"])],
                "high": [float(candle["high"])],
                "low": [float(candle["low"])],
                "close": [float(candle["close"])],
                "volume": [float(candle["volume"])],
            }
            bar = pd.DataFrame(bar)
            print("bar: ", bar)
            await self.queue.put(bar)
            print("queue size: ", self.queue.qsize())
        except:
            print("WARNING: Coinbase message not handled: ", message)


    async def run(self, queue):
        """
        launch websocket
        """
        self.queue = queue
        # subscription = {"product_ids":["-".join([self.symbol,self.quote_symbol])], "channel":"candles"}
        subscription = {"action":"subscribe","bars":[self.symbol]}
        self.ws = AlpacaStockData_wss(self.api_key, self.api_secret, subscription, data_handler=lambda x:print(x), debug=self.debug)
        await self.ws.start()

    def close(self):
        pass
    
    def data_handler(self):
        pass