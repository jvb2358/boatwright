from ..Data.Collection.Historical import *
from ..Data.CSVdatabase import CSVdatabase
from ..config import config_data
from datetime import datetime


def collect_historical_data(source:str=None, save_loc:str=None):
    if source is None: source = config_data["DEFAULT_DATA_SOURCE"]
    if save_loc is None: save_loc = config_data["DATA_DIR"]
    
    if source == "ALPACA":
        collector = AlpacaPyCollector(api_key, secret_key)
    elif source == "COINBASE":
        collector = CoinbaseCollector(api_key, secret_key)
    elif source == "POLYGON":
        collector = PolygonCollector(api_key, secret_key)
    
    try:
        api_key = config_data[source]["key"]
        secret_key = config_data[source]["secret"]
    except KeyError as e:
        raise KeyError(f"Missing configuration for {source}: {e}")

    symbol = input("Symbol? (e.g. AAPL, BTC/USD): ").strip().upper()
    crypto = input("Is this a crypto currency? (y/n):").strip().lower()
    if crypto is None:
        crypto = False
    elif crypto in ("t", "true", "1", "yes", "y"):
        crypto = True
    elif crypto in ("f", "false", "0", "no", "n"):
        crypto = False
    else:
        raise ValueError("Invalid boolean value")

    start = input("Start date? (YYYY-MM-DD): ")
    end = input("End date? (YYYY-MM-DD): ")
    start_date = datetime.datetime.strptime(start, "%Y-%m-%d").date()
    end_date = datetime.datetime.strptime(end, "%Y-%m-%d").date()

    granularity = input("Data granularity? (MINUTE, HOUR, DAY): ").strip().upper()
    if granularity in ("M", "MIN", "MINUTE"):
        granularity = "MINUTE"
    elif granularity in ("H", "HR", "HOUR"):
        granularity = "HOUR"
    elif granularity in ("D", "DAY"):
        granularity = "DAY"
    else:
        raise ValueError("Invalid granularity")

    data = collector.collect(symbol, start_date, end_date, granularity)
    CSVdatabase(source, save_loc).save(symbol, data, granularity)