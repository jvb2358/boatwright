from .Collector import Collector
import pandas as pd
import datetime
from polygon import RESTClient
from ....config import config_data

class PolygonCollector(Collector):
    """
    Collects historical data via Polygon API.

    :param api_key: Polygon API key, defaults to key specified in config.json
    :param crypto: boolean toggle to indicate if collecting crypto data
    :param debug: boolean toggle for printing debugging information
    """
    def __init__(self, api_key:str=None, crypto:bool=False, debug:bool=False):
        super().__init__(source="POLYGON", debug=debug)
        if api_key is None:
            api_key = config_data["POLYGON"]["key"]
        self.client = RESTClient(api_key)
        self.crypto = crypto

    def collect(self, symbol:str, start:datetime.date, end:datetime.date, granularity:str="MINUTE"):
        """
        Collects historical bars for the given symbol and date range.

        :param symbol: e.g. "AAPL" or "BTC-USD"
        :param start: start date (datetime.date or datetime.datetime)
        :param end: end date (datetime.date or datetime.datetime)
        :param granularity: "MINUTE", "HOUR", or "DAY"
        :return: pd.DataFrame with columns [datetime, open, high, low, close, volume]
        """
        if self.crypto:
            # Polygon crypto symbol format: "X:BTCUSD"
            poly_symbol = f"X:{symbol.replace('-', '')}"
            market = "crypto"
        else:
            poly_symbol = symbol
            market = "stocks"

        # Polygon API aggregate timespan
        if granularity == "MINUTE":
            timespan = "minute"
        elif granularity == "HOUR":
            timespan = "hour"
        elif granularity == "DAY":
            timespan = "day"
        else:
            raise ValueError("Invalid granularity. Choose from 'MINUTE', 'HOUR', or 'DAY'.")

        # Convert start/end to ISO format strings
        start_str = start.strftime("%Y-%m-%d")
        end_str = end.strftime("%Y-%m-%d")

        # Fetch bars
        if self.crypto:
            resp = self.client.get_crypto_aggregates(
                symbol=poly_symbol,
                timespan=timespan,
                from_=start_str,
                to=end_str,
                limit=50000
            )
            results = resp.results
        else:
            resp = self.client.get_aggs(
                ticker=poly_symbol,
                multiplier=1,
                timespan=timespan,
                from_=start_str,
                to=end_str,
                limit=50000
            )
            results = resp.results

        if not results:
            raise ValueError(f"No data found for {symbol} from {start_str} to {end_str} with granularity {granularity}.")

        # Parse results into DataFrame
        df = pd.DataFrame(results)
        df['datetime'] = pd.to_datetime(df['t'], unit='ms')
        df.rename(columns={'o': 'open', 'h': 'high', 'l': 'low', 'c': 'close', 'v': 'volume'}, inplace=True)
        df = df[['datetime', 'open', 'high', 'low', 'close', 'volume']]
        df[["open", "high", "low", "close", "volume"]] = df[["open", "high", "low", "close", "volume"]].apply(pd.to_numeric)

        return df
