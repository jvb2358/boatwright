from boatwright.External_Interfaces.Alpaca.WebsocketClients.Alpaca_Crypto_v2 import Alpaca_Crypto_wss_client2
from boatwright.config import config_data

api_key = config_data['ALPACA']['key']
api_secret = config_data['ALPACA']['secret']

# # subscription = {"action":"subscribe","bars":["AAPL"],"quotes":["AAPL"],"trades":["AAPL"]}
# subscription = {"action":"subscribe","trades":["AAPL"]}
# # subscription = {"action":"subscribe","bars":["AAPL"]}
# client = AlpacaStockWSSclient(api_key, api_secret, subscription)
# client.start()

subscription = {"action":"subscribe","bars":["BTC/USD"],"quotes":["BTC/USD"],"trades":["BTC/USD"],"orderbooks":["BTC/USD"]}
client = Alpaca_Crypto_wss_client2(api_key, api_secret, subscription)
client.start()

