from .Collector import Collector
from ...Brokers.broker_APIs import Coinbase_Advanced_API as CB
import datetime
import os
import json
import pandas as pd
import time


class CoinbaseCollector(Collector):
    """
    collects data from coinbase
    """

    def __init__(self, debug=False):
        super().__init__(source="COINBASE", dir=None, debug=debug)
        # load from auth_keys
        auth_file = open(os.path.dirname(__file__) + '/../../../config.json')
        auth_data = json.load(auth_file)
        key = auth_data["COINBASE"]["key"]
        secret_key = auth_data["COINBASE"]["secret"]
        self.CB = CB.CoinbaseAdvanced(api_key=key, api_secret=secret_key, debug=debug)
    
    def collect(self, product_id:str, start:datetime.date, end:datetime.date):
        # check database if data exists
        # break into date range chunks with respect to limit. Number of candles should be less that 300
        # loop through each chunk
        if self.debug:
            print("CoinbaseCollector.collect()")

        time_chunks = self.make_time_chunks(start, end, max_size=300)
        for chunk in time_chunks:
            print(chunk)
            response = self.CB.get_product_candles(product_id, chunk["start"], chunk["end"], granularity="ONE_MINUTE")
            print(response)
            df = pd.DataFrame(response["candles"])
            df.rename(columns={'start': 'timestamp'}, inplace=True)
            df[["timestamp","open", "high", "low", "close", "volume"]] = df[["timestamp","open", "high", "low", "close", "volume"]].apply(pd.to_numeric)
            
            if len(df.index) < ((chunk["end"] - chunk["start"]).seconds / 60):
                # returned data was less than request... dammit
                df = self.fill_missing_data(df)
            self.DB.save(product_id, df)
            time.sleep(0.12)

        
        
        
