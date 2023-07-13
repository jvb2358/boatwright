from .Broker import Broker
from ..Orders.Order import *
import os
import json
import pandas as pd
import uuid

class BacktestBroker(Broker):
    """
    Broker class for backtesting, containing models for how different orders would be filled.
    """

    def __init__(self, key=None, secret_key=None, broker_name=None, maker_fee=0.004, taker_fee=0.006, slippage=0.01, quote_symbol="USD", starting_aum=1000):
        super().__init__(key=key, secret_key=secret_key, broker_name=broker_name, quote_symbol=quote_symbol)
        self.maker_fee = maker_fee
        self.taker_fee = taker_fee
        self.slippage = slippage
        self.starting_aum = starting_aum
        self.reset()
    
    def reset(self):
        """
        resets product amounts to 0, base amount to starting aum, and aum to starting aum, clears orders
        """
        self.aum = self.starting_aum
        self.quote_amount = self.starting_aum # USD
        self.base_amount = 0 # BTC etc
        self.orders = {}
    
    def step(self, data_row):
        """
        actions on each 'step' through the backtest
        """
        self.open = data_row["open"]
        self.high = data_row["high"]
        self.low = data_row["low"]
        self.close = data_row["close"]
        self.volume = data_row["volume"]
        self.time = data_row["timestamp"]

        self.update_open_orders()
        self.get_aum()

    def get_aum(self):
        self.aum = self.quote_amount + (self.base_amount * self.close)
        return self.aum
    
    def update_open_orders(self):
        """
        check each order in self.pending_orders to see if any are triggered by the new price
        """
        open_orders = [order for order_id, order in self.orders.items() if order.status == "OPEN"]
        for order in open_orders:
            if order.type == "STOP":
                if order.triggered(self.close):
                    self.place_order(order.configuration["order"])
                    # triggered_orders.append(order["configuration"]["order"])
                    self.pending_orders.remove(order)
                    order.status = order.configuration["order"].status
                    return order

            elif order.type == "LIMIT":
                # need to make limit orders still... bummer
                pass
        return None
        # if not triggered_orders:
        #     # empty list --> no triggered orders, return None
        #     return None
        # else:
        #     return triggered_orders
    
    """
    For market, limit, stop limit order, each method returns an order info dictionary as::

        order_info = {
                "order_id": order_response["order_id"],
                "order_success": order_response["success"],  # Note: This is the success of the coinbase recieving a correct post_order api call, NOT the succesful fulfillment of the order 
                "order_configuration": {
                    "order_type": "market", 
                    "product_id": product_id,
                    "side": side,
                    "size": size,
                }
            }
    """

    def market_order(self, order_id, base_symbol, side, size):
        """
        place market order
        """ 

        # create an order for the Broker's order list
        broker_order = marketOrder(base_symbol, side, time_opened=self.time, size=size)

        

        side = side.upper()
        if side == "BUY":
            # simple model for what avg price will be:
            price = self.low + (0.5 + self.slippage) * (self.high - self.low)

            # size = quote_size i.e. USD
            product_info = self.get_product_info(base_symbol)
            base_increment = float(product_info["base_size_increment"])
            bought_base_amount = base_increment * int((size / price) / base_increment)
            cost = bought_base_amount * price
            fee = self.taker_fee * cost
            if (cost+fee) > self.quote_amount:
                # insufficient funds, fail the order
                response = {
                    "order_id": broker_order.order_id,
                    "order_success": False,
                    "reason": "insufficient quote amount"
                }
                broker_order.status = "FAILED"
                broker_order.info = {"reason":"insufficient quote amount"}
            else:
                self.quote_amount = self.quote_amount - cost - fee
                self.base_amount = self.base_amount + bought_base_amount
                broker_order.status = "FILLED"

                fill_info = {
                    "order_id": broker_order.order_id,
                    "status": "FILLED",
                    "time_opened": self.time,
                    "time_closed": self.time,
                    "completion_percentage": 100,
                    "filled_size": bought_base_amount,
                    "avg_price": price,
                    "fee": fee
                }
                broker_order.info = fill_info

                response = {
                    "order_id": broker_order.order_id,
                    "order_success": True,
                    "reason": "success"
                }
                
        elif side == "SELL":
            # simple model for what avg price will be:
            price = self.low + (0.5 - self.slippage) * (self.high - self.low)

            # size = base_size i.e. if selling BTC-USD base size is in BTC
            cost = size * price
            fee = self.taker_fee * cost
            if size > self.base_amount:
                # insufficent base amount error
                response = {
                    "order_id": broker_order.order_id,
                    "order_success": False,
                    "reason": "insufficient base amount"
                }
                broker_order.status = "FAILED"
                broker_order.info = {"reason":"insufficient base amount"}
            else:
                self.base_amount = self.base_amount - size
                self.quote_amount = self.quote_amount + cost-fee
                broker_order.status = "FILLED"
                fill_info = {
                    "order_id": broker_order.order_id,
                    "status": "FILLED",
                    "time_opened": self.time,
                    "time_closed": self.time,
                    "completion_percentage": 100,
                    "filled_size": size,
                    "avg_price": price,
                    "fee": fee
                }
                broker_order.info = fill_info

                response = {
                    "order_id": broker_order.order_id,
                    "order_success": True,
                    "reason": "success"
                }
        else:
            # raise an error
            print("side must be BUY or SELL")
            return None

        broker_order.time_closed = self.time
        self.orders[broker_order.order_id] = broker_order
        return response

    def limit_order(self, order_id, base_symbol, side, size, limit_price, end_date, post_only):
        """
        place limit order
        """
        if side == "BUY":
            # create an order for the Broker's order list
            broker_order = limit_order(base_symbol, side, time_opened=self.time, size=size)

        elif side == "SELL":
            broker_order = limit_order(base_symbol, side, time_opened=self.time, size=size)
        return None

    def stop_limit_order(self, order_id, base_symbol, side, size, stop_price, limit_price, stop_direction, end_date):
        """
        place stop limit order
        """
        pass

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
        return self.orders[order_id].info

    def get_product_info(self, base_symbol):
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
        # NOTE: This introduces error into the backtest. Should really, pull product info from broker, and store it as meta data with candle data in the database
        
        quote_size_increment = 0.01
        fraction = quote_size_increment / self.close
        base_size_increment = 1
        while fraction < 1:
            fraction = fraction*10
            base_size_increment = base_size_increment/10
        
        product_info = {
                "product_id": f"{base_symbol}-{self.quote_symbol}",
                "price": self.close,
                "volume": self.volume,
                "base": base_symbol,
                "base_size_increment": base_size_increment,
                "min_base_size": base_size_increment*100,
                "max_base_size": base_size_increment*100*10000,
                "quote": self.quote_symbol,
                "quote_size_increment": quote_size_increment,
                "min_quote_size": quote_size_increment*100,
                "max_quote_size": quote_size_increment*100*10000,
            }
        return product_info

    def get_account_balance(self, product):
        """
        returns user account info for the specified product (i.e. how much BTC does user have)::

            account_info = {
                "available_balance": account_response["available_balance"]["value"],
                "currency": account_response["available_balance"]["currency"]
            }
        """
        if product == self.quote_symbol:
            account_info = {
                "available_balance": self.quote_amount,
                "currency": self.quote_symbol
            }
        else:
            account_info = {
                "available_balance": self.base_amount,
                "currency": product
            }
        return account_info

    def cancel_order(self, order_id):
        """
        cancels an open order
        returns "success" or "fail"
        """
        pass

    def calc_base_size(self, base_symbol, quote_symbol, frac=1):
        """
        calculates the frac * (available_account_balance) truncated to base_increment
        """
        if frac < 0 or frac > 1:
            print("frac must be between 0 and 1")
            return None

        product_id = base_symbol + "-" + quote_symbol
        available = float(self.get_account_balance(base_symbol)["available_balance"])
        product_info = self.get_product_info(product_id)
        base_increment = float(product_info["base_size_increment"])
        base_size = base_increment * int(frac * available / base_increment)
        return base_size

    def calc_quote_size(self, base_symbol, quote_symbol, frac=1):
        """
        calculates the frac * (available_account_balance) truncated to quote_increment
        """
        if frac < 0 or frac > 1:
            print("frac must be between 0 and 1")
            return None

        product_id = base_symbol + "-" + quote_symbol
        available = float(self.get_account_balance(quote_symbol)["available_balance"])
        product_info = self.get_product_info(product_id)
        quote_increment = float(product_info["quote_size_increment"])
        quote_size = quote_increment * int(frac * available / quote_increment)
        return quote_size
