import logging
from abc import ABC, abstractmethod
import os
import json
from .Broker import Broker
from ..Orders import *
from ..External_Interfaces.Alpaca.Alpaca_Trading_API import AlpacaTrading
from ..config import config_data


strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
class AlpacaBroker(Broker):
    """
    Alpaca Broker
    """

    def __init__(self, key:str=None, secret_key:str=None, broker_name:str=None, quote_symbol:str="USD", paper:bool=True, debug=False):
        if broker_name is not None:
            strudel.info(' broker_name is not None')
            key = config_data[broker_name]["key"]
            secret_key = config_data[broker_name]["secret"]
        super().__init__(key=key, secret_key=secret_key, broker_name=broker_name, quote_symbol=quote_symbol)
        self.alpaca = AlpacaTrading(api_key=self.key, api_secret=self.secret_key, paper=paper, debug=debug)
        self.debug = debug
    
    def update_aum(self):
        account_response = self.alpaca.retrieve_account()
        self.quote_amount = account_response["cash"]
        self.aum = account_response["equity"]
        return self.aum

    def step(self, data_row):
        """
        actions on each 'step'
        """
        self.open = data_row["open"]
        self.high = data_row["high"]
        self.low = data_row["low"]
        self.close = data_row["close"]
        self.volume = data_row["volume"]
        self.time = data_row["datetime"]

        self.update_open_orders()
        self.update_aum()
    
    def handle_time_in_force(self, time_in_force):
        if time_in_force == "gtc":
            strudel.info(' Return "gtc" because time_in_force({time_in_force}) == "gtc"')
            return "gtc"
        elif time_in_force == "gfd":
            strudel.info(' Return "day" because time_in_force({time_in_force}) == "gfd"')
            return "day"
        elif type(time_in_force) == datetime:
            strudel.info(' type( time_in_force) == datetime')
            # Alpaca does not support good till date. instead it is handled locally by monitoring open orders on each step
            return "gtc"
        
    def market_order(self, order:MarketOrder):
        """
        place market order
        """
        pass
        # if "frac" in order.configuration.keys():
        #     if order.side == "BUY":
        #         order.configuration["size"] = order.configuration["frac"] * self.
        #     elif order.side == "SELL":
        #         order.configuration["size"] = 
        

        # response = self.alpaca.post_order(symbol=order.base_symbol, side=order.side, type="market", time_in_force=self.handle_time_in_force(order.time_in_force), notional="5")
        # print(response)
        # order_id = response["id"]
        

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

    def get_product_info(self, base_symbol):
        """
        """
        asset_info = self.alpaca.get_asset_by_id(base_symbol)


        product_info = {
                "base_symbol": asset_info["symbol"],
                "price": asset["price"],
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
        

    def get_account_balance(self, base_symbol):
        """
        returns user account info for the specified base_symbol (i.e. how much BTC user has)::
        """
        asset_response = self.alpaca.get_an_open_position(base_symbol)
        if "code" in asset_response.keys():
            strudel.info(' "code" in asset_response.keys()')
            if asset_response["message"] == 'position does not exist':
                strudel.info(' Assign available_balance=0 because asset_response["message"] == "position does not exist"')
                available_balance = 0
        else:
            strudel.info(' Assign available_balance=asset_response["qty"] because "code" not in asset_response.keys()')
            available_balance = asset_response["qty"]

        account_info = {
                "available_balance": asset_response["qty"],
                "currency": self.quote_symbol
            }
        strudel.info('Method "get_account_balance" returns "account_info"')
        return account_info

    @abstractmethod
    def cancel_order(self, order_id):
        """
        cancels an open order
        returns "success" or "fail"
        """
        pass
