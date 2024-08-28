import logging
import websocket
import json
from datetime import datetime
import hmac
import hashlib
import asyncio

strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
class Coinbase_Advanced_wss():
    """
    https://docs.cloud.coinbase.com/advanced-trade-api/docs/ws-overview
    """

    def __init__(self, api_key:str, secret_key:str, subscription:dict, handle_message, verbose:bool=False):
        self.stop = True
        self.error = None
        self.ws = None
        self.thread = None
        self.api_key = api_key
        self.secret_key = secret_key
        
        self.subscription = subscription
        self.subscription["type"] = "subscribe"
        self.subscription["api_key"] = self.api_key
        self.subscription["timestamp"] = str(int(datetime.now().timestamp()))
        signature = self.subscription["timestamp"] + self.subscription["channel"] + ",".join(self.subscription["product_ids"])
        print("signature: ",signature)
        # signature = hmac.new(self.secret_key.encode('utf-8'), signature.encode('utf-8'), digestmod=hashlib.sha256).digest().hex()
        signature = hmac.new(key=self.secret_key.encode('utf-8'), msg=signature.encode('utf-8'), digestmod=hashlib.sha256).hexdigest()
        self.subscription["signature"] = signature
        
        self.url = "wss://advanced-trade-ws.coinbase.com"
        self.handle_message = handle_message
        self.verbose = verbose

    async def start(self):
        """
        launch websocket listener
        """
        print("Starting Coinbase Websocket")
        self.ws = websocket.WebSocketApp(self.url)
        self.ws = websocket.WebSocketApp(self.url, on_open=self.on_open, on_message=self.on_message, on_close=self.on_close)
        self.ws.run_forever()
    
    def on_open(self, ws):
        # Perform any initial actions or send messages here
        # auth = {"action": "auth", "key": self.api_key, "secret": self.secret_key}
        # self.send_message(json.dumps(auth))
        self.send_message(json.dumps(self.subscription))
        # self.send_message(self.subscription)
        print("WebSocket connection opened")
        
    def send_message(self, message):
        print("send_message")
        if self.ws and self.ws.sock and self.ws.sock.connected:
            print("send: ", message)
            self.ws.send(message)
        else:
            print('WebSocket connection is not available.')

    def on_message(self, ws, message):
        message = json.loads(message)
        if self.verbose:
            print("Received message: ", message)
        if self.handle_message is not None:
            strudel.info(' Call self.handle_message( message) because self.handle_message is not None')
            self.handle_message(message)
        # Handle the received message and perform corresponding actions

    def on_close(self, ws):
        print("WebSocket connection closed")
        # Perform any cleanup or final actions here

    def on_error(self, ws, error):
        """
        error handling
        """
        print("error: ", error)
