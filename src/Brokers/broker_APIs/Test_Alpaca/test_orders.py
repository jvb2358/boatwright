import json
import sys
sys.path.append('../../broker_APIs')
from Alpaca_Trading_API import AlpacaTrading
import time


def read_keys(exchange):
    with open('../../../../config.json') as keys_file:
        return json.load(keys_file).get(exchange)

keys_json = read_keys('ALPACA_PAPER')
api_key = keys_json['key']
api_secret = keys_json['secret']
AlpacaAPI = AlpacaTrading(api_key=api_key, api_secret=api_secret, paper=True)

response = AlpacaAPI.post_order(symbol="AAPL", side="buy", type="market", time_in_force="day", notional="5")
print(response)
order_id = response["id"]

response = AlpacaAPI.get_order_by_id(order_id=order_id)
print(response)

time.sleep(5)

cancel_resopnse = AlpacaAPI.cancel_order(order_id=order_id)
print(cancel_resopnse)