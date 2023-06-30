import json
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
response = CoinbaseAPI.list_accounts()
print(response)

response = CoinbaseAPI.get_product_account("BTC", debug=False)
print(response)
