from .Collector import Collector
from ....External_Interfaces.Alpaca.Alpaca_Market_Data_API import Alpaca_Market_Data_API
import datetime
import os
import json
import pandas as pd
import time
from ....config import config_data

class AlpacaCollector(Collector):
    """
    collects historical data from alpaca
    """

    def __init__(self, database=None, debug:bool=False):
        super().__init__(source="ALPACA", database=database, dir=None, debug=debug)
        # load from auth_keys
        key = config_data["ALPACA"]["key"]
        secret_key = config_data["ALPACA"]["secret"]
        self.alpaca = Alpaca_Market_Data_API(api_key=key, api_secret=secret_key, debug=debug)
    
    def collect(self, symbol:str, start:datetime.date, end:datetime.date):
        # check database if data exists
        # break into date range chunks with respect to limit. Number of candles should be less that 1000 (I think, documentation doesnt say)
        # loop through each chunk
        if self.debug:
            print("AlpacaCollector.collect()")

        time_chunks = self.make_time_chunks(start, end, max_size=1000)
        for chunk in time_chunks:
            print(chunk)
            response = self.alpaca.get_stock_bars(symbols=symbol, interval=1, timeframe="Min", start=chunk["start"], end=chunk["end"])
            # response = {'bars': {'AAPL': [{'t': '2023-06-06T16:00:00Z', 'o': 178.865, 'h': 179, 'l': 178.865, 'c': 178.99, 'v': 2664, 'n': 33, 'vw': 178.944431}, ... ]}}
            
            # if response doesnt have any data (i.e closed market hours), continue on friend.
            if not symbol in response["bars"]:
                continue

            df = pd.DataFrame(response["bars"][symbol])
            df.rename(columns={'o': 'open'}, inplace=True)
            df.rename(columns={'h': 'high'}, inplace=True)
            df.rename(columns={'l': 'low'}, inplace=True)
            df.rename(columns={'c': 'close'}, inplace=True)
            df.rename(columns={'v': 'volume'}, inplace=True)
            df.rename(columns={'t': 'timestamp'}, inplace=True)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df['timestamp'] = df['timestamp'].apply(lambda x: int(datetime.datetime.timestamp(x)))
            df.drop("n", axis=1, inplace=True)
            df.drop("vw", axis=1, inplace=True)
            df[["timestamp","open", "high", "low", "close", "volume"]] = df[["timestamp","open", "high", "low", "close", "volume"]].apply(pd.to_numeric)
            
            # if len(df.index) < ((chunk["end"] - chunk["start"]).seconds / 60):
            #     # returned data was less than request... dammit
            #     df = self.fill_missing_data(df)

            self.DB.save(symbol, df)
            time.sleep(0.35) # Accounts for API rate limit
