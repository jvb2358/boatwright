from abc import ABC, abstractmethod
import os
import json
from ..Orders import *
from ..config import config_data
from ..Orders import Order
import asyncio


class Broker():
    """
    standardized class of broker interactions (place orders, check order, check accounts etc)

    .. Note::
        supported broker functionality:
        * orders -  market, limit, stop and trailing 
        * time_in_force - good till cancelled "gtc", good for day "gfd", good till date (indicated by datetime object)
    
    :param key: API key (for live brokers), alternatively can provide broker_name
    :param secret_key: API secret key (for live brokers), alternatively can provide broker_name
    :param broker_name: (optional) providing the broker name will load the broker parameters from ~/boatwright/config.json
    :param quote_symbol: brokers reference currency, defaults to "USD"
    :param debug: boolean toggle to print debugging information to terminal
    :ivar orders: dictionary of orders, fills during a :class:`Backtest` or :class:`LiveExecution`
    :ivar assets: dictionary of asset information, fills during a :class:`Backtest` or :class:`LiveExecution` run
    :ivar listeners: list of listeners to be updated with orders

    ::

        orders = {
            "OPEN": {order_id: open order, ...}, 
            "PARTIALLY_FILLED": {order_id: partially_filled order, ...},  
            "FILLED": {order_id: filled order, ...},  
            "CANCELLED": {order_id: cancelled order, ...},  
            "FAILED": {order_id: failed order, ...}  
        }
    
    ::

        assets = {
            "symbol1": {
                "qty": float, amount of asset owned
                "allocated_cash": float, amount of cash allocated for buying this asset
                "datetime": datetime, time of most recent bar
                "open": float, open price of asset
                "high": float, high price of asset
                "low": float, low price of asset
                "close": float, close price of asset
                "volume": float, volume of asset
                },
            ...
        }

    """

    def __init__(self, key=None, secret_key=None, broker_name=None, quote_symbol:str="USD", debug:bool=False):
        self.key = key
        self.secret_key = secret_key
        if broker_name is not None:
            key = config_data[broker_name]["key"]
            secret_key = config_data[broker_name]["secret"]
        self.quote_symbol = quote_symbol
        self.orders = {
            "OPEN": {},
            "PARTIALLY_FILLED": {},
            "FILLED": {},
            "CANCELLED": {},
            "FAILED": {}
        }
        self.assets = {}
        self.listeners = []
        self.debug = debug
        self.update_aum()
    
    def set_asset_allocation(self, symbol:str, allocated_frac:float):
        """
        sets the allocated cash for the asset

        :param symbol: asset symbol e.g. "BTC" or "AAPL"
        :param allocated_frac: fraction of total aum to allocate to this asset
        """
        assert(allocated_frac <= 1), "allocated_frac must be <= 1"
        assert(allocated_frac >= 0), "allocated_frac must be >= 0"

        # if symbol is not in the assets dict, initialize it, assuming no equity and 0 price...
        # This will just be a placeholder until the first bar is received, and should not affect any calculations
        if symbol not in self.assets:
            self.assets[symbol] = {"qty": 0, "close": 0}

        asset_equity = self.assets[symbol]["close"] * self.assets[symbol]["qty"]
        self.assets[symbol]["allocated_cash"] = (allocated_frac * self.aum) - asset_equity
        # protect against an intial broker state that where there is more qty of an asset than the split_dict indicates:
        if self.assets[symbol]["allocated_cash"] < 0:
            self.assets[symbol]["allocated_cash"] = 0
        # protect against over allocating cash
        elif self.assets[symbol]["allocated_cash"] > self.cash:
            self.assets[symbol]["allocated_cash"] = self.cash

    def notify_listeners(self, order:Order):
        """
        puts the given order in each listeners queue

        :param order: order to be placed in the listeners queue
        """
        for listener in self.listeners:
            listener.queue.put_nowait(order)
    

    def register_listener(self, listener):
        """
        register a listener to be updated with orders

        :param listener: listener object
        """
        if not hasattr(listener, 'run') or not callable(listener.run):
            raise TypeError("Listener must have a 'run' method")
        if not hasattr(listener, 'queue') or not isinstance(listener.queue, asyncio.Queue):
            raise TypeError("Listener must have a attribute queue of type asyncio.Queue")
        self.listeners.append(listener)


    def get_order(self, order_id:str):
        for status, dict in self.orders.items():
            if order_id in dict.keys():
                return dict[order_id]
        raise Warning(f"order_id: {order_id} not found in orders")
        
    
    # @abstractmethod
    def step(self, symbol, bar):
        """
        actions on each 'step' through a backtest, or live execution
        :return: None
        """
        self.assets[symbol]["open"] = float(bar["open"])
        self.assets[symbol]["high"] = float(bar["high"])
        self.assets[symbol]["low"] = float(bar["low"])
        self.assets[symbol]["close"] = float(bar["close"])
        self.assets[symbol]["volume"] = float(bar["volume"])
        self.assets[symbol]["datetime"] = bar["datetime"]

        self.update_open_orders()
        self.update_aum()

    # ------------------------ ACCOUNTS ------------------------
    
    @abstractmethod
    def update_aum(self):
        """
        update values for cash, stock/crypto/forex etc assets, and total aum
        :return: None
        """
        pass
    
    @abstractmethod
    def get_account_balance(self, base_symbol:str):
        """
        :param base_symbol: e.g. "BTC" or "AAPL"
        :return: account info for the specified base_symbol (e.g. how much BTC does user have)

        ::

            account_info = {
                "available_balance": account_response["available_balance"]["value"],
                "currency": account_response["available_balance"]["currency"]
            }
        """
        pass

    # ------------------------ ORDERS ------------------------

    def place_order(self, order:Order):
        """
        handles the order according to its type, MARKET, LIMIT, STOP or TRAILING

        :param order: order to be placed
        """
        if self.debug: print(f"placing {order.type} {order.side} order: {order.order_id}")
        
        # set time opened if not already set
        if order.time_opened is None:
            order.time_opened = self.assets[order.symbol]["datetime"]

        # remove the order from the orders dict e.g. remove the order from the OPEN orders dict
        if order.order_id in self.orders[order.status].keys():
            self.orders[order.status].pop(order.order_id)

        # place order with broker
        if order.type == "MARKET":
           self.market_order(order)
        elif order.type == "LIMIT":
            self.limit_order(order)
        elif order.type == "STOP":
            self.stop_order(order)
        elif order.type == "TRAILING":
            self.trailing_order(order)
        
        # write order to the orders dict
        self.orders[order.status][order.order_id] = order # add order to broker objects dictionary of orders
    
    @abstractmethod
    def update_open_orders(self):
        """
        checks open orders to see if order get triggered, or was filled etc
        """
        pass

    @abstractmethod
    def market_order(self, order:MarketOrder):
        """
        place market order
        """
        pass

    @abstractmethod
    def limit_order(self, order:LimitOrder):
        """
        place limit order
        """
        pass

    @abstractmethod
    def stop_order(self, order:StopOrder):
        """
        place stop order
        """
        pass

    @abstractmethod
    def trailing_order(self, order:TrailingOrder):
        """
        place trailing stop order
        """
        pass

    @abstractmethod
    def get_order_info(self, order_id:str):
        """
        :param order_id: identifying string
        :return: :class:`dict` or order info
        
        ::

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
    def cancel_order(self, order_id):
        """
        cancels an open order
        returns "success" or "fail"
        """
        pass
    
    # ------------------------ ASSET INFORMATION ------------------------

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
