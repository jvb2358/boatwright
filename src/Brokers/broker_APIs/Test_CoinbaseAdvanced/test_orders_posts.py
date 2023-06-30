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


def test_market_buy():
    # Test market_market_ioc BUY
    print("MARKET BUY")
    buy_response = CoinbaseAPI.create_market_market_ioc(product_id="BTC-USD", side="BUY", quote_size="1", base_size=None)
    print("buy_response: ", buy_response)
    time.sleep(3)
    buy_order_response = CoinbaseAPI.get_order(buy_response["order_id"])
    print("buy_order_response: ", buy_order_response)


def test_limitgtc_buy():
    # Test create_limit_limit_gtc BUY
    print("LIMIT GTC BUY")
    product = CoinbaseAPI.get_product("BTC-USD")
    base_size = product["base_min_size"]  # make the smallest possible purchase
    limit_price = float(product["price"]) - 1  # Plus 10 dollars so the order has a better chance of being filled
    buy_response = CoinbaseAPI.create_limit_limit_gtc(product_id="BTC-USD", side="BUY", base_size=base_size, limit_price=limit_price)
    print("buy_response: ", buy_response)
    time.sleep(3)
    buy_order_response = CoinbaseAPI.get_order(buy_response["order_id"])
    print("buy_order_response: ", buy_order_response)


def test_limitgtd_buy():
    # Test create_limit_limit_gtd BUY
    print("LIMIT GTD BUY")
    end_time = datetime.datetime.now() + datetime.timedelta(minutes=5)
    product = CoinbaseAPI.get_product("BTC-USD")
    print(product)
    base_size = product["base_min_size"]  # make the smallest possible purchase
    limit_price = float(product["price"]) + 5  # Plus 5 dollars so the order has a better chance of being filled
    buy_response = CoinbaseAPI.create_limit_limit_gtd(product_id="BTC-USD", side="BUY", base_size=base_size, limit_price=limit_price, end_time=end_time, debug=True)
    print("buy_response: ", buy_response)
    time.sleep(3)
    buy_order_response = CoinbaseAPI.get_order(buy_response["order_id"])
    print("buy_order_response: ", buy_order_response)


def test_stop_limitgtc_buy():
    # Test stop_limit_limit_gtc BUY
    print("STOP LIMIT GTC BUY")
    product = CoinbaseAPI.get_product("BTC-USD")
    base_size = product["base_min_size"]  # make the smallest possible purchase
    stop_price = float(product["price"]) - 1  # just one dollar of BTC should get triggered most times
    limit_price = stop_price + 5  # Plus 5 dollars so the order has a better chance of being filled
    buy_response = CoinbaseAPI.stop_limit_stop_limit_gtc(product_id="BTC-USD", side="BUY", base_size=base_size, limit_price=limit_price, stop_price=stop_price, stop_direction="STOP_DIRECTION_STOP_UP", debug=True)
    print("buy_response: ", buy_response)
    time.sleep(10)
    buy_order_response = CoinbaseAPI.get_order(buy_response["order_id"])
    print("buy_order_response: ", buy_order_response)


def test_stop_limitgtd_buy():
    # Test stop_limit_limit_gtd BUY
    print("STOP LIMIT GTD BUY")
    end_time = datetime.datetime.now() + datetime.timedelta(minutes=5)
    product = CoinbaseAPI.get_product("BTC-USD")
    base_size = product["base_min_size"]  # make the smallest possible purchase
    stop_price = float(product["price"]) + 5  # just 5 dollar of BTC should get triggered most times
    limit_price = stop_price + 5  # Plus 5 dollars so the order has a better chance of being filled
    buy_response = CoinbaseAPI.stop_limit_stop_limit_gtd(product_id="BTC-USD", side="BUY", base_size=base_size, limit_price=limit_price, stop_price=stop_price, stop_direction="STOP_DIRECTION_STOP_UP", end_time=end_time, debug=True)
    print("buy_response: ", buy_response)
    time.sleep(10)
    buy_order_response = CoinbaseAPI.get_order(buy_response["order_id"])
    print("buy_order_response: ", buy_order_response)


def test_cancel_order():
    # test cancel order
    print("CANCEL ORDER")
    product = CoinbaseAPI.get_product("BTC-USD")
    base_size = product["base_min_size"]  # make the smallest possible purchase
    stop_price = float(product["price"]) + 100  # +$100 probably so order wont get filled quickly
    limit_price = stop_price + 5  # Plus 5 dollars so the order has a better chance of being filled
    buy_response1 = CoinbaseAPI.stop_limit_stop_limit_gtc(product_id="BTC-USD", side="BUY", base_size=base_size, limit_price=limit_price, stop_price=stop_price, stop_direction="STOP_DIRECTION_STOP_UP", client_order_id="my_id_1")
    time.sleep(1)
    buy_response2 = CoinbaseAPI.stop_limit_stop_limit_gtc(product_id="BTC-USD", side="BUY", base_size=base_size, limit_price=limit_price, stop_price=stop_price, stop_direction="STOP_DIRECTION_STOP_UP", client_order_id="my_id_2")
    print("buy_response: ", buy_response1)
    order_ids = [buy_response1["order_id"], buy_response2["order_id"]]
    print("order_ids: ", order_ids)
    time.sleep(10)
    cancel_response = CoinbaseAPI.cancel_orders(order_ids)
    print("cancel_response: ", cancel_response)


# test_market_buy()
# test_limitgtc_buy()
# test_limitgtd_buy()
# test_stop_limitgtc_buy()
# test_stop_limitgtd_buy()
test_cancel_order()
