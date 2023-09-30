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
    
    def collect(self, symbol:str, start:datetime.date, end:datetime.date, fill_missing:bool=False):
        """
        :param symbol: The symbol to collect
        :param start: start date 
        :param end: end date 
        :fill_missing: boolean toggle for filling missing bars with estimations
        """
        # check database if data exists
        # break into date range chunks with respect to limit. Number of candles should be less that 300
        # loop through each chunk
        if self.debug:
            print("CoinbaseCollector.collect()")

        product_id = f"{symbol}-{self.quote_symbol}"
        time_chunks = self.make_time_chunks(start, end, max_size=300)
        for chunk in time_chunks:
            print(chunk)
            response = self.CB.get_product_candles(product_id, chunk["start"], chunk["end"], granularity="ONE_MINUTE")
            # print(response)
            df = pd.DataFrame(response["candles"])
            df.rename(columns={'start': 'timestamp'}, inplace=True)
            df[["timestamp","open", "high", "low", "close", "volume"]] = df[["timestamp","open", "high", "low", "close", "volume"]].apply(pd.to_numeric)
            
            if len(df.index) < ((chunk["end"] - chunk["start"]).seconds / 60) and fill_missing:
                # returned data was less than request... bummer
                df = self.fill_missing_data(df)
            
            self.DB.save(symbol, df)
            time.sleep(0.12) # This naively accounts for the coinbase API rate limit

        
        
        
