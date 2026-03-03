from .Collector import *
# from .AlpacaCollector import *
from .AlpacaPyCollector import *
from .CoinbaseCollector import *
from .YahooCollector import *
from .PolygonCollector import *

def get_collector(source, **kwargs):
    source = source.lower()
    if source == "alpaca":
        return AlpacaPyCollector(**kwargs)
    elif source == "coinbase":
        return CoinbaseCollector(**kwargs)
    elif source == "yahoo":
        return YahooCollector(**kwargs)
    elif source == "polygon":
        return PolygonCollector(**kwargs)
    else:
        raise ValueError(f"Unsupported data source: {source}")