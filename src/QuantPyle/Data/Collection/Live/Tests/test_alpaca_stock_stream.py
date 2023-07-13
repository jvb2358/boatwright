import json
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../../../../')))
from src.Data.Collection.Live.Alpaca_Stock_DataStream import Alpaca_Stock_DataStream, Alpaca_Crypto_DataStream

def read_keys(exchange):
    with open('../../../../../config.json') as keys_file:
        return json.load(keys_file).get(exchange)

keys_json = read_keys('ALPACA')
api_key = keys_json['key']
api_secret = keys_json['secret']

# client = Alpaca_Stock_DataStream(api_key, api_secret, "AAPL")
# client.subscribe()

client = Alpaca_Crypto_DataStream(api_key, api_secret, "BTC/USD")
client.subscribe()