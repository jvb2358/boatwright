import logging
from .Strategy import Strategy
from .Brokers.BacktestBroker import BacktestBroker
import pandas as pd
import time
from tqdm import tqdm


strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
class Backtest():
    """
    :param strategy: strategy
    :param broker: broker model
    :param data: pandas dataFrame with columns: ["datetime", "open", "high", "low", "close", "volume"]
    :param debug: boolean toggle to print debugging information

    """

    def __init__(self, strategy:Strategy, data:pd.DataFrame, broker:BacktestBroker, debug=False):
        self.strategy = strategy
        self.data = data
        self.broker = broker
        self.strategy.broker = self.broker
        if hasattr(self.strategy, "strategy"):
            strudel.info(' Assign self.strategy.strategy.broker=self.broker because "strategy" is an attribute of self.strategy')
            self.strategy.strategy.broker = self.broker # handling for ActiveOptimization, which needs to set broker to the strategy.strategy attribute
        self.debug = debug
    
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

    def run(self, skip_calculate_signals:bool=False, verbose=False):
        """
        Execute the backtest. 
        :meth:`initialize_data()` is called, updating self.data with technical indicator signals.
        For each row in self.data, :meth:`self.strategy.step()` and :meth:`self.broker.step()` is called triggering and processing any orders.
        self.data is updated with columns [aum, quote_amount, base_amount] 

        :param skip_calculate_signals: boolean toggle for skipping calculation of technical indicators with strategy.calculate_signals(); i.e. assuming backtest.data is set via some other functionality
        :param verbose: boolean toggle for printing tqdm progress bar to the terminal
        :ivar self.runtime: duration in seconds to complete the backtest
        :return: None
        """
        if self.debug:
            print("Backtest.run()")
        start_time = time.time()
        
        if not skip_calculate_signals:
            strudel.info(' Variable skip_calculate_signals is evaluated to False')
            if verbose:
                print("Calulcating Signals")
            self.calculate_signals()

        # set broker to intial values i.e. starting cash in USD and 0 BTC or AAPL
        self.broker.reset()
        aum = []
        quote_amount = []
        base_amount = []

        # --------------------- Loop through data rows -----------------------
        if verbose: 
            print("Starting Backtest")
            iterrows = tqdm(self.data.iterrows(), total=self.data.shape[0])
        else:
            iterrows = self.data.iterrows()
        for index, row in iterrows:

            # 1. broker triggers any pending orders, cancels expired orders etc, then updates aum
            self.broker.step(row)

            # 2. strategy triggers any new orders, and places them with the broker
            self.strategy.step(row)

            # 3. update backtest aum data
            aum.append(self.broker.aum)
            quote_amount.append(self.broker.quote_amount)
            base_amount.append(self.broker.base_amount)
            
        # --------------------- End Loop through data rows -----------------------
        
        self.data["aum"] = aum
        self.data["quote_amount"] = quote_amount
        self.data["base_amount"] = base_amount

        end_time = time.time()
        self.runtime = end_time - start_time
