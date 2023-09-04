import websocket
import json

class Alpaca_Crypto_wss_client2():
    """
    https://docs.alpaca.markets/docs/real-time-crypto-pricing-data#url
    """

    def __init__(self, api_key:str, secret_key:str, subscription:dict, loc:str="us", verbose:bool=False):
        self.stop = True
        self.error = None
        self.ws = None
        self.thread = None
        self.api_key = api_key
        self.secret_key = secret_key
        self.subscription = subscription
        
        self.url = f"wss://stream.data.alpaca.markets/v1beta3/crypto/{loc}"
        self.verbose = verbose

    def start(self):
        """
        launch websocket listener
        """
        print("Starting Websocket")
        # self.ws = websocket.WebSocketApp(self.url)
        self.ws = websocket.WebSocketApp(self.url, on_open=self.on_open, on_message=self.on_message, on_close=self.on_close)
        self.ws.run_forever()
    
    def on_open(self, ws):
        # Perform any initial actions or send messages here
        auth = {"action": "auth", "key": self.api_key, "secret": self.secret_key}
        # self.ws.send(json.dumps(auth))
        # self.ws.send(json.dumps(self.subscription))
        self.send_message(json.dumps(auth))
        self.send_message(json.dumps(self.subscription))
        print("WebSocket connection opened")
        
    def send_message(self, message):
        if self.ws and self.ws.sock and self.ws.sock.connected:
            print("send: ", message)
            self.ws.send(message)
        else:
            print('WebSocket connection is not available.')

    def on_message(self, ws, message):
        print("Received message: ", message)
        # Handle the received message and perform corresponding actions

    def on_close(self, ws):
        print("WebSocket connection closed")
        # Perform any cleanup or final actions here

    def on_error(self, ws, error):
        """
        error handling
        """
        print("error: ", error)
