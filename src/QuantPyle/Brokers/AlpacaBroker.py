from abc import ABC, abstractmethod
import os
import json
from Broker import Broker
from ..Orders import *
from broker_APIs.Alpaca_Trading_API import AlpacaTrading


class AlpacaBroker(Broker):
    """
    Alpaca Broker
    """

    def __init__(self, key:str=None, secret_key:str=None, broker_name:str=None, quote_symbol:str="USD", paper:bool=True, debug=False):
        super().__init__(key=key, secret_key=secret_key, broker_name=broker_name, quote_symbol=quote_symbol)
        self.alpaca = AlpacaTrading(api_key=self.key, api_secret=self.secret_key, paper=paper, debug=debug)
        self.debug = debug

    def step(self, data_row):
        """
        actions on each 'step', 
        """
        self.open = data_row["open"]
        self.high = data_row["high"]
        self.low = data_row["low"]
        self.close = data_row["close"]
        self.volume = data_row["volume"]
        self.time = data_row["datetime"]

        self.update_open_orders()
        self.get_aum()
        
    def market_order(self, order:MarketOrder):
        """
        place market order
        """
        response = self.alpaca.post_order(symbol=order.base_symbol, side=order.side, type="market", time_in_force="gtc", notional="5")
        print(response)
        order_id = response["id"]
        

    @abstractmethod
    def limit_order(self, order:LimitOrder):
        """
        place limit order
        """
        pass

    @abstractmethod
    def stop_order(self, order:StopOrder):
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
    def get_product_info(self, base_symbol):
        """
        returns product info as::

            product_info = {
                "base_symbol": response["base_symbol"],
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
    def get_account_balance(self, base_symbol):
        """
        returns user account info for the specified base_symbol (i.e. how much BTC does user have)::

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

    def calc_base_size(self, base_symbol, frac=1):
        """
        calculates the frac * available_base_amount truncated to base_increment
        where, if base_symbol=BTC-USD, base_symbol=BTC, quote_symbol=USD
        """
        assert (frac >= 0 and frac <= 1),f"frac: {frac} must be between 0 and 1"

        available = float(self.get_account_balance(base_symbol)["available_balance"])
        product_info = self.get_product_info(base_symbol)
        base_increment = float(product_info["base_size_increment"])
        base_size = base_increment * int(frac * available / base_increment)
        return base_size

    def calc_quote_size(self, base_symbol, quote_symbol, frac=1):
        """
        calculates the frac * (available_quote_amount) worth of product truncated to quote_increment
        where, if base_symbol=BTC-USD, base_symbol=BTC, quote_symbol=USD
        """
        assert (frac >= 0 and frac <= 1),f"frac: {frac} must be between 0 and 1"

        base_symbol = base_symbol + "-" + quote_symbol
        available = float(self.get_account_balance(quote_symbol)["available_balance"])
        product_info = self.get_product_info(base_symbol)
        quote_size_increment = float(product_info["quote_size_increment"])
        quote_size = quote_size_increment * int(frac * available / quote_size_increment)
        return quote_size
