import json
from datetime import datetime as dt
import sys
sys.path.append('../../broker_APIs')
from Coinbase_Advanced_API import CoinbaseAdvanced


def read_keys(exchange):
    with open('../../../../auth_keys.json') as keys_file:
        return json.load(keys_file).get(exchange)


keys_json = read_keys('CBA')
api_key = keys_json['key']
api_secret = keys_json['secret']

CoinbaseAPI = CoinbaseAdvanced(api_key=api_key, api_secret=api_secret)

# all_accounts = CoinbaseAPI.list_accounts()
# print(f'All Accounts: {all_accounts}' + '\n')
# uuid = all_accounts['accounts'][0]['uuid']
# account = CoinbaseAPI.get_account(uuid)
# print(f'First Account: {account}')

hours = 1
delta_t = 60 * 60 * hours
end = str(int(dt.now().timestamp()))
start = str(int(dt.now().timestamp() - delta_t))
print(f'Start: {start}')
print(f'End: {end}')
candles = CoinbaseAPI.get_candles(product='BTC-USD', start=start, end=end)
print(candles)