from abc import ABC, abstractmethod
import websockets
import json
from datetime import datetime
import asyncio

class AlpacaWebsocketBase(ABC):
    """
    Base class for Alpaca Websocket clients

    :param url: url
    :param api_key: key
    :param secret_key: secret key
    :param subscription: dictionary detailing websocket subscription
    :param data_handler: function which recieved data is passed to
    :param debug: boolean toggle for printing debugging information to terminal 
    """

    def __init__(self, url:str, api_key:str, secret_key:str, subscription:dict, data_handler, debug:bool=False):
        self.url = url
        self.api_key = api_key
        self.secret_key = secret_key
        
        # headers = f"-H=\"APCA-API-KEY-ID: {self.api_key}\" -H=\"APCA-API-SECRET-KEY: {self.secret_key}\""
        self.header = {"APCA-API-KEY-ID":self.api_key, "APCA-API-SECRET-KEY":self.secret_key}

        self.subscription = subscription
        self.data_handler = data_handler
        self.debug = debug
        
        self.websocket = None
        self.connected = False
        self.authenticated = False
        self.subscribed = False

    async def message_processor(self, msg):
        """
        handles all messages types, accounting for different errors messages

        :param msg: recieved message
        """
        if self.debug:
            print(msg)
        for m in msg:
            if m["T"] == "success":
                # update connection / authentication states
                if m["msg"] == "connected":
                    self.connected = True
                elif m["msg"] == "authenticated":
                    self.authenticated = True
            elif m["T"] == "subscription":
                # update subscription state
                self.subscribed = True
            elif m["T"] == "error":
                if m["code"] == 403 and m["msg"] == 'already authenticated':
                    self.authenticated = True
                    continue
                else:
                    print("Alpaca Websocket error: ", m)
                    raise Exception
            else:
                # not a server-client control msg. presumably the subscription data, so pass to data handler
                await self.data_handler(m)
    
    async def subscription_protocol(self, websocket):
        # First message should confirm connection
        msg = await websocket.recv()
        await self.message_processor(json.loads(msg))

        # Second message should confirm authentification
        msg = await websocket.recv()
        await self.message_processor(json.loads(msg))

        # if connected but not authenticated, send authentication message
        if self.connected and not self.authenticated:
            auth = {"action":"auth","key":self.api_key,"secret":self.secret_key}
            await websocket.send(json.dumps(auth))
            msg = await websocket.recv()
            await self.message_processor(json.loads(msg))
        
        # if authenticated but not subscribed, send subscription message
        if self.connected and self.authenticated and not self.subscribed:
            await websocket.send(json.dumps(self.subscription))
            msg = await websocket.recv()
            await self.message_processor(json.loads(msg))
        else:
            raise Exception("unable to authenticate")

        if not (self.connected and self.authenticated and self.subscribed):
            raise Exception("unable to subscribe")

    async def start(self):
        """
        launch websocket listener
        """
        async for websocket in websockets.connect(self.url, extra_headers=self.header, ping_timeout=None):
            try:
                await self.subscription_protocol(websocket) # subscribe

                # run forever, while connected
                while self.connected:
                    try:
                        # Process the received message, this will update connected, autheniticated, and subscription states, and raise errors
                        msg = await websocket.recv()
                        await self.message_processor(json.loads(msg))
                    except websockets.exceptions.ConnectionClosed:
                        self.connected = False
                        self.authenticated = False
                        self.subscribed = False
                        print("(in loop) WebSocket connection closed. Reconnecting... ")
                        await asyncio.sleep(3)
                    except: 
                        self.connected = False
                        self.authenticated = False
                        self.subscribed = False
                        print("(in loop) unhandled exception")
                        await asyncio.sleep(3)
            
            except websockets.exceptions.ConnectionClosed:
                print("WebSocket connection closed. Reconnecting...")
                self.connected = False
                self.authenticated = False
                self.subscribed = False
                await asyncio.sleep(3)
                continue
            except:
                self.connected = False
                self.authenticated = False
                self.subscribed = False
                print("unhanndled Exception")
                await asyncio.sleep(3)
                continue


class AlpacaStockWebsocketClient(AlpacaWebsocketBase):
    """
    Websockets client to:https://docs.alpaca.markets/docs/real-time-stock-pricing-data

    :param api_key: key
    :param secret_key: secret key
    :param subscription: dictionary detailing websocket subscription
    :param data_handler: function which recieved data is passed to
    :param feed: either "iex" (default) or "sip"
    :param sandbox: boolean toggle to subscribe to alpaca sandbox endpoint or real market data (defaults to False)
    :param debug: boolean toggle for printing debugging information to terminal 
    """

    def __init__(self, api_key:str, secret_key:str, subscription:dict, data_handler, feed:str="iex", sandbox:bool=False, debug:bool=False):
        if not sandbox:
            url = f"wss://stream.data.alpaca.markets/v2/{feed}"
        else:
            url = f"wss://stream.data.sandbox.alpaca.markets/v2/{feed}"
        super().__init__(url, api_key, secret_key, subscription, data_handler, debug)


class AlpacaCryptoWebsocketClient(AlpacaWebsocketBase):
    """
    Websockets client to:https://docs.alpaca.markets/docs/real-time-crypto-pricing-data

    :param api_key: key
    :param secret_key: secret key
    :param subscription: dictionary detailing websocket subscription
    :param data_handler: function which recieved data is passed to
    :param debug: boolean toggle for printing debugging information to terminal 
    """

    def __init__(self, api_key:str, secret_key:str, subscription:dict, data_handler, debug:bool=False):
        url = "wss://stream.data.alpaca.markets/v1beta3/crypto/us"
        super().__init__(url, api_key, secret_key, subscription, data_handler, debug)
