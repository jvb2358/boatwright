import json
import sys
import os
# sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../../../../')))
from QuantPyle.Data.Collection.Live.WebsocketClients.Alpaca_Stock_MarketData import Alpaca_Stock_wss_client
from QuantPyle.Data.Collection.Live.WebsocketClients.Alpaca_Stock_MarketData_v2 import AlpacaStockWSSclient

from QuantPyle.Data.Collection.Live.WebsocketClients.Alpaca_Crypto_MarketData import Alpaca_Crypto_wss_client
from QuantPyle.Data.Collection.Live.WebsocketClients.Alpaca_Crypto_v2 import Alpaca_Crypto_wss_client2

def read_keys(exchange):
    with open('/Users/jvb/QuantPyle/config.json') as keys_file:
        return json.load(keys_file).get(exchange)

keys_json = read_keys('ALPACA')
api_key = keys_json['key']
api_secret = keys_json['secret']

# subscription = {"action":"subscribe","bars":["AAPL"],"quotes":["AAPL"],"trades":["AAPL"]}
subscription = {"action":"subscribe","trades":["AAPL"]}
# subscription = {"action":"subscribe","bars":["AAPL"]}
client = AlpacaStockWSSclient(api_key, api_secret, subscription)
client.start()

# subscription = {"action":"subscribe","bars":["BTC/USD"],"quotes":["BTC/USD"],"trades":["BTC/USD"],"orderbooks":["BTC/USD"]}
# client = Alpaca_Crypto_wss_client2(api_key, api_secret, subscription)
# client.start()

