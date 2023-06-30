from decimal import *
import os
import numpy as np
import pandas as pd
from datetime import datetime
from datetime import timedelta
from .Brokers import Broker
from .Strategy import Strategy
from .Candles import DatabaseInterface

class Backtest():
    """
    Backtest class:

    :param broker: broker
    :param strategy: strategy
    :param product_id: i.e. BTC-USD
    :param start_date: beginning of the backtest
    :param end_date: end of the backtest
    :param interval: number of bars between each data step, in interval_units
    :param interval_unit: min, hour, day, month, or year
    :param data_source: cooresponding to DatabaseInterface.source aka where the data is loaded from i.e. COINBASE
    """

    def __init__(self, broker:Broker, strategy:Strategy, product_id:str, start_date:datetime, end_date:datetime, interval:int, interval_unit:str, data_source:str, task_id=None, progress_function=None, debug=False):
        self.broker = broker
        self.strategy = strategy
        self.product_id = product_id
        self.start_date = start_date
        self.end_date = end_date
        self.interval = interval
        self.interval_unit = interval_unit
        self.data_source = data_source
        self.task_id = task_id
        self.progress_function = progress_function
        self.debug = debug
        self.orders = [] 
    
    def initialize_data(self):
        """load data, and calculate strategy signals. trim prerequisite data after."""
        if self.debug:
            print("Backtest.initialize_data()")

        if self.interval_unit == "year":
            delta = timedelta(years=self.strategy.prequisite_data_length)
        elif self.interval_unit == "month":
            delta = timedelta(months=self.strategy.prequisite_data_length)
        elif self.interval_unit == "day":
            delta = timedelta(days=self.strategy.prequisite_data_length)
        elif self.interval_unit == "hour":
            delta = timedelta(hours=self.strategy.prequisite_data_length)
        elif self.interval_unit == "min":
            delta = timedelta(minutes=self.strategy.prequisite_data_length)
        prerequisite_start = self.start_date - delta
        
        DB = DatabaseInterface(source=self.data_source, dir=None, debug=self.debug)
        self.data = DB.load(self.product_id, prerequisite_start, self.end_date, self.interval, self.interval_unit)
        self.strategy.calculate_signals(self.data) # calculate the indicator signals
        self.data.drop(self.data[self.data.timestamp < self.start_date.timestamp()].index) # delete the prequisite data.
        self.broker.reset()

    def run(self):
        """
        Execute the backtest. 
        """
        if self.debug:
            print("Backtest.run()")

        self.initialize_data()
        total_rows = len(self.data.index)
        aum = []
        quote_amount = []
        base_amount = []

        # --------------------- Loop through data rows -----------------------
        for index, row in self.data.iterrows():

            # progress info:
            if self.progress_function is not None:
                self.progress_function(
                    task_id=self.task_id,
                    state='PROGRESS',
                    meta={'current': (index + 1), 'total': total_rows}
                )
            if self.debug:
                print('current: ', index + 1, ', total: ', total_rows)

            # 1. broker triggers any pending orders, cancels expired orders etc, then updates aum
            self.broker.step(row)

            # 2. check stragey for any triggered orders
            new_orders = self.strategy.step(index)

            # 3. in the event of new orders, place the order to the broker
            if new_orders is not None:
                for order in new_orders:
                    order.product_id = self.product_id
                    self.broker.place_order(order)
                    self.orders.append(order)
            
            # 4. query the broker for updates on open orders
            # Note: strategies can maintain the list of orders if desired, and, on step, can handle order failures etc
            self.check_open_orders()

            # 5. update data aum
            aum.append(self.broker.get_aum())
            quote_amount.append(self.broker.quote_amount)
            base_amount.append(self.broker.base_amount)
            
        # --------------------- End Loop through data rows -----------------------

        self.data["aum"] = aum
        self.data["quote_amount"] = quote_amount
        self.data["base_amount"] = base_amount

        if self.progress_function is not None:
            self.progress_function(
                task_id=self.task_id,
                state='COMPLETE',
                meta=None
            )
        
        if self.debug:
            print("COMPLETED BACKTEST")
    
    def check_open_orders(self):
        """
        checks each open order with broker to check if its been filled, cancelled etc
        """
        open_orders = [order for order in self.orders if order.status == "OPEN"]
        for order in open_orders:
            # Note: potential future bug, may execeed broker API rate limit calling get_order_status too quickly
            order.info = self.broker.get_order_info(order.info["order_id"])
            order.status = order.info["status"]
            if order.status != "OPEN":
                order.time_closed = order.info["time_closed"]
