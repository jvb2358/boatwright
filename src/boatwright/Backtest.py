from .Strategy import Strategy
from .Brokers.BacktestBroker import BacktestBroker
import pandas as pd
import time
from tqdm import tqdm
import asyncio


class Backtest():
    """
    :param strategy: strategy
    :param broker: broker model
    :param data: pandas dataFrame with columns: ["datetime", "open", "high", "low", "close", "volume"]
    :param allocated_frac: value between 0 and 1 indicating the fraction of the total equity to allocate towards this strategy (default 1)
    :param debug: boolean toggle to print debugging information
    """

    def __init__(self, strategy:Strategy, data:pd.DataFrame, broker:BacktestBroker, allocated_frac:float=1, debug=False):
        self.strategy = strategy
        self.data = data
        self.broker = broker
        self.strategy.set_broker(broker)

        self.broker.set_asset_allocation(self.strategy.symbol, allocated_frac)
        if hasattr(self.strategy, "strategy"): self.strategy.strategy.broker = self.broker # handling for ActiveOptimization, which needs to set broker to the strategy.strategy attribute
        self.debug = debug
        self.listeners = []
    
    def calculate_signals(self):
        """
        data is updated with columns for technical indicators from :meth:`strategy.calculate_signals()`
        drop self.data[0: :meth:`strategy.calc_prerequisite_data_length()`]. This is the range of data in which not all signals are calculated because there was not yet enough data.
        :return: None
        """
        if self.debug:
            print("Backtest.initialize_data()")
        
        # calculate the indicator signals:
        self.data = self.strategy.calculate_signals(self.data) # this should update the self.data dataframe with any new signals.
        
        # delete the prequisite data, ensurings that dataframe only has 'good' data:
        self.data.drop(index=range(self.strategy.calc_prerequisite_data_length()), inplace=True)
        self.data.reset_index(drop=True, inplace=True)
        self.strategy.df = self.data

    def _prepare_run(self, skip_calculate_signals, verbose):
        if not skip_calculate_signals:
            if verbose:
                print("Calculating Signals")
            self.calculate_signals()
        elif self.data is None:
            raise ValueError("Call calculate_signals() before skipping signal preparation")

    def run(self, skip_calculate_signals:bool=False, verbose=False):
        """
        Execute the backtest. 
        :meth:`initialize_data()` is called, updating self.data with technical indicator signals.
        For each row in self.data, :meth:`self.strategy.step()` and :meth:`self.broker.step()` is called triggering and processing any orders.
        self.data is updated with columns [aum, quote_amount, base_amount] 

        :param skip_calculate_signals: boolean toggle to skip the calculation of technical indicators with strategy.calculate_signals(). Assumes backtest.data already includes all necessary signals.
        :param verbose: boolean toggle for printing tqdm progress bar to the terminal
        :ivar self.runtime: duration in seconds to complete the backtest
        :return: None
        """
        if self.debug: print("Backtest.run()")
        start_time = time.time()
        
        self._prepare_run(skip_calculate_signals, verbose)

        if not self.strategy.symbol in self.broker.assets.keys():
            # if not otherwise specified, assume that backtest is for a single asset, and that all cash is allocated to that asset
            self.broker.assets[self.strategy.symbol] = {"qty": 0, "allocated_cash": self.broker.cash, "open":0, "high":0, "low":0, "close":0, "volume":0, "time":None}

        if self.strategy.order_handler is not None:
            self.register_listener(self.strategy.order_handler)
            raise Warning("Backtest not running asynchronously, responsive order handling not captured")

        # --------------------- Loop through data rows -----------------------
        if verbose: 
            print("Starting Backtest")
            iterrows = tqdm(self.data.iterrows(), total=self.data.shape[0])
        else:
            iterrows = self.data.iterrows()
        for index, row in iterrows:

            # 1. broker triggers any pending orders, cancels expired orders etc, then updates aum
            self.broker.step(self.strategy.symbol, row)

            # 2. strategy triggers any new orders, and places them with the broker
            self.strategy.step(row)

            # 3. update backtest aum data
            self.data.at[index, "aum"] = self.broker.assets[self.strategy.symbol]["allocated_cash"] + (self.broker.assets[self.strategy.symbol]["qty"] * row["close"])
            self.data.at[index, "quote_amount"] = self.broker.cash
            self.data.at[index, "base_amount"] = self.broker.assets[self.strategy.symbol]["qty"]
            
        # --------------------- End Loop through data rows -----------------------

        end_time = time.time()
        self.runtime = end_time - start_time
    
    # ------------------------------------------------------------------------
    # Asynchoronous Backtesting: ---------------------------------------------
    # ------------------------------------------------------------------------

    def register_listener(self, listener):
        """
        register a listener to be updated with each row of data (only for asynchronous runs)
        """
        if not hasattr(listener, 'run') or not callable(listener.run):
            raise TypeError("Listener must have a 'run' method")
        if not hasattr(listener, 'queue') or not isinstance(listener.queue, asyncio.Queue):
            raise TypeError("Listener must have a attribute queue of type asyncio.Queue")
        self.listeners.append(listener)

    def notify_listeners(self, row):
        """
        puts a row of data in each listeners queue
        """
        for listener in self.listeners:
            listener.queue.put_nowait(row)
    
    async def run_async(self, skip_calculate_signals:bool=False, verbose=False):
        """
        Asynchronous method to execute the backtest. Necessary to support asyncronous functionality (e.g. failed order response with a Strategy.OrderHandler). 
        Execute as: asyncio.run(backtest.run_async())
        Note, including asynchronous routines slows down backtest runtimes

        :param skip_calculate_signals: boolean toggle to skip the calculation of technical indicators with strategy.calculate_signals(). Assumes backtest.data already includes all necessary signals.
        :param verbose: boolean toggle for printing tqdm progress bar to the terminal
        :ivar self.runtime: duration in seconds to complete the backtest
        :return: None
        """
        if self.debug: print("Backtest.run_async()")
        start_time = time.time()
        
        self._prepare_run(skip_calculate_signals, verbose)

        if not self.strategy.symbol in self.broker.assets.keys():
            # if not otherwise specified, assume that backtest is for a single asset, and that all cash is allocated to that asset
            self.broker.assets[self.strategy.symbol] = {"qty": 0, "allocated_cash": self.broker.cash, "open":0, "high":0, "low":0, "close":0, "volume":0, "time":None}

        if self.strategy.order_handler is not None:
            self.broker.register_listener(self.strategy.order_handler)
        
        asyncio.create_task(self.broker.run())
        for listener in self.listeners:
            asyncio.create_task(listener.run())

        # --------------------- Loop through data rows -----------------------
        if verbose: 
            print("Starting Backtest")
            iterrows = tqdm(self.data.iterrows(), total=self.data.shape[0])
        else:
            iterrows = self.data.iterrows()
        for index, row in iterrows:

            # 1. broker triggers any pending orders, cancels expired orders etc, then updates aum
            self.broker.step(self.strategy.symbol, row)

            # 2. strategy triggers any new orders, and places them with the broker
            self.strategy.step(row)

            # 3. update backtest aum data
            self.data.at[index, "aum"] = self.broker.assets[self.strategy.symbol]["allocated_cash"] + (self.broker.assets[self.strategy.symbol]["qty"] * row["close"])
            self.data.at[index, "quote_amount"] = self.broker.cash
            self.data.at[index, "base_amount"] = self.broker.assets[self.strategy.symbol]["qty"]

            # 4. notify listeners of the new data
            self.notify_listeners(self.data.iloc[index])

            await asyncio.sleep(0)
            
        # --------------------- End Loop through data rows -----------------------
        await self.broker.stop()
        for listener in self.listeners:
            await listener.stop()

        end_time = time.time()
        self.runtime = end_time - start_time
