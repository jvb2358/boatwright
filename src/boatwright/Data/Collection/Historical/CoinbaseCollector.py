from .Collector import Collector
from ....External_Interfaces.Coinbase.Coinbase_Advanced_API import CoinbaseAdvanced
from ....config import config_data
import datetime
import pandas as pd
import time


class CoinbaseCollector(Collector):
    """
    collects data from coinbase

    :param quote_symbol: e.g. "USD"
    :param debug: boolean toggle to print debugging information
    :param key: Alpaca API key, defaults to key specified config.json
    :param secret_key: Alpaca API secret key, defaults to secret key specified config.json
    """

    def __init__(self, quote_symbol:str="USD", debug:bool=False, key:str=None, secret_key:str=None):
        super().__init__(source="COINBASE", debug=debug)
        self.quote_symbol = quote_symbol
        if key is None:
            key = config_data["COINBASE"]["key"]
        if secret_key is None:
            secret_key = config_data["COINBASE"]["secret"]
        self.CB = CoinbaseAdvanced(api_key=key, api_secret=secret_key, debug=debug)
    
    def collect(self, symbol:str, start:datetime.date, end:datetime.date, granularity_unit:str="MINUTE", verbose:bool=False):
        """
        makes a series of API calls to coinbase collecting historical data, and returns it as one pd.DataFrame

        :param symbol: The symbol to collect e.g. BTC
        :param start: collection start date
        :param end: collection end date
        :param granularity_unit: either "MINUTE", "HOUR", "DAY"
        :param verbose: boolean toggle for printing progress to terminal
        """

        # break into date range chunks with respect to limit. Number of candles should be less that 300
        # loop through each chunk
        if self.debug:
            print("CoinbaseCollector.collect()")

        product_id = f"{symbol}-{self.quote_symbol}"
        time_chunks = self.make_time_chunks(start, end, granularity=granularity_unit, max_size=300)

        if granularity_unit == "MINUTE": 
            granularity = "ONE_MINUTE"
        elif granularity_unit == "HOUR": 
            granularity = "ONE_HOUR"
        elif granularity_unit == "DAY":
            granularity = "ONE_DAY"

        data = pd.DataFrame(columns=["timestamp", "open", "high", "low", "close", "volume"])
        if verbose:
            chunk_count = 0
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
                if self.debug:
                    print(response)
            
            
            # if len(df.index) < ((chunk["end"] - chunk["start"]).seconds / gran) and fill_missing:
            #     # returned data was less than request... bummer
            #     df = self.fill_missing_data(df)
            
            data = pd.concat([data, df], ignore_index=True)
            time.sleep(0.2) # This naively accounts for the coinbase API rate limit
        data["datetime"] = pd.Series([datetime.datetime.fromtimestamp(t) for t in data["timestamp"]])
        if verbose: print("\nFinished collecting data")
        return data

        
        
        
