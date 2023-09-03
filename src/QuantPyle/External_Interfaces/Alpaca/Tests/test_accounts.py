import json
import sys
sys.path.append('../../broker_APIs')
from Alpaca_Trading_API import AlpacaTrading

def read_keys(exchange):
    with open('../../../../../config.json') as keys_file:
        return json.load(keys_file).get(exchange)

keys_json = read_keys('ALPACA_PAPER')
api_key = keys_json['key']
api_secret = keys_json['secret']
AlpacaAPI = AlpacaTrading(api_key=api_key, api_secret=api_secret, paper=True)

response = AlpacaAPI.retrieve_account()
print(response)

response = AlpacaAPI.get_asset_by_id("AAPL")
print(response)

response = AlpacaAPI.get_an_open_position("T")
print(response)

