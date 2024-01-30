from boatwright.External_Interfaces.Coinbase.Coinbase_Advanced_websocket import Coinbase_Advanced_wss
from boatwright.config import config_data

api_key = config_data['COINBASE']['key']
api_secret = config_data['COINBASE']['secret']

subscription = {"product_ids":["BTC-USD"], "channel":"candles"}
# subscription = {"product_ids":["BTC-USD"], "channel":"ticker"}
# subscription = {"product_ids":["BTC-USD"], "channel":"heartbeats"}
client = Coinbase_Advanced_wss(api_key, api_secret, subscription, verbose=True)
client.start()

