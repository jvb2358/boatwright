import logging
from . import Broker
from ..External_Interfaces.Coinbase.Coinbase_Advanced_API import CoinbaseAdvanced as CB
import datetime


strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
class CoinbaseBroker(Broker):
    """
    Coinbase Broker interface
    """

    def __init__(self, broker_api_key=None, broker_api_secret_key=None, broker_name=None, quote_symbol="USD", debug=False):
        super().__init__(key=broker_api_key, secret_key=broker_api_secret_key, broker_name=broker_name, quote_symbol=quote_symbol)
        self.CB = CB.CoinbaseAdvanced(api_key=self.key, api_secret=self.secret_key, debug=debug)
        self.debug = debug

    def market_order(self, order_id, base_symbol, side, size):
        """
        place market order
        """
        product_id = f"{base_symbol}-{self.quote_symbol}"
        side = side.upper()  # coinbase side must be all uppercase BUY or SELL
        if side == "BUY":    
            strudel.info(' side({side}) == "BUY"')
            # quote_size = size i.e. if buying BTC-USD quote size is in USD
            order_response = self.CB.create_market_market_ioc(product_id=product_id, side=side, quote_size=size, client_order_id=order_id)
        elif side == "SELL":
            strudel.info(' side({side}) == "SELL"')
            # base_size = size i.e. if selling BTC-USD base size is in BTC
            order_response = self.CB.create_market_market_ioc(product_id=product_id, side=side, base_size=size, client_order_id=order_id)
        else:
            print("side must be BUY or SELL")
            return None

        if order_response["success"] is False:
            print("market order failure")
            print("failure_reason: ", order_response["failure_reason"])

        order_info = {
            "order_id": order_response["order_id"],
            "order_success": order_response["success"],  # Note: This is the success of the coinbase recieving a correct post_order api call, NOT the succesful fulfilment of the order 
            "order_configuration": {
                "order_type": "market", 
                "product_id": product_id,
                "side": side,
                "size": size,
            }
        }
        strudel.info('Method "market_order" returns "order_info"')
        return order_info

    def limit_order(self, order_id, base_symbol, side, size, limit_price, end_date="gtc", post_only=False):
        """
        place limit order
        """
        product_id = f"{base_symbol}-{self.quote_symbol}"
        if end_date == "gtc":
            strudel.info(' end_date({end_date}) == "gtc"')
            # good til canceled limit order, i.e. order will stay on books until it is either filled or manually canceled by the user  
            order_response = self.CB.create_limit_limit_gtc(product_id, side, size, limit_price, post_only, order_id)

        elif isinstance(end_date, datetime.date):
            strudel.info(' end_date is an instance of datetime.date')
            # good til date limit order, i.e. if order is not filled by expiration date it is cancelled
            order_response = self.CB.create_limit_limit_gtd(product_id, side, size, limit_price, end_date, post_only, order_id)
        else:
            print("end_date must be \"gtc\" or datetime object")
            return None

        if order_response["success"] is False:
            print("market order failure")
            print("failure_reason: ", order_response["failure_reason"])
            return None

        order_info = {
            "order_id": order_response["order_id"],
            "order_success": order_response["success"],  # Note: This is the success of the coinbase recieving a correct post_order api call, NOT the succesful fulfilment of the order 
            "order_configuration": {
                "order_type": "limit", 
                "product_id": product_id,
                "side": side,
                "size": size,
                "limit_price": limit_price,
                "end_date": end_date
            }
        }
        strudel.info('Method "limit_order" returns "order_info"')
        return order_info

    def stop_limit_order(self, order_id, base_symbol, side, size, stop_price, limit_price, stop_direction, end_date="gtc"):
        """
        place stop_limit_order
        """
        product_id = f"{base_symbol}-{self.quote_symbol}"
        if end_date == "gtc":
            strudel.info(' Assign order_response=self.CB.stop_limit_stop_limit_gtc( product_id side size limit_price stop_price stop_direction order_id) because end_date({end_date}) == "gtc"')
            order_response = self.CB.stop_limit_stop_limit_gtc(product_id, side, size, limit_price, stop_price, stop_direction, order_id)

        elif isinstance(end_date, datetime.date):
            strudel.info(' Assign order_response=self.CB.stop_limit_stop_limit_gtd( product_id side size limit_price stop_price stop_direction end_date order_id) because end_date is an instance of datetime.date')
            order_response = self.CB.stop_limit_stop_limit_gtd(product_id, side, size, limit_price, stop_price, stop_direction, end_date, order_id)

        else:
            print("end_date must be \"gtc\" or datetime object")
            return None

        order_info = {
            "order_id": order_response["order_id"],
            "order_success": order_response["success"],  # Note: This is the success of the coinbase recieving a correct post_order api call, NOT the succesful fulfilment of the order 
            "order_configuration": {
                "order_type": "stop_limit", 
                "product_id": product_id,
                "side": side,
                "size": size,
                "limit_price": limit_price,
                "end_date": end_date
            }
        }
        strudel.info('Method "stop_limit_order" returns "order_info"')
        return order_info

    def get_order_status(self, order_id):
        """
        get order status
        """
        response = self.CB.get_order(order_id)["order"]
        status_info = {
            "order_id": response["order_id"],
            "status": response["status"],
            "completion_percentage": response["completion_percentage"],
            "filled_size": response["filled_size"],
            "avg_price": response["average_filled_price"],
            "fee": response["total_fees"]
        }
        strudel.info('Method "get_order_status" returns "status_info"')
        return status_info

    def get_product_info(self, base_symbol):
        """
        get product info
        """
        product_id = f"{base_symbol}-{self.quote_symbol}"
        response = self.CB.get_product(product_id)
        product_info = {
            "product_id": response["product_id"],
            "price": response["price"],
            "volume": response["volume_24h"],
            "base": response["base_display_symbol"],
            "base_size_increment": response["base_increment"],
            "min_base_size": response["base_min_size"],
            "max_base_size": response["base_max_size"],
            "quote": response["quote_display_symbol"],
            "quote_size_increment": response["quote_increment"],
            "min_quote_size": response["quote_min_size"],
            "max_quote_size": response["quote_max_size"],
        }
        strudel.info('Method "get_product_info" returns "product_info"')
        return product_info

    def get_account_balance(self, product):
        """
        get account balance
        """
        account_response = self.CB.get_product_account(product)["account"]
        account_info = {
            "available_balance": account_response["available_balance"]["value"],
            "currency": account_response["available_balance"]["currency"]
        }
        strudel.info('Method "get_account_balance" returns "account_info"')
        return account_info

    def cancel_orders(self, order_ids):
        """
        cancel orders
        """
        cancel_response = self.CB.cancel_orders(order_ids)
        successes = [{"order_id": result["order_id"], "success": result["success"]} for result in cancel_response["results"]]
        strudel.info('Method "cancel_orders" returns "successes"')
        return successes
