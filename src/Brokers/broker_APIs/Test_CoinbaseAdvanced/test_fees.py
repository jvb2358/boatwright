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

start_date = datetime.datetime.now() - datetime.timedelta(hours=10)
end_date = datetime.datetime.now()
response = CoinbaseAPI.get_transactions_summary(start_date=start_date, end_date=end_date, user_native_currency="USD", debug=False)
print("response: ", response)
