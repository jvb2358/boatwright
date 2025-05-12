from abc import ABC, abstractmethod
import os
import json
from .Broker import Broker
from ..Orders import *
from ..config import config_data
from alpaca.trading.client import TradingClient
from alpaca.trading.requests import MarketOrderRequest, LimitOrderRequest, StopOrderRequest, TrailingStopOrderRequest
from alpaca.trading.enums import OrderSide, TimeInForce, OrderType
from alpaca.trading.stream import TradingStream
from alpaca.common import APIError
from datetime import datetime
import asyncio

class AlpacaPyBroker(Broker):
    """
    Alpaca Broker
    """

    def __init__(self, key:str=None, secret_key:str=None, broker_name:str=None, quote_symbol:str="USD", paper:bool=True, debug=False):
        if broker_name is not None:
            key = config_data[broker_name]["key"]
            secret_key = config_data[broker_name]["secret"]
        self.paper = paper
        self.alpaca = TradingClient(api_key=key, secret_key=secret_key, paper=paper)
        super().__init__(key=key, secret_key=secret_key, broker_name=broker_name, quote_symbol=quote_symbol, debug=debug)
        self.listeners = []

    def update_aum(self):
        """
        updates self.cash, self.assets, and self.aum
        """
        self.get_account() # updates cash
        self.get_positions() # updates assets
        self.aum = self.cash
        for asset in self.assets.values():
            self.aum += asset["qty"] * asset["close"]
        return self.aum
    
    def handle_time_in_force(self, time_in_force):
        """
        converts boatwright time in force string/datetime_object to alpacaPy.TimeInForce object
        """
        if time_in_force == "gtc":
            return TimeInForce.GTC
        elif time_in_force == "gfd":
            return TimeInForce.DAY
        elif type(time_in_force) == datetime:
            # Alpaca does not support good till date. instead it is handled locally by monitoring open orders on each step, see update_open_orders()
            return TimeInForce.GTC
    
    def update_open_orders(self):
        """
        Alpaca does not support good till date orders, good till time orders are monitored locally and any expired orders are cancelled.
        """
        for order in self.orders["OPEN"].values():
            if order.expired(self.assets[order.symbol]["datetime"]):
                self.cancel_order(order.order_id)
                # dont pop order from self.orders["OPEN"], instead wait for the notification from the websocket to trigger the order status change
        
    def market_order(self, order:MarketOrder):
        """
        place market order

        :param order: MarkerOrder object
        """
        if "frac" in order.configuration.keys():
            # size (in asset units) = (frac * allocated_cash) / close_price
            order.configuration["size"] = (order.configuration["frac"] * self.assets[order.symbol]["allocated_cash"]) / self.assets[order.symbol]["close"] 

        market_order_data = MarketOrderRequest(
            symbol=order.symbol,
            qty=order.configuration["size"],
            side=OrderSide.BUY if order.side == "BUY" else OrderSide.SELL,
            time_in_force=self.handle_time_in_force(order.time_in_force)
        )
        try:
            response = self.alpaca.submit_order(market_order_data)
            order.order_id = str(response.id)
        except APIError as e:
            if self.debug: print("AlpacaPyBroker: Market Order Failed", e)
            order.status = "FAILED"
            order.info = e

    def limit_order(self, order:LimitOrder):
        """
        place limit order

        :param order: LimitOrder object
        """

        if "frac" in order.configuration.keys():
            # size (in asset units) = (frac * allocated_cash) / close_price
            order.configuration["size"] = (order.configuration["frac"] * self.assets[order.symbol]["allocated_cash"]) / self.assets[order.symbol]["close"] 

        limit_order_data = LimitOrderRequest(
            symbol=order.symbol,
            qty=order.configuration["size"],
            side=OrderSide.BUY if order.side == "BUY" else OrderSide.SELL,
            time_in_force=self.handle_time_in_force(order.time_in_force),
            limit_price=order.configuration["limit_price"]
        )
        response = self.alpaca.submit_order(limit_order_data)
        order.order_id = str(response.id)

    def stop_order(self, order:StopOrder):
        """
        place stop limit order

        :param order: StopOrder object
        """

        if "frac" in order.configuration.keys():
            # size (in asset units) = (frac * allocated_cash) / close_price
            order.configuration["size"] = (order.configuration["frac"] * self.assets[order.symbol]["allocated_cash"]) / self.assets[order.symbol]["close"] 
            
        stop_order_data = StopOrderRequest(
            symbol=order.symbol,
            qty=order.configuration["size"],
            side=OrderSide.BUY if order.side == "BUY" else OrderSide.SELL,
            time_in_force=self.handle_time_in_force(order.time_in_force),
            stop_price=order.configuration["stop_price"]
        )
        response = self.alpaca.submit_order(stop_order_data)
        order.order_id = str(response.id)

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
        order_status = self.alpaca.get_order(order_id)
        order_info = {
            "order_id": order_status.id,
            "status": order_status.status,
            "time_opened": order_status.submitted_at,
            "time_closed": order_status.filled_at,
            "completion_percentage": order_status.filled_qty / order_status.qty,
            "filled_size": order_status.filled_qty,
            "avg_price": order_status.filled_avg_price,
            "fee": order_status.filled_fees
        }
        return order_info
    
    def cancel_order(self, order_id):
        """
        cancels an open order
        returns "success" or "fail"
        """
        response = self.alpaca.cancel_order(order_id)
        if response.status == "canceled":
            return "success"
        else:
            return "fail"

    def get_product_info(self, symbol):
        """
        """
        asset_info = self.alpaca.get_asset(symbol)
        product_info = {
            "base_symbol": asset_info.symbol,
            "price": asset_info.price,
            "volume": asset_info.volume,
            "base": asset_info.base_currency,
            "base_size_increment": asset_info.min_trade_increment,
            "min_base_size": asset_info.min_order_size,
            "quote": asset_info.quote_currency,
            "quote_size_increment": asset_info.min_trade_increment,
            "min_quote_size": asset_info.min_trade_increment,
            "max_quote_size": asset_info.max_trade_increment,
        }
        return product_info

    def get_account_balance(self, symbol):
        """
        returns user account info for the specified base_symbol (i.e. how much BTC user has)::
        """
        asset_response = self.alpaca.get_position(symbol)
        if "code" in asset_response.keys():
            if asset_response["message"] == 'position does not exist':
                available_balance = 0
        else:
            available_balance = asset_response.qty

        account_info = {
            "available_balance": available_balance,
            "currency": self.quote_symbol
        }
        return account_info
    
    def get_account(self):
        """
        Fetches account information from Alpaca and updates self.cash
        """
        account = self.alpaca.get_account()
        self.cash = float(account.cash)
        self.quote_symbol = account.currency
        # self.aum = float(account.equity)
        return account

    def get_positions(self):
        """
        Fetches current positions from Alpaca and updates the self.assets dictionary.
        """
        positions = self.alpaca.get_all_positions()
        for position in positions:
            symbol = position.symbol

            if position.asset_class == 'crypto':
                # Probably need to clean this up in the future...
                symbol = symbol[:-3] + f"/{self.quote_symbol}" 

            if symbol not in self.assets.keys(): self.assets[symbol] = {}
            self.assets[symbol]["qty"] = float(position.qty)
            self.assets[symbol]["close"] = float(position.current_price)

        if self.debug:
            print("Updated AlpacaPyBroker assets with current positions:")
            print(self.assets)

    # -----------------------------------------------------------------------------------
    # Orders Updates Websocket ----------------------------------------------------------
    # -----------------------------------------------------------------------------------
    
    async def run(self):
        """
        run Alpaca trading websocket and subscribe to trade_updates
        for more information see: https://docs.alpaca.markets/docs/websocket-streaming
        updates orders objects, and updates order status, aum, quote_amount, base_amount on events
        """
        if self.debug: print("AlpacaPyBroker running...")
        self.trading_stream = TradingStream(api_key=self.key, secret_key=self.secret_key, paper=self.paper)

        for listener in self.listeners:
            asyncio.create_task(listener.run())

        async def on_trade_update(trade_update):
            if self.debug: print("AlpacaPyBroker received trade update:\n", trade_update)

            event = trade_update.event
            order_id = str(trade_update.order.id)
            order = self.get_order(order_id)
            self.orders[order.status].pop(order_id) # remove from orders dict

            if event == "pending_new":
                order.status = "OPEN"
                order.info = {
                    "qty": trade_update.order.qty,
                }
            elif event == "fill":
                order.status = "FILLED"
                order.time_closed = trade_update.order.filled_at
                order.info = {
                    "price": trade_update.order.filled_avg_price,
                    "qty": trade_update.order.qty,
                }
                self.get_positions()
            elif event == "partial_fill":
                order.status = "PARTIALLY_FILLED"
                order.info = {
                    "price": trade_update.filled_avg_price,
                    "qty": trade_update.order.qty,
                }
                self.get_positions()
            elif event == "canceled":
                order.status = "CANCELLED"
                order.time_closed = trade_update.canceled_at
            elif event == "rejected":
                order.status = "FAILED"
                order.time_closed = trade_update.failed_at
                order.info = {
                    "code": trade_update.code,
                    "message": trade_update.message,
                }
            self.orders[order.status][order_id] = order
            self.update_aum()
            self.notify_listeners(order)

        self.trading_stream.subscribe_trade_updates(on_trade_update)
        asyncio.create_task(self.trading_stream._run_forever())
    
    async def stop(self):
        """
        disconnect from alpacaPy websocket
        """
        if self.debug: print("stopping AlpacaPyBroker")
        await self.trading_stream.stop()



