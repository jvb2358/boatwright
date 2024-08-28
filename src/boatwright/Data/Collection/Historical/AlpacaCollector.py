from .Collector import Collector
from ....External_Interfaces.Alpaca.Alpaca_Market_Data_API import Alpaca_Market_Data_API
import datetime
import pandas as pd
import time
from ....config import config_data

class AlpacaCollector(Collector):
    """
    Collects historical data via Alpaca API

    :param debug: boolean toggle to print debugging information to terminal
    :param key: Alpaca API key, defaults to key specified config.json
    :param secret_key: Alpaca API secret key, defaults to secret key specified config.json
    """

    def __init__(self, debug:bool=False, key:str=None, secret_key:str=None):
        super().__init__(source="ALPACA", debug=debug)
        # load from auth_keys
        if key is None:
            key = config_data["ALPACA"]["key"]
        if secret_key is None:
            secret_key = config_data["ALPACA"]["secret"]
        self.alpaca = Alpaca_Market_Data_API(api_key=key, api_secret=secret_key, debug=debug)
    
    def collect(self, symbol:str, start:datetime.date, end:datetime.date, granularity_unit:str="MINUTE", verbose:bool=False):
        """
        returns dataframe with columns: timestamp, open, low, high, close, volume

        :param symbol: e.g. "BTC"
        :param start: collection start date
        :param end: collection end date
        :param granularity_unit: "MINUTE", "HOUR", or "DAY"
        :param verbose: boolean toggle for printing progress to terminal
        """
        
        # break into date range chunks with respect to limit. Number of candles should be less that 1000 (I think, documentation doesnt say)
        # loop through each chunk
        if self.debug:
            print("AlpacaCollector.collect()")

        time_chunks = self.make_time_chunks(start, end, granularity=granularity_unit, max_size=1000)
        if granularity_unit is "MINUTE":
            granularity_unit="Min"
        elif granularity_unit is "HOUR":
            granularity_unit="Hour"
        elif granularity_unit is "DAY":
            granularity_unit="Day"

        data = pd.DataFrame(columns=["timestamp", "open", "high", "low", "close", "volume"])
        if verbose:
            chunk_count = 0
        for chunk in time_chunks:
            if verbose:
                chunk_count += 1
                print(f"{100*chunk_count/len(time_chunks):.2f}% complete, date: {chunk['end']}", end="        \r")

            response = self.alpaca.get_stock_bars(symbols=symbol, interval=1, timeframe=granularity_unit, start=chunk["start"], end=chunk["end"], adjustment="split")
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

            data = pd.concat([data, df], ignore_index=True)
            time.sleep(0.35) # Accounts for API rate limit
        data["datetime"] = pd.Series([datetime.datetime.fromtimestamp(t) for t in data["timestamp"]])
        if verbose:
            print("\nFinished collecting data")
        return data
