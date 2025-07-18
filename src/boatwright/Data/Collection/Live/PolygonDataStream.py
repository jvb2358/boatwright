from polygon.websocket import WebSocketClient
from polygon.websocket.models import WebSocketMessage, Market
import asyncio
import pandas as pd
from ....config import config_data
from .DataStream import DataStream
from datetime import datetime

class PolygonDataStream(DataStream):
    """
    DataStream for collecting live Stock or Crypto bars using Polygon WebSocket.

    :param symbols: string or list of strings of symbols to subscribe
    :param granularity: desired data resolution (only "minute" supported for Polygon aggs)
    :param api_key: Polygon API key
    :param crypto: boolean toggle for crypto or stock bars
    :param debug: boolean toggle for printing debugging information
    """
    def __init__(self, symbols, granularity="1-min", api_key=None, crypto=False, debug=False, verbose=False):
        super().__init__(symbols=symbols, granularity=granularity, broker_name=None, api_key=api_key, api_secret=None, debug=debug)
        if granularity != "1-min": raise ValueError("Polygon only supports 1-minute resolution for live bars.")
        self.crypto = crypto
        self.debug = debug
        self.verbose = verbose
        self.api_key = api_key or config_data["POLYGON"]["key"]
        self.ws_client = None
        self.queues = None
        self.running = False
        self.previous_bars = {}
        self.market = Market.Crypto if crypto else Market.Stocks
    
    async def handle_msg(self, msg):
        # Polygon sends a list of messages
        if self.debug: print(f"Polygon Datastream Received message:\n {msg}")

        for m in msg:
            if self.crypto and m.get('ev') == 'XA':  # Crypto aggregate
                symbol = m['pair']
                bar = {
                    "datetime": datetime.fromtimestamp(m['t']/1000),
                    "open": m['o'],
                    "high": m['h'],
                    "low": m['l'],
                    "close": m['c'],
                    "volume": m['v'],
                }
            elif not self.crypto and m.get('ev') == 'AM':  # Stock aggregate
                symbol = m['sym']
                bar = {
                    "datetime": datetime.fromtimestamp(m['s']/1000),
                    "open": m['o'],
                    "high": m['h'],
                    "low": m['l'],
                    "close": m['c'],
                    "volume": m['v'],
                }
            else:
                continue

            if self.debug: print(f"Polygon datastream received bar for {symbol}: {bar}")

            # Put bar in queue if symbol is subscribed
            await self.handle_bar(symbol, bar)

    async def run(self, queue):
        """
        Launch Polygon WebSocket and stream bars to the appropriate queues.
        :param queue: dict of {symbol: asyncio.Queue}
        """
        
        if type(self.symbols) is str and type(queue) is asyncio.Queue:
            self.queues = {self.symbols:queue}
            self.symbols = [self.symbols]
        elif type(self.symbols) is list and type(queue) is dict:
            self.queues = queue
        else:
            raise TypeError("queue must either be asyncio.Queue or a dict of asyncio.Queue")
        
        # Subscribe to aggregate bars
        if self.crypto: subs = [f"XA.{symbol}" for symbol in self.symbols]
        else: subs = [f"AM.{symbol}" for symbol in self.symbols]
        self.ws_client = WebSocketClient(subscriptions=subs, api_key=self.api_key, market=self.market)
        print(self.ws_client)
        print(dir(self.ws_client))

        async def timeout():
            await asyncio.sleep(1)
            print("unsubscribe_all")
            self.ws_client.unsubscribe_all()
            await asyncio.sleep(1)
            print("close")
            await self.ws_client.close()
        
        loop = asyncio.get_event_loop()
        self.running = True
        while self.running:
            try:
                if not loop.is_running():
                    await self.ws_client.run()
                else:
                    # Run the websocket client in the event loop
                    await asyncio.gather(self.ws_client.connect(self.handle_msg), timeout())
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
                await asyncio.sleep(10)
