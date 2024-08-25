from .Collector import Collector
from ....config import config_data
import yfinance as yf
import datetime
import pandas as pd
import time


class YahooCollector(Collector):
    """
    collects data from yahoo, using yfinance package

    :param quote_symbol: e.g. "USD"
    :param debug: boolean toggle to print debugging information
    """

    def __init__(self, quote_symbol:str="USD", debug:bool=False):
        super().__init__(source="YAHOO", debug=debug)
        self.quote_symbol = quote_symbol
        self.debug = debug
    
    def collect(self, symbol:str, start:datetime.date, end:datetime.date, granularity_unit:str="MINUTE", verbose:bool=False):
        """
        makes a series of API calls to yahoo collecting historical data, and returns it as one pd.DataFrame

        :param symbol: The symbol to collect e.g. AAPL
        :param start: collection start date
        :param end: collection end date
        :param granularity_unit: either "MINUTE", "HOUR", "DAY"
        :param verbose: boolean toggle for printing progress to terminal
        """

        # break into date range chunks with respect to limit. Number of candles should be less that 300
        # loop through each chunk
        if self.debug:
            print("YahooCollector.collect()")

        product_id = f"{symbol}-{self.quote_symbol}"
        time_chunks = self.make_time_chunks(start, end, granularity=granularity_unit, max_size=10000)

        if granularity_unit == "MINUTE": 
            granularity = "1m"
        elif granularity_unit == "HOUR": 
            granularity = "1h"
        elif granularity_unit == "DAY":
            granularity = "1d"

        data = pd.DataFrame(columns=["datetime", "timestamp", "open", "high", "low", "close", "volume"])
        if verbose:
            chunk_count = 0
        for chunk in time_chunks:
            if verbose:
                chunk_count += 1
                print(f"{100*chunk_count/len(time_chunks):.2f}% complete, date: {chunk['end']}", end="        \r")
            try:
                df = yf.download(symbol, interval=granularity, start=chunk["start"].strftime('%Y-%m-%d'), end=chunk["end"].strftime('%Y-%m-%d'))
                df.reset_index(inplace=True)
                df.rename(columns={'Date': 'datetime', 'Open': 'open', 'High': 'high', 'Low': 'low', 'Close': 'close', 'Volume': 'volume'}, inplace=True)
                df['datetime'] = df['datetime'].dt.tz_localize(None)
                # df['datetime'] = df['datetime'].dt.tz_convert(None)
                df.drop(labels='Adj Close', axis=1, inplace=True)
            except:
                if self.debug: 
                    print("Yahoo Collector Issue")
                    print(df)
                continue
            
            data = pd.concat([data, df], ignore_index=True)
            time.sleep(3) # This naively accounts for the coinbase API rate limit: max 2 requests per 5 seconds
        data["timestamp"] = pd.Series([int(d.timestamp()) for d in data["datetime"]])
        if verbose:
            print("\nFinished collecting data")
        return data

        
        
        
