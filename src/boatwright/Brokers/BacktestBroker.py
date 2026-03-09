from .Broker import Broker
from ..Orders.Order import *
import os
import json
import pandas as pd
import uuid
from ..config import config_data
import numpy as np
import random
import asyncio

class BacktestBroker(Broker):
    """
    Broker class for backtesting, containing models for how different orders would be filled.

    :param broker_name: if not None, loads the other parameters from config_data
    :param maker_fee: percent fee to post a trade
    :param taker_fee: percent fee to take a trade
    :param slippage: percent price slips, upward for buys, downward for sells relative to high and low of bar (for market orders only)
    :param order_pf_factor: For limit orders, manipulates the gaussian distribution 
    :param quote_symbol: reference currency of account, e.g. "USD"
    :param starting_aum: starting value of total 'assets under managment' in reference currency
    :param debug: boolean toggle to print debugging information
    """

    def __init__(self, broker_name=None, maker_fee:float=0.4, taker_fee:float=0.6, slippage:float=25, order_pf_factor:float=1, quote_symbol:str="USD", starting_aum:float=10000, debug:bool=False):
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
        super().__init__(key=None, secret_key=None, broker_name=None, quote_symbol=quote_symbol, debug=debug)
        self.order_stream = asyncio.Queue()
        self.running = False
    
    def reset(self):
        """
        resets assets to None, quote_amount to starting aum, and aum to starting aum, and clears orders
        """
        self.aum = self.starting_aum 
        self.cash = self.starting_aum # USD
        self.assets = {}

        self.orders = {
            "OPEN": {},
            "PARTIALLY_FILLED": {},
            "FILLED": {},
            "CANCELLED": {},
            "FAILED": {}
        }

    def update_aum(self):
        self.aum = self.cash
        for symbol, asset_info in self.assets.items():
            self.aum += (asset_info["qty"] * asset_info["close"])
        return self.aum
    
    def update_open_orders(self):
        """
        checks orders in orders["OPEN"] if any expire or trigger
        """
        open_orders = list(self.orders["OPEN"].keys())
        for o_id in open_orders:
            order = self.orders["OPEN"][o_id]
            if order.time_opened == self.assets[order.symbol]["datetime"]:
                # orders shouldn't be placed in the same 'bar' they are placed, that would be unrealistic.
                continue
            elif order.expired(self.assets[order.symbol]["datetime"]):
                self.orders["OPEN"].pop(order.order_id)
                order.status = "FAILED"
                order.info = {
                    "order_id": order.order_id,
                    "status": "FAILED",
                    "time_opened": order.time_opened,
                    "time_closed": self.assets[order.symbol]["datetime"],
                    "reason": "expired"
                }
                self.orders["FAILED"][order.order_id] = order
            else:
                self.place_order(order)

    # ----------------------------- MARKET ORDER -----------------------------
    def market_order(self, order:MarketOrder):
        """
        place market order

        :param order: MarketOrder object
        """ 
        if self.debug: print("BacktestBroker.market_order()")

        symbol = order.symbol
        if symbol not in self.assets.keys():
            raise ValueError(f"symbol {symbol} not in assets")
        
        if order.time_opened == self.assets[symbol]["datetime"]:
            # orders shouldn't be placed in the same 'bar' they are placed, that would be unrealistic.
            return

        if order.side == "BUY":
            # simple model for what avg price will be:
            price = self.assets[symbol]["low"] + (0.5 + self.slippage) * (self.assets[symbol]["high"] - self.assets[symbol]["low"])

            # size = quote_size i.e. USD
            if "frac" in order.configuration.keys():
                order.configuration["size"] = order.configuration["frac"] * self.assets[symbol]["allocated_cash"]
            size = order.configuration["size"]
            size *= (1-self.taker_fee) # adjust size for taker fee, (should limit overfilling due to fee, though there is still some error here since fee is actually taken from quote amount, not base amount) 

            product_info = self.get_product_info(symbol)
            base_increment = float(product_info["base_size_increment"])
            bought_base_amount = base_increment * int((size / price) / base_increment)
            cost = bought_base_amount * price
            fee = self.taker_fee * cost
            if (cost+fee) > self.cash:
                # insufficient funds, fail the order
                order.status = "FAILED"
                order.info = {"reason":"insufficient quote amount"}

            else:
                self.cash = self.cash - cost - fee
                self.assets[symbol]["qty"] += bought_base_amount
                self.assets[symbol]["allocated_cash"] = self.assets[symbol]["allocated_cash"] - cost - fee
                order.status = "FILLED"

                fill_info = {
                    "order_id": order.order_id,
                    "status": "FILLED",
                    "time_opened": order.time_opened,
                    "time_closed": self.assets[symbol]["datetime"],
                    "completion_percentage": 100,
                    "filled_size": bought_base_amount,
                    "avg_price": price,
                    "fee": fee
                }
                order.info = fill_info
                
        elif order.side == "SELL":
            # simple model for what avg price will be:
            price = self.assets[symbol]["low"] + (0.5 - self.slippage) * (self.assets[symbol]["high"] - self.assets[symbol]["low"])

            # size = base_size i.e. if selling BTC-USD base size is in BTC
            if "frac" in order.configuration.keys():
                order.configuration["size"] = order.configuration["frac"] * self.assets[symbol]["qty"]
            size = order.configuration["size"]

            cost = size * price
            fee = self.taker_fee * cost
            if size > self.assets[symbol]["qty"]:
                # insufficent base amount error
                order.status = "FAILED"
                order.info = {"reason":"insufficient asset amount"}
            else:
                self.assets[symbol]["qty"] -= size
                self.cash = self.cash + cost - fee
                self.assets[symbol]["allocated_cash"] = self.assets[symbol]["allocated_cash"] + cost - fee
                order.status = "FILLED"
                fill_info = {
                    "order_id": order.order_id,
                    "status": "FILLED",
                    "time_opened": order.time_opened,
                    "time_closed": self.assets[symbol]["datetime"],
                    "completion_percentage": 100,
                    "filled_size": size,
                    "avg_price": price,
                    "fee": fee
                }
                order.info = fill_info

        order.time_closed = self.assets[symbol]["datetime"]
        self.order_stream.put_nowait(order)

    # ----------------------------- LIMIT ORDER -----------------------------
    def limit_order_distribution(self, x, symbol):
        candle = [self.assets[symbol]["open"], self.assets[symbol]["high"], self.assets[symbol]["low"], self.assets[symbol]["close"]]
        mean = np.mean(candle)
        std_dev = np.std(candle) / self.order_pf_factor
        return np.exp(-((x - mean) ** 2) / (2 * std_dev ** 2))

    def limit_order(self, order:LimitOrder):
        """
        place limit order

        :param order: LimitOrder object
        """
        if self.debug: print("BacktestBroker.limit_order()")

        symbol = order.symbol
        if order.time_opened == self.assets[symbol]["datetime"]:
            # orders shouldn't be placed in the same 'bar' they are placed, that would be unrealistic.
            return None

        if not order.triggered(self.assets[symbol]["open"], self.assets[symbol]["high"], self.assets[symbol]["low"], self.assets[symbol]["close"], self.assets[symbol]["volume"]):
            # order not triggered, just leave it be
            return None

        price = order.configuration["limit_price"]
        
        # probability that the orders executes based on gaussian distribution about OHLC data
        probability = self.limit_order_distribution(price, symbol)
        if random.random() > probability:
            # random.random returns a random number [0,1]
            # so if order has a 70% chance, and np.random is greater than 0.7, then order doesnt execute
            return None

        if order.side == "BUY":
            # size = quote_size i.e. USD
            if "frac" in order.configuration.keys():
                order.configuration["size"] = order.configuration["frac"] * self.assets[symbol]["allocated_cash"]
            size = order.configuration["size"]
            size *= (1-self.taker_fee) # adjust size for taker fee, (should limit overfilling due to fee, though there is still some error here since fee is actually taken from quote amount, not base amount) 

            product_info = self.get_product_info(order.symbol)
            base_increment = float(product_info["base_size_increment"])
            bought_base_amount = base_increment * int((size / price) / base_increment)
            cost = bought_base_amount * price
            fee = self.maker_fee * cost
            if (cost+fee) > self.cash:
                # insufficient funds, fail the order
                order.status = "FAILED"
                order.info = {"reason":"insufficient quote amount"}
            else:
                self.cash = self.cash - cost - fee
                self.assets[symbol]["allocated_cash"] = self.assets[symbol]["allocated_cash"] - cost - fee
                self.assets[symbol]["qty"] += bought_base_amount
                order.status = "FILLED"

                fill_info = {
                    "order_id": order.order_id,
                    "status": "FILLED",
                    "time_opened": order.time_opened,
                    "time_closed": self.assets[symbol]["datetime"],
                    "completion_percentage": 100,
                    "filled_size": bought_base_amount,
                    "avg_price": price,
                    "fee": fee
                }
                order.info = fill_info
        
        elif order.side == "SELL":
            # size = base_size i.e. if selling BTC-USD base size is in BTC
            if "frac" in order.configuration.keys():
                order.configuration["size"] = order.configuration["frac"] * self.assets[symbol]["qty"]
            size = order.configuration["size"]

            cost = size * price
            fee = self.maker_fee * cost
            if size > self.assets[symbol]["qty"]:
                # insufficent base amount error
                order.status = "FAILED"
                order.info = {"reason":"insufficient base amount"}
            else:
                self.assets[symbol]["qty"] -= size
                self.cash = self.cash + cost - fee
                self.assets[symbol]["allocated_cash"] = self.assets[symbol]["allocated_cash"] + cost - fee
                order.status = "FILLED"
                fill_info = {
                    "order_id": order.order_id,
                    "status": "FILLED",
                    "time_opened": order.time_opened,
                    "time_closed": self.assets[symbol]["datetime"],
                    "completion_percentage": 100,
                    "filled_size": size,
                    "avg_price": price,
                    "fee": fee
                }
                order.info = fill_info
        order.time_closed = self.assets[symbol]["datetime"]
        self.order_stream.put_nowait(order)

    # ----------------------------- STOP ORDER -----------------------------
    def stop_order(self, order:StopOrder):
        """
        place stop order

        :param order: StopOrder object
        """
        if self.debug: print("BacktestBroker.stop_order()")

        symbol = order.symbol
        if order.time_opened == self.assets[symbol]["datetime"]:
            # orders shouldn't be placed in the same 'bar' they are placed, that would be unrealistic.
            return
        
        if order.triggered(self.assets[symbol]["close"]):
            order.configuration["order"].time_opened = self.assets[symbol]["datetime"]
            self.place_order(order.configuration["order"])
            # This might not be right, but I'm considering the stop order "filled" once it hits the target price.
            # if this is a stop limit order, the limit order may not execute immediately
            order.status = "FILLED"
            fill_info = {
                "stop_order_id": order.order_id,
                "triggered_order_id": order.configuration["order"].order_id,
                "status": "FILLED",
                "time_opened": order.time_opened,
                "time_closed": self.assets[symbol]["datetime"],
            }
            order.info = fill_info
            order.time_closed = self.assets[symbol]["datetime"]
        self.order_stream.put_nowait(order)
    
    # ----------------------------- TRAILING ORDER -----------------------------
    def trailing_order(self, order:TrailingOrder):
        """
        place trailing stop order
        """
        symbol = order.symbol
        if order.time_opened == self.assets[symbol]["datetime"]:
            # orders shouldn't be placed in the same 'bar' they are placed, that would be unrealistic.
            return
        
        if order.triggered(self.assets[symbol]["close"]):
            order.configuration["order"].time_opened = self.assets[symbol]["datetime"]
            self.place_order(order.configuration["order"])
            order.status = "FILLED"
            fill_info = {
                "stop_order_id": order.order_id,
                "triggered_order_id": order.configuration["order"].order_id,
                "status": "FILLED",
                "time_opened": order.time_opened,
                "time_closed": self.assets[symbol]["datetime"],
            }
            order.info = fill_info
            order.time_closed = self.assets[symbol]["datetime"]
        self.order_stream.put_nowait(order)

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
        fraction = quote_size_increment / self.assets[base_symbol]["close"]
        base_size_increment = 1
        while fraction < 1:
            fraction = fraction*10
            base_size_increment = base_size_increment/10
        
        product_info = {
                "product_id": f"{base_symbol}-{self.quote_symbol}",
                "price": self.assets[base_symbol]["close"],
                "volume": self.assets[base_symbol]["volume"],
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
                "available_balance": self.cash,
                "currency": self.quote_symbol
            }
        else:
            account_info = {
                "available_balance": self.assets[product]["qty"],
                "currency": product
            }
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
        quote_size = quote_increment * int(frac * available / quote_size_increment)
        return quote_size
    
    async def run(self):
        """
        mimic asynchronous broker listener for order updates
        """
        if self.debug: print("BacktestBroker Started")

        self.order_stream._loop = asyncio.get_event_loop()
        self.running = True

        for listener in self.listeners:
            asyncio.create_task(listener.run())

        while self.running:
            try:
                order = await self.order_stream.get()
                if self.debug: print(f"BacktestBroker.run() order: {order}")
                self.notify_listeners(order)
                self.order_stream.task_done()
            except asyncio.CancelledError:
                await self.stop()
                break
        
    async def stop(self):
        self.running = False
        for listener in self.listeners:
            await listener.stop()


