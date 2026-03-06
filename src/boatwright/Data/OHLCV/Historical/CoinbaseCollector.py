from .Collector import Collector
from ....config import config_data
from coinbase.rest import RESTClient
import datetime
import pandas as pd
import time


_GRANULARITY_MAP = {
    "MINUTE": "ONE_MINUTE",
    "HOUR":   "ONE_HOUR",
    "DAY":    "ONE_DAY",
}


class CoinbaseCollector(Collector):
    """
    Collects OHLCV data from Coinbase using the official coinbase-advanced-py SDK.

    :param quote_symbol: Quote currency, e.g. "USD"
    :param debug: Enable debug/verbose logging
    :param key: Coinbase CDP API key (defaults to value in config.json)
    :param secret_key: Coinbase CDP API secret (defaults to value in config.json)
    """

    def __init__(self, quote_symbol: str = "USD", debug: bool = False,
                 key: str = None, secret_key: str = None):
        super().__init__(source="COINBASE", debug=debug)
        self.quote_symbol = quote_symbol
        if key is None:
            key = config_data["COINBASE"]["key"]
        if secret_key is None:
            secret_key = config_data["COINBASE"]["secret"]
        self.CB = RESTClient(api_key=key, api_secret=secret_key, verbose=debug)

    def collect(self, symbol: str, start: datetime.datetime, end: datetime.datetime,
                granularity_unit: str = "MINUTE", verbose: bool = False) -> pd.DataFrame:
        """
        Makes a series of API calls to Coinbase to collect historical OHLCV data
        and returns it as a single pd.DataFrame.

        :param symbol: Base asset symbol, e.g. "BTC"
        :param start: Collection start datetime
        :param end: Collection end datetime
        :param granularity_unit: "MINUTE", "HOUR", or "DAY"
        :param verbose: Print progress to terminal
        :return: DataFrame with columns: timestamp, open, high, low, close, volume, datetime
        """
        if self.debug:
            print("CoinbaseCollector.collect()")

        granularity = _GRANULARITY_MAP.get(granularity_unit.upper())
        if granularity is None:
            raise ValueError(f"Unsupported granularity_unit '{granularity_unit}'. "
                             f"Choose from: {list(_GRANULARITY_MAP.keys())}")

        product_id = f"{symbol}-{self.quote_symbol}"
        time_chunks = self.make_time_chunks(start, end, granularity=granularity_unit, max_size=300)

        frames = []
        for i, chunk in enumerate(time_chunks):
            if verbose:
                print(f"{100 * (i + 1) / len(time_chunks):.2f}% complete, "
                      f"date: {chunk['end']}", end="        \r")

            start_ts = str(int(chunk["start"].timestamp()))
            end_ts   = str(int(chunk["end"].timestamp()))

            try:
                response = self.CB.get_candles(
                    product_id=product_id,
                    start=start_ts,
                    end=end_ts,
                    granularity=granularity,
                )
                candles = response.candles
                if not candles:
                    continue
                df = pd.DataFrame([
                    {
                        "timestamp": c.start,
                        "open":      c.open,
                        "high":      c.high,
                        "low":       c.low,
                        "close":     c.close,
                        "volume":    c.volume,
                    }
                    for c in candles
                ])
                df[["timestamp", "open", "high", "low", "close", "volume"]] = (
                    df[["timestamp", "open", "high", "low", "close", "volume"]]
                    .apply(pd.to_numeric)
                )
                frames.append(df)
            except Exception as exc:
                if self.debug:
                    print(f"Error fetching chunk {chunk}: {exc}")

            time.sleep(0.2)  # naive rate-limit guard

        if not frames:
            return pd.DataFrame(columns=["timestamp", "open", "high", "low", "close", "volume", "datetime"])

        data = pd.concat(frames, ignore_index=True)
        data["datetime"] = pd.to_datetime(data["timestamp"], unit="s")

        if verbose:
            print("\nFinished collecting data")
        return data

        
        
        
