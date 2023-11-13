from .Collector import Collector
from ....External_Interfaces.Coinbase.Coinbase_Advanced_API import CoinbaseAdvanced
from ....config import config_data
import datetime
import os
import json
import pandas as pd
import time


class CoinbaseCollector(Collector):
    """
    collects data from coinbase
    """

    def __init__(self, database=None, quote_symbol:str="USD", debug:bool=False):
        super().__init__(source="COINBASE", database=database, dir=None, debug=debug)
        self.quote_symbol = quote_symbol
        key = config_data["COINBASE"]["key"]
        secret_key = config_data["COINBASE"]["secret"]
        self.CB = CoinbaseAdvanced(api_key=key, api_secret=secret_key, debug=debug)
    
    def collect(self, symbol:str, start:datetime.date, end:datetime.date, granularity_unit:str="MINUTE", fill_missing:bool=False, verbose=False):
        """
        makes a series of API calls to coinbase collecting historical data, and returns it as one pd.DataFrame

        :param symbol: The symbol to collect e.g. BTC
        :param start: start date 
        :param end: end date 
        :param unit: either "MINUTES", "HOURS", "DAYS"
        :fill_missing: boolean toggle for filling missing bars with estimations
        """
        # check database if data exists
        # break into date range chunks with respect to limit. Number of candles should be less that 300
        # loop through each chunk
        if self.debug:
            print("CoinbaseCollector.collect()")

        product_id = f"{symbol}-{self.quote_symbol}"
        time_chunks = self.make_time_chunks(start, end, granularity=granularity_unit, max_size=300)

        if granularity_unit == "MINUTE": 
            granularity = "ONE_MINUTE"
            gran = 60
        elif granularity_unit == "HOUR": 
            granularity = "ONE_HOUR"
            gran = 60*60
        elif granularity_unit == "DAY":
            granularity = "ONE_DAY"
            gran = 60*60*24

        data = pd.DataFrame(columns=["timestamp", "open", "high", "low", "close", "volume"])
        if verbose: chunk_count = 0
        for chunk in time_chunks:
            if verbose:
                chunk_count += 1
                print(f"{100*chunk_count/len(time_chunks):.2f}% complete, date: {chunk['end']}", end="        \r")

            response = self.CB.get_product_candles(product_id, chunk["start"], chunk["end"], granularity=granularity)
            try:
                df = pd.DataFrame(response["candles"])
                df.rename(columns={'start': 'timestamp'}, inplace=True)
                df[["timestamp", "open", "high", "low", "close", "volume"]] = df[["timestamp", "open", "high", "low", "close", "volume"]].apply(pd.to_numeric)
            except:
                if self.debug: print(response)
            
            
            if len(df.index) < ((chunk["end"] - chunk["start"]).seconds / gran) and fill_missing:
                # returned data was less than request... bummer
                df = self.fill_missing_data(df)
            
            # self.DB.save(symbol, df, unit)
            data = pd.concat([data, df], ignore_index=True)
            time.sleep(0.15) # This naively accounts for the coinbase API rate limit
        data["datetime"] = pd.Series([datetime.datetime.fromtimestamp(t) for t in data["timestamp"]])
        if verbose: print("Finished collecting data")
        return data

        
        
        
