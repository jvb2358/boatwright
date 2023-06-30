from abc import ABC, abstractmethod
import os
import json


class Broker():
    """
    standardized class of broker interactions (make orders, check order, check accounts etc)
    In this way order schemas and strategies can be made independant of the broker
    """

    def __init__(self, key=None, secret_key=None, broker_name=None, quote_symbol:str="USD"):
        self.key = key
        self.secret_key = secret_key
        if broker_name is not None:
            # load from auth_keys
            auth_file = open(os.path.dirname(__file__) + '/../../../auth_keys.json')
            auth_data = json.load(auth_file)
            self.key = auth_data[broker_name]["key"]
            self.secret_key = auth_data[broker_name]["secret"]
        self.quote_symbol = quote_symbol
    
    def place_order(self, order):
        # takes an order (see Orders.Orders.py) and the current price
        # reads order type side etc, and places the appropriate order 
        # adds any broker response to order.info 

        if order.type == "MARKET" and order.side == "BUY":
            if "frac" in order.configuration.keys():
                # buy with given fration of available base amount
                order.configuration["size"] = self.calc_quote_size(base_symbol=order.base_symbol, quote_symbol=order.product_symbol, frac=order.configuration["frac"])
            order.info = self.market_order(order.order_id, order.product_id, order.side, order.configuration["size"])

        elif order.type == "MARKET" and order.side == "SELL":
            if "frac" in order.configuration.keys():
                # sell with given fration of available product amount
                order.configuration["size"] = self.calc_base_size(base_symbol=order.base_symbol, quote_symbol=order.product_symbol, frac=order.configuration["frac"])
                
            order.info = self.market_order(order.order_id, order.product_id, order.side, order.configuration["size"])

        elif order.type == "LIMIT" and order.side == "BUY":
            order.info = self.limit_order(order.order_id, order.product_id, order.side, size, limit_price, end_date, post_only)

        elif order.type == "LIMIT" and order.side == "SELL":
            order.info = self.limit_order(order.order_id, order.product_id, order.side, order.size, limit_price, end_date, post_only)

        elif order.type == "STOP":
            if "target_percent" in order.configuration.keys():
                order.configuration["target_price"] = price * order.configuration["target_percent"] / 100
            order.info = self.stop_order(order)
        
        if order.info["order_success"] is False:
            order.status = "FAILED"

    """
    For market, limit, stop limit order, each method returns an order info dictionary as::

        order_info = {
                "order_id": order_response["order_id"],
                "order_success": order_response["success"],  # Note: This is the success of the coinbase recieving a correct post_order api call, NOT the succesful fulfillment of the order 
                "response": order_response["success_response" or "error_reponse"],  # details why an order succeeded or failed etc
            }
    """

    @abstractmethod
    def market_order(self, order_id, product_id, side, size):
        """
        place market order
        """
        pass

    @abstractmethod
    def limit_order(self, order_id, product_id, side, size, limit_price, end_date, post_only):
        """
        place limit order
        """
        pass

    @abstractmethod
    def stop_limit_order(self, order_id, product_id, side, size, stop_price, limit_price, stop_direction, end_date):
        """
        place stop limit order
        """
        pass

    @abstractmethod
    def get_order_info(self, order_id):
        """
        returns order info, corresponding the to order status. i.e. filled order info will have avg_price, cost, fee, filled size etc
        returns order info::

            order_info = {
                "order_id": order_status["order_id"],
                "status": order_status["status"],
                "time_opened": ,
                "time_closed": ,
                "completion_percentage": order_status["completion_percentage"],
                "filled_size": order_status["filled_size"],
                "avg_price": order_status["average_filled_price"],
                "fee": order_status["total_fees"]
            }
        """
        pass

    @abstractmethod
    def get_product_info(self, product_id):
        """
        returns product info as::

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
        """
        pass
    
    @abstractmethod
    def get_aum(self):
        pass

    @abstractmethod
    def get_account_balance(self, product):
        """
        returns user account info for the specified product (i.e. how much BTC does user have)::

            account_info = {
                "available_balance": account_response["available_balance"]["value"],
                "currency": account_response["available_balance"]["currency"]
            }
        """
        pass

    @abstractmethod
    def cancel_order(self, order_id):
        """
        cancels an open order
        returns "success" or "fail"
        """
        pass

    def calc_base_size(self, base_symbol, quote_symbol, frac=1):
        """
        calculates the frac * available_base_amount truncated to base_increment
        where, if product_id=BTC-USD, base_symbol=BTC, quote_symbol=USD
        """
        assert (frac >= 0 and frac <= 1),f"frac: {frac} must be between 0 and 1"

        product_id = base_symbol + "-" + quote_symbol
        available = float(self.get_account_balance(base_symbol)["available_balance"])
        product_info = self.get_product_info(product_id)
        base_increment = float(product_info["base_size_increment"])
        base_size = base_increment * int(frac * available / base_increment)
        return base_size

    def calc_quote_size(self, base_symbol, quote_symbol, frac=1):
        """
        calculates the frac * (available_quote_amount) worth of product truncated to quote_increment
        where, if product_id=BTC-USD, base_symbol=BTC, quote_symbol=USD
        """
        assert (frac >= 0 and frac <= 1),f"frac: {frac} must be between 0 and 1"

        product_id = base_symbol + "-" + quote_symbol
        available = float(self.get_account_balance(quote_symbol)["available_balance"])
        product_info = self.get_product_info(product_id)
        quote_size_increment = float(product_info["quote_size_increment"])
        quote_size = quote_size_increment * int(frac * available / quote_size_increment)
        return quote_size
