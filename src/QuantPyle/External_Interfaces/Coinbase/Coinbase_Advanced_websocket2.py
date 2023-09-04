import websockets
import json
from datetime import datetime
import hmac
import hashlib
import asyncio

class Coinbase_Advanced_wss():
    """
    https://docs.cloud.coinbase.com/advanced-trade-api/docs/ws-overview
    """

    def __init__(self, api_key:str, secret_key:str, subscription:dict, handle_message, debug:bool=False):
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
        self.debug = debug

    async def start(self, message_handler=lambda x: print("Recieved message: ", x)):
        """
        launch websocket listener
        """
        async with websockets.connect(self.url) as websocket:
            # subscribe:
            subscription = await websocket.send(json.dumps(self.subscription))
            # add handling for failed subscription here...

            # begin listening
            while True:
                try:
                    message = await websocket.recv()
                    # Process the received message
                    await message_handler(json.loads(message))

                except websockets.exceptions.ConnectionClosedError:
                    print("WebSocket connection closed. Reconnecting...")
                    await asyncio.sleep(5)