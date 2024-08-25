import websockets
import json
from datetime import datetime
import hmac
import hashlib
import asyncio

class AlpacaStockData_wss():
    """
    subscribes to 
    https://docs.alpaca.markets/docs/real-time-stock-pricing-data
    """

    def __init__(self, api_key:str, secret_key:str, subscription:dict, data_handler, feed:str="iex", sandbox:bool=False, debug:bool=False):
        self.api_key = api_key
        self.secret_key = secret_key
        
        # headers = f"-H=\"APCA-API-KEY-ID: {self.api_key}\" -H=\"APCA-API-SECRET-KEY: {self.secret_key}\""
        self.header = {"APCA-API-KEY-ID":self.api_key, "APCA-API-SECRET-KEY":self.secret_key}
        if not sandbox:
            self.url = f"wss://stream.data.alpaca.markets/v2/{feed}"
        else:
            self.url = f"wss://stream.data.sandbox.alpaca.markets/v2/{feed}"

        self.subscription = subscription
        self.handle = data_handler
        self.debug = debug
        
        self.connected = False
        self.authenticated = False
        self.subscribed = False

    async def message_processor(self, msg):
        """
        handles all messages types, accounting for different errors messages
        """
        if self.debug:
            print(msg)
        for m in msg:
            if m["T"] == "success":
                # update connection / authentication states
                if m["msg"] == "connected":
                    self.connected = True
                if m["msg"] == "authenticated":
                    self.authenticated = True
            elif m["T"] == "subscription":
                # update subscription state
                self.subscribed = True
            elif m["T"] == "error":
                raise Exception(f"code: {m["code"]}, msg: {m["msg"]}")
            else:
                # not a server-client control msg. presumably the subscription data 
                await self.data_handler(m)

    async def start(self):
        """
        launch websocket listener
        """
        async with websockets.connect(self.url, extra_headers=self.header) as websocket:
            # begin listening
            while True:
                try:
                    # Process the received message, this will update connected, autheniticated, and subscription states, and raise errors
                    msg = await websocket.recv()
                    await self.message_processor(json.loads(msg))

                    # if connected but not authenticated, send authentication message
                    if self.connected and not self.authenticated:
                        auth = {"action":"auth","key":self.api_key,"secret":self.secret_key}
                        await websocket.send(json.dumps(auth))
                    
                    # if authenticated but not subscribed, send subscription message
                    elif self.connected and self.authenticated and not not self.subscribed:
                        await websocket.send(json.dumps(self.subscription))

                except websockets.exceptions.ConnectionClosedError:
                    print("WebSocket connection closed. Reconnecting...")
                    await asyncio.sleep(1)