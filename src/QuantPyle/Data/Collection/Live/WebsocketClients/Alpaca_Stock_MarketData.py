from threading import Thread
from websocket import create_connection, WebSocketConnectionClosedException
import requests
import json
from datetime import datetime
import os


class Alpaca_Stock_wss_client():
    """
    https://docs.alpaca.markets/docs/real-time-stock-pricing-data
    """

    def __init__(self, api_key:str, secret_key:str, subscription:dict, source:str="iex", verbose:bool=False):
        self.stop = True
        self.error = None
        self.ws = None
        self.thread = None
        self.api_key = api_key
        self.secret_key = secret_key
        self.subscription = subscription
        
        self.url = f"wss://stream.data.alpaca.markets/v2/{source}"
        self.verbose = verbose

    def start(self):
        """
        launch websocket listener
        """
        print("starting")
        def _go():
            print("start connect")
            self._connect()
            print("start listen")
            self._listen()
            self._disconnect()
        self.stop = False
        self.thread = Thread(target=_go)
        self.thread.start()

    def _connect(self):
        """
        establish connection to Alpaca
        """
        print("connecting...")
        self.ws = create_connection(self.url)
        print("authenticating...")
        auth = {"action": "auth", "key": self.api_key, "secret": self.secret_key}
        self.ws.send(json.dumps(auth))
        print("subscribing...")
        self.ws.send(json.dumps(self.subscription))
        print(f"successful subscription to {self.subscription}")

    def _listen(self):
        """
        check for message from websocket. handle message with on_message method
        """
        print("listening")
        while not self.stop:
            print("I'm awake")
            try:
                data = self.ws.recv()
                print(f"recieved: {data}")
                msg = json.loads(data)
            except Exception as e:
                self.on_error(e)
                self.stop = True
            else:
                self.on_message(msg)

    def _disconnect(self):
        """
        disconnect from websocket
        """
        try:
            if self.ws:
                print("closing websocket")
                self.ws.close()
        except WebSocketConnectionClosedException as e:
            pass

    def close(self):
        """
        disconnect and close listener thread
        """
        self.stop = True
        self._disconnect()
        self.thread.join()

    def on_message(self, msg):
        """
        pass message data (order request) to order schema
        """
        for m in msg:
            print(m)

    def on_error(self, e, data=None):
        """
        error handling
        """
        print("error", e)
