import json
import time
import datetime
import sys
sys.path.append('../../broker_APIs')
from Coinbase_Advanced_API import CoinbaseAdvanced


def read_keys(exchange):
    with open('../../../../auth_keys.json') as keys_file:
        return json.load(keys_file).get(exchange)


keys_json = read_keys('COINBASE')
api_key = keys_json['key']
api_secret = keys_json['secret']
CoinbaseAPI = CoinbaseAdvanced(api_key=api_key, api_secret=api_secret)

# list fills by start_sequence_timestamp
start_time = datetime.datetime.now() - datetime.timedelta(weeks=1)
response = CoinbaseAPI.list_fills(product_id="BTC-USD", start_sequence_timestamp=None, debug=True)
print(response) 

start_date = datetime.datetime.now() - datetime.timedelta(weeks=1)
response = CoinbaseAPI.list_orders(product_id="BTC-USD", limit=10, start_date=start_date, debug=False)
print(response) 
