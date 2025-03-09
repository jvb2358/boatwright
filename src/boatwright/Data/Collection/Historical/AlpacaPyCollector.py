from .Collector import Collector
from alpaca.data.historical import StockHistoricalDataClient, CryptoHistoricalDataClient
from alpaca.data.requests import StockBarsRequest, CryptoBarsRequest
from alpaca.data.timeframe import TimeFrame
import pandas as pd
import datetime
from ....config import config_data


class AlpacaPyCollector(Collector):
    """
    Collects historical data via Alpaca API, using the AlpacaPy SDK

    :param debug: boolean toggle to print debugging information to terminal
    :param key: Alpaca API key, defaults to key specified config.json
    :param secret_key: Alpaca API secret key, defaults to secret key specified config.json
    """
    def __init__(self, api_key:str=None, secret_key:str=None, crypto:bool=False, debug:str=False):
        super().__init__(source="ALPACA", debug=debug)
        # load from auth_keys
        if api_key is None: api_key = config_data["ALPACA"]["key"]
        if secret_key is None: secret_key = config_data["ALPACA"]["secret"]
        self.crypto = crypto
        if crypto: self.client = CryptoHistoricalDataClient(api_key, secret_key)
        else: self.client = StockHistoricalDataClient(api_key, secret_key)

    def collect(self, symbol: str, start: datetime.date, end: datetime.date, granularity: str = "MINUTE"):
        if granularity == "MINUTE":
            timeframe = TimeFrame.Minute
        elif granularity == "HOUR":
            timeframe = TimeFrame.Hour
        elif granularity == "DAY":
            timeframe = TimeFrame.Day
        else:
            raise ValueError("Invalid granularity. Choose from 'MINUTE', 'HOUR', or 'DAY'.")
        
        if self.crypto:
            request_params = CryptoBarsRequest(
            symbol_or_symbols=symbol,
            start=start,
            end=end,
            timeframe=timeframe
            )
            bars = self.client.get_crypto_bars(request_params)
        else:
            request_params = StockBarsRequest(
                symbol_or_symbols=symbol,
                start=start,
                end=end,
                timeframe=timeframe
            )
            bars = self.client.get_stock_bars(request_params)
        
        df = pd.DataFrame(bars.df)

        # Convert multi-index to single index
        if isinstance(df.index, pd.MultiIndex):
            df.reset_index(inplace=True)
        
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df['timestamp'] = df['timestamp'].apply(lambda x: int(datetime.datetime.timestamp(x)))
        df.drop("symbol", axis=1, inplace=True)
        df.drop("trade_count", axis=1, inplace=True)
        df.drop("vwap", axis=1, inplace=True)
        df[["timestamp","open", "high", "low", "close", "volume"]] = df[["timestamp","open", "high", "low", "close", "volume"]].apply(pd.to_numeric)
        df["datetime"] = pd.Series([datetime.datetime.fromtimestamp(t) for t in df["timestamp"]])
        return df
