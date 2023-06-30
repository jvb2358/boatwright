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


def test_list_products():
    # test list_products (no query paramaters)
    response = CoinbaseAPI.list_products(debug=True)
    print("response: ", response)


def test_list10_products():
    # test list_products (with query paramaters)
    response = CoinbaseAPI.list_products(limit=10, debug=True)
    print("response: ", response)


def test_get_product():
    # test get_product
    response = CoinbaseAPI.get_product(product_id="BTC-USD")
    print("response: ", response)


def test_get_candles():
    # test get_product_candles
    start = datetime.datetime.now() - datetime.timedelta(hours=10)
    end = datetime.datetime.now()
    response = CoinbaseAPI.get_product_candles(product_id="BTC-USD", start=start, end=end, granularity="ONE_HOUR", debug=False)
    print("response: ", response)


def get_market_trades():
    # test get_market_trades
    response = CoinbaseAPI.get_market_trades(product_id="BTC-USD", limit=10, debug=False)
    print("response: ", response)


# test_list_products()
# test_list10_products()
test_get_product()
# test_get_candles()
# get_market_trades()
