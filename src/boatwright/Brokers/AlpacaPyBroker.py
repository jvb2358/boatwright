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
        super().__init__(key=key, secret_key=secret_key, broker_name=broker_name, quote_symbol=quote_symbol)
        self.alpaca = TradingClient(api_key=self.key, secret_key=self.secret_key, paper=paper)
        self.debug = debug
        self.listeners = []
    
    def notify_listeners(self, order:Order):
        for listener in self.listeners:
            listener.order_updates_queue.put_nowait(order)

    def update_aum(self):
        account_response = self.alpaca.get_account()
        self.quote_amount = float(account_response.cash)
        self.aum = float(account_response.equity)
        return self.aum
    
    def handle_time_in_force(self, time_in_force):
        if time_in_force == "gtc":
            return TimeInForce.GTC
        elif time_in_force == "gfd":
            return TimeInForce.DAY
        elif type(time_in_force) == datetime:
            # Alpaca does not support good till date. instead it is handled locally by monitoring open orders on each step
            return TimeInForce.GTC
        
    def market_order(self, order:MarketOrder):
        """
        place market order
        """
        market_order_data = MarketOrderRequest(
            symbol=order.base_symbol,
            qty=order.configuration["size"],
            side=OrderSide.BUY if order.side == "BUY" else OrderSide.SELL,
            time_in_force=self.handle_time_in_force(order.time_in_force)
        )
        response = self.alpaca.submit_order(market_order_data)
        order_id = response.id
        return order_id

    def limit_order(self, order:LimitOrder):
        """
        place limit order
        """
        limit_order_data = LimitOrderRequest(
            symbol=order.base_symbol,
            qty=order.configuration["size"],
            side=OrderSide.BUY if order.side == "BUY" else OrderSide.SELL,
            time_in_force=self.handle_time_in_force(order.time_in_force),
            limit_price=order.configuration["limit_price"]
        )
        response = self.alpaca.submit_order(limit_order_data)
        order_id = response.id
        return order_id

    def stop_order(self, order:StopOrder):
        """
        place stop limit order
        """
        stop_order_data = StopOrderRequest(
            symbol=order.base_symbol,
            qty=order.configuration["size"],
            side=OrderSide.BUY if order.side == "BUY" else OrderSide.SELL,
            time_in_force=self.handle_time_in_force(order.time_in_force),
            stop_price=order.configuration["stop_price"]
        )
        response = self.alpaca.submit_order(stop_order_data)
        order_id = response.id
        return order_id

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

    def get_product_info(self, base_symbol):
        """
        """
        asset_info = self.alpaca.get_asset(base_symbol)
        product_info = {
            "base_symbol": asset_info.symbol,
            "price": asset_info.price,
            "volume": asset_info.volume,
            "base": asset_info.base_currency,
            "base_size_increment": asset_info.min_order_size,
            "min_base_size": asset_info.min_order_size,
            "max_base_size": asset_info.max_order_size,
            "quote": asset_info.quote_currency,
            "quote_size_increment": asset_info.min_trade_increment,
            "min_quote_size": asset_info.min_trade_increment,
            "max_quote_size": asset_info.max_trade_increment,
        }
        return product_info

    def get_account_balance(self, base_symbol):
        """
        returns user account info for the specified base_symbol (i.e. how much BTC user has)::
        """
        asset_response = self.alpaca.get_position(base_symbol)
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
    
    async def run(self):
        """
        run Alpaca trading websocket and subscribe to trade_updates
        for more information see: https://docs.alpaca.markets/docs/websocket-streaming
        updates orders objects, and updates order status, aum, quote_amount, base_amount on events
        """
        trading_stream = TradingStream(api_key=self.key, secret_key=self.secret_key, paper=True)

        if self.strategy.order_handler is not None:
            self.register_listener(self.strategy.order_handler)

        for listener in self.broker.listeners:
            asyncio.create_task(listener.run())

        async def on_trade_update(data):
            event = data.event
            order_id = data.order["id"]

            if event == "fill":
                self.orders["FILLED"][order_id] = self.orders["OPEN"].pop(order_id)
                self.orders["FILLED"][order_id].status = "FILLED"
                self.orders["FILLED"][order_id].info = {
                    "order_id": order_id,
                    "status": "FILLED",
                    "timestamp": data.timestamp,
                    "price": data.price,
                    "qty": data.qty,
                    "position_qty": data.position_qty
                }
            elif event == "partial_fill":
                self.orders["PARTIALLY_FILLED"][order_id] = self.orders["OPEN"].pop(order_id)
                self.orders["PARTIALLY_FILLED"][order_id].status = "PARTIALLY_FILLED"
                self.orders["PARTIALLY_FILLED"][order_id].info = {
                    "order_id": order_id,
                    "status": "PARTIALLY_FILLED",
                    "timestamp": data.timestamp,
                    "price": data.price,
                    "qty": data.qty,
                    "position_qty": data.position_qty
                }
            elif event == "canceled":
                self.orders["CANCELLED"][order_id] = self.orders["OPEN"].pop(order_id)
                self.orders["CANCELLED"][order_id].status = "CANCELLED"
            elif event == "rejected":
                self.orders["FAILED"][order_id] = self.orders["OPEN"].pop(order_id)
                self.orders["FAILED"][order_id].status = "FAILED"

            self.update_aum()
            self.notify_listeners(self.get_order(order_id))

        trading_stream.subscribe_trade_updates(on_trade_update)
        await trading_stream.run()
    


