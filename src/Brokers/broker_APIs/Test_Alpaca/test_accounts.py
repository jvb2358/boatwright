import json
import sys
sys.path.append('../../broker_APIs')
from Alpaca_Trading_API import AlpacaTrading


def read_keys(exchange):
    with open('../../../../auth_keys.json') as keys_file:
        return json.load(keys_file).get(exchange)


keys_json = read_keys('COINBASE')
api_key = keys_json['key']
api_secret = keys_json['secret']

AlpacaAPI = AlpacaTrading(api_key=api_key, api_secret=api_secret)
response = AlpacaAPI.get_all_accounts()
print(response)

# response = AlpacaTrading.get_account()
# print(response)
