import logging
from .Broker import Broker
from ..Orders.Order import *
import os
import json
import pandas as pd
import uuid
from ..config import config_data
import numpy as np
import random

strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
class BacktestBroker(Broker):
    """
    Broker class for backtesting, containing models for how different orders would be filled.

    :param broker_name: if not None, loads the other parameters from config_data
    :param maker_fee: percent fee to post a trade
    :param taker_fee: percent fee to take a trade
    :param slippage: percent price slip, upward for buys, downward for sells, for market orders 
    :param order_pf_factor: For limit order, manipulates the gaussian distribution 
    :param quote_symbol: reference currency of account, e.g. "USD"
    :param starting_aum: starting value of total 'assets under managment' in reference currency
    """

    def __init__(self, broker_name=None, maker_fee:float=0.4, taker_fee:float=0.6, slippage:float=25, order_pf_factor:float=1, quote_symbol:str="USD", starting_aum:float=1000):
        super().__init__(key=None, secret_key=None, broker_name=None, quote_symbol=quote_symbol)
        self.maker_fee = maker_fee / 100
        self.taker_fee = taker_fee / 100
        self.slippage = slippage / 200
        self.order_pf_factor = order_pf_factor
        if broker_name is not None:
            # retrieve fee and slippage configuration from config_data file
            self.maker_fee = config_data[broker_name][maker_fee]
            self.taker_fee = config_data[broker_name][taker_fee]
            self.slippage = config_data[broker_name][slippage]
        self.starting_aum = starting_aum
        self.reset()
    
    def reset(self):
        """
        resets product amounts to 0, base amount to starting aum, and aum to starting aum, clears orders
        """
        self.aum = self.starting_aum 
        self.quote_amount = self.starting_aum # USD
        self.base_amount = 0 # BTC etc
        self.orders = {
            "OPEN": {},
            "PARTIALLY_FILLED": {},
            "FILLED": {},
            "CANCELLED": {},
            "FAILED": {}
        }

    def update_aum(self):
        self.aum = self.quote_amount + (self.base_amount * self.close)
        return self.aum
    
    def update_open_orders(self):
        """
        checks orders in orders["OPEN"] if any expire or trigger
        """
        open_orders = list(self.orders["OPEN"].keys())
        for o_id in open_orders:
            order = self.orders["OPEN"][o_id]
            if order.time_opened == self.time:
                strudel.info(' order.time_opened == self.time')
                # orders shouldn't be placed in the same 'bar' they are placed, that would be unrealistic.
                continue
            elif order.expired(self.time):
                self.orders["OPEN"].pop(order.order_id)
                order.status = "FAILED"
                order.info = {
                    "order_id": order.order_id,
                    "status": "FAILED",
                    "time_opened": order.time_opened,
                    "time_closed": self.time,
                    "reason": "expired"
                }
                self.orders["FAILED"][order.order_id] = order
            else:
                strudel.info(' Call self.place_order( order) because order.expired( self.time) is False ')
                self.place_order(order)

    # ----------------------------- MARKET ORDER -----------------------------
    def market_order(self, order:MarketOrder):
        """
        place market order
        """ 
        if order.time_opened == self.time:
            strudel.info(' order.time_opened == self.time')
            # orders shouldn't be placed in the same 'bar' they are placed, that would be unrealistic.
            return

        if order.side == "BUY":
            # simple model for what avg price will be:
            price = self.low + (0.5 + self.slippage) * (self.high - self.low)

            # size = quote_size i.e. USD
            if "frac" in order.configuration.keys():
                strudel.info(' Assign order.configuration["size"]=order.configuration["frac"] BinOp self.quote_amount because "frac" in order.configuration.keys()')
                order.configuration["size"] = order.configuration["frac"] * self.quote_amount
            size = order.configuration["size"]

            product_info = self.get_product_info(order.symbol)
            base_increment = float(product_info["base_size_increment"])
            bought_base_amount = base_increment * int((size / price) / base_increment)
            cost = bought_base_amount * price
            fee = self.taker_fee * cost
            if (cost+fee) > self.quote_amount:
                # insufficient funds, fail the order
                order.status = "FAILED"
                order.info = {"reason":"insufficient quote amount"}

            else:
                self.quote_amount = self.quote_amount - cost - fee
                self.base_amount = self.base_amount + bought_base_amount
                order.status = "FILLED"

                fill_info = {
                    "order_id": order.order_id,
                    "status": "FILLED",
                    "time_opened": order.time_opened,
                    "time_closed": self.time,
                    "completion_percentage": 100,
                    "filled_size": bought_base_amount,
                    "avg_price": price,
                    "fee": fee
                }
                order.info = fill_info
                
        elif order.side == "SELL":
            # simple model for what avg price will be:
            price = self.low + (0.5 - self.slippage) * (self.high - self.low)

            # size = base_size i.e. if selling BTC-USD base size is in BTC
            if "frac" in order.configuration.keys():
                strudel.info(' Assign order.configuration["size"]=order.configuration["frac"] BinOp self.base_amount because "frac" in order.configuration.keys()')
                order.configuration["size"] = order.configuration["frac"] * self.base_amount
            size = order.configuration["size"]

            cost = size * price
            fee = self.taker_fee * cost
            if size > self.base_amount:
                # insufficent base amount error
                order.status = "FAILED"
                order.info = {"reason":"insufficient base amount"}
            else:
                self.base_amount = self.base_amount - size
                self.quote_amount = self.quote_amount + cost-fee
                order.status = "FILLED"
                fill_info = {
                    "order_id": order.order_id,
                    "status": "FILLED",
                    "time_opened": order.time_opened,
                    "time_closed": self.time,
                    "completion_percentage": 100,
                    "filled_size": size,
                    "avg_price": price,
                    "fee": fee
                }
                order.info = fill_info

        order.time_closed = self.time
        self.orders[order.order_id] = order

    # ----------------------------- LIMIT ORDER -----------------------------
    def limit_order_distribution(self, x):
        candle = [self.open, self.high, self.low, self.close]
        mean = np.mean(candle)
        std_dev = np.std(candle) / self.order_pf_factor
        strudel.info('Return np.exp( -x({x}) BinOp mean({mean}) BinOp 2 BinOp 2 BinOp std_dev({std_dev}) BinOp 2)')
        return np.exp(-((x - mean) ** 2) / (2 * std_dev ** 2))

    def limit_order(self, order:LimitOrder):
        """
        place limit order
        """
        if order.time_opened == self.time:
            strudel.info(' order.time_opened == self.time')
            # orders shouldn't be placed in the same 'bar' they are placed, that would be unrealistic.
            return None

        if not order.triggered(self.open, self.high, self.low, self.close, self.volume):
            strudel.info(' order.triggered( self.open self.high self.low self.close self.volume) is False ')
            # order not triggered, just leave it be
            return None

        price = order.configuration["limit_price"]
        
        # probability that the orders executes based on gaussian distribution about OHLC data
        probability = self.limit_order_distribution(price)
        if random.random() > probability:
            # random.random returns a random number [0,1]
            # so if order has a 70% chance, and np.random is greater than 0.7, then order doesnt execute
            return None

        if order.side == "BUY":
            # size = quote_size i.e. USD
            if "frac" in order.configuration.keys():
                strudel.info(' Assign order.configuration["size"]=order.configuration["frac"] BinOp self.quote_amount because "frac" in order.configuration.keys()')
                order.configuration["size"] = order.configuration["frac"] * self.quote_amount
            size = order.configuration["size"]

            product_info = self.get_product_info(order.symbol)
            base_increment = float(product_info["base_size_increment"])
            bought_base_amount = base_increment * int((size / price) / base_increment)
            cost = bought_base_amount * price
            fee = self.maker_fee * cost
            if (cost+fee) > self.quote_amount:
                # insufficient funds, fail the order
                order.status = "FAILED"
                order.info = {"reason":"insufficient quote amount"}
            else:
                self.quote_amount = self.quote_amount - cost - fee
                self.base_amount = self.base_amount + bought_base_amount
                order.status = "FILLED"

                fill_info = {
                    "order_id": order.order_id,
                    "status": "FILLED",
                    "time_opened": order.time_opened,
                    "time_closed": self.time,
                    "completion_percentage": 100,
                    "filled_size": bought_base_amount,
                    "avg_price": price,
                    "fee": fee
                }
                order.info = fill_info
        
        elif order.side == "SELL":
            # size = base_size i.e. if selling BTC-USD base size is in BTC
            if "frac" in order.configuration.keys():
                strudel.info(' Assign order.configuration["size"]=order.configuration["frac"] BinOp self.base_amount because "frac" in order.configuration.keys()')
                order.configuration["size"] = order.configuration["frac"] * self.base_amount
            size = order.configuration["size"]

            cost = size * price
            fee = self.maker_fee * cost
            if size > self.base_amount:
                # insufficent base amount error
                order.status = "FAILED"
                order.info = {"reason":"insufficient base amount"}
            else:
                self.base_amount = self.base_amount - size
                self.quote_amount = self.quote_amount + cost-fee
                order.status = "FILLED"
                fill_info = {
                    "order_id": order.order_id,
                    "status": "FILLED",
                    "time_opened": order.time_opened,
                    "time_closed": self.time,
                    "completion_percentage": 100,
                    "filled_size": size,
                    "avg_price": price,
                    "fee": fee
                }
                order.info = fill_info
        order.time_closed = self.time

    # ----------------------------- STOP ORDER -----------------------------
    def stop_order(self, order:StopOrder):
        """
        place stop limit order
        """
        if order.time_opened == self.time:
            strudel.info(' order.time_opened == self.time')
            # orders shouldn't be placed in the same 'bar' they are placed, that would be unrealistic.
            return
        
        if order.triggered(self.close):
            order.configuration["order"].time_opened = self.time
            self.place_order(order.configuration["order"])
            # This might not be right, but I'm considering the stop order "filled" once it hits the target price.
            # if this is a stop limit order, the limit order may not execute immediately
            order.status = "FILLED"
            fill_info = {
                "stop_order_id": order.order_id,
                "triggered_order_id": order.configuration["order"].order_id,
                "status": "FILLED",
                "time_opened": order.time_opened,
                "time_closed": self.time,
            }
            order.info = fill_info
            order.time_closed = self.time
    
    # ----------------------------- TRAILING ORDER -----------------------------
    def trailing_order(self, order:TrailingOrder):
        """
        place trailing stop order
        """
        if order.time_opened == self.time:
            strudel.info(' order.time_opened == self.time')
            # orders shouldn't be placed in the same 'bar' they are placed, that would be unrealistic.
            return
        
        if order.triggered(self.close):
            order.configuration["order"].time_opened = self.time
            self.place_order(order.configuration["order"])
            order.status = "FILLED"
            fill_info = {
                "stop_order_id": order.order_id,
                "triggered_order_id": order.configuration["order"].order_id,
                "status": "FILLED",
                "time_opened": order.time_opened,
                "time_closed": self.time,
            }
            order.info = fill_info
            order.time_closed = self.time

    def get_order_info(self, order_id):
        """
        returns order , corresponding the to order status. i.e. filled order info will have avg_price, cost, fee, filled size etc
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
        strudel.info('Method "get_product_info" returns "product_info"')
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
            strudel.info(' Assign account_info=Dict in If condition. because product == self.quote_symbol')
            account_info = {
                "available_balance": self.quote_amount,
                "currency": self.quote_symbol
            }
        else:
            strudel.info(' Assign account_info=Dict in If condition. because product == self.quote_symbol')
            account_info = {
                "available_balance": self.base_amount,
                "currency": product
            }
        strudel.info('Method "get_account_balance" returns "account_info"')
        return account_info

    def cancel_order(self, order_id):
        """
        cancels an open order
        returns "success" or "fail"
        """
        if self.orders["OPEN"][order_id]:
            o = self.orders["OPEN"][order_id]
            o.status = "CANCELLED"
            self.orders["OPEN"].pop(order_id)
            self.orders["CANCELLED"][order_id] = o
            return "success"
        else:
            strudel.info(' Return "fail" because Condition: not (self.orders["OPEN"][order_id])')
            return "fail"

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
        strudel.info('Method "calc_base_size" returns "base_size"')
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
        strudel.info('Method "calc_quote_size" returns "quote_size"')
        return quote_size
